/* Kokoro-82M (Apache-2.0) dentro del navegador. El texto no sale del equipo: solo se descargan el modelo y las voces, una vez. */
import * as ort from "../vendor/ort.wasm.min.mjs";
import { phonemes } from "./fonemas.js";
const BASE = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/1939ad2a8e416c0acfeecc08a694d14ef25f2231/", SHA = "fbae9257e1e05ffc727e951ef9b9c98418e6d79f1c9b6b13bd59f5c9028a1478", SIZE = 92361116;
const VOCAB = Object.fromEntries([[";", 1], [":", 2], [",", 3], [".", 4], ["!", 5], ["?", 6], ["—", 9], ["…", 10], ['"', 11], ["(", 12], [")", 13], ["“", 14], ["”", 15], [" ", 16], ["a", 43], ["b", 44], ["d", 46], ["e", 47], ["f", 48], ["i", 51], ["j", 52], ["k", 53], ["l", 54], ["m", 55], ["n", 56], ["o", 57], ["p", 58], ["r", 60], ["s", 61], ["t", 62], ["u", 63], ["w", 65], ["x", 66], ["ð", 81], ["ɡ", 92], ["ɪ", 102], ["ʝ", 103], ["ŋ", 112], ["ɲ", 114], ["ɾ", 125], ["ʃ", 131], ["ʊ", 135], ["β", 75], ["ɣ", 139], ["ˈ", 156]]);
const SR = 24000, HOP = 600, SHIFT = -0.07; // desfase medido entre la duración declarada y la señal (studio/interpretacion.py)
ort.env.wasm.wasmPaths = new URL("../vendor/", import.meta.url).href;
ort.env.wasm.numThreads = self.crossOriginIsolated ? Math.min(4, navigator.hardwareConcurrency || 1) : 1;

async function fetchCached(path, progress) {
  const cache = await caches.open("videoscope-voces-1"), url = BASE + path, hit = await cache.match(url);
  if (hit) return new Uint8Array(await hit.arrayBuffer());
  const r = await fetch(url, { credentials: "omit", referrerPolicy: "no-referrer" }); if (!r.ok) throw Error("No se pudo descargar la voz (" + r.status + ").");
  const parts = []; let n = 0; const rd = r.body.getReader();
  for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; progress?.(n); }
  const out = new Uint8Array(n); let k = 0; for (const p of parts) { out.set(p, k); k += p.length; }
  if (progress) { const h = [...new Uint8Array(await crypto.subtle.digest("SHA-256", out))].map((x) => x.toString(16).padStart(2, "0")).join(""); if (h !== SHA) throw Error("La descarga del modelo de voz está dañada. Vuelve a intentarlo."); }
  await cache.put(url, new Response(out)).catch(() => {}); // sin espacio se usa igual, solo que se descargará otra vez
  return out;
}
/* El modelo calcula cuánto dura cada fonema, pero no lo publica. En protobuf, concatenar mensajes los fusiona: basta añadir al final un nodo y una salida. */
function exposeDurations(model) {
  const enc = new TextEncoder(), field = (n, body) => { const b = typeof body === "string" ? enc.encode(body) : body, len = []; let l = b.length; do { len.push((l & 127) | (l > 127 ? 128 : 0)); l >>= 7; } while (l); return Uint8Array.from([(n << 3) | 2, ...len, ...b]); };
  const node = Uint8Array.from([...field(1, "/encoder/Clip_output_0"), ...field(2, "duration"), ...field(4, "Identity")]), graph = field(7, Uint8Array.from([...field(1, node), ...field(12, field(1, "duration"))]));
  const out = new Uint8Array(model.length + graph.length); out.set(model); out.set(graph, model.length); return out;
}
let session; const styles = new Map();
const load = () => (session ??= (async () => {
  const m = await fetchCached("onnx/model_quantized.onnx", (n) => postMessage({ progress: n / SIZE })); postMessage({ progress: 1 });
  return ort.InferenceSession.create(exposeDurations(m), { executionProviders: ["wasm"], graphOptimizationLevel: "all" });
})().catch((e) => { session = undefined; throw e; }));
async function style(spec) {
  if (!styles.has(spec)) {
    const vs = []; for (const n of spec.split("+")) { const b = await fetchCached("voices/" + n + ".bin"); vs.push(new Float32Array(b.buffer, 0, b.byteLength >> 2)); }
    styles.set(spec, vs[0].map((_, i) => vs.reduce((a, v) => a + v[i], 0) / vs.length));
  } return styles.get(spec);
}
async function sentence(text, spec, speed) {
  const s = await load(), v = await style(spec), chars = [...phonemes(text)].filter((c) => c in VOCAB); if (!chars.length) return null;
  if (chars.length > 500) throw Error("Hay una frase demasiado larga. Divídela con un punto.");
  const ids = [0, ...chars.map((c) => VOCAB[c]), 0], at = Math.min(chars.length, v.length / 256 - 1) * 256;
  const r = await s.run({ input_ids: new ort.Tensor("int64", BigInt64Array.from(ids, BigInt), [1, ids.length]), style: new ort.Tensor("float32", v.slice(at, at + 256), [1, 256]), speed: new ort.Tensor("float32", [speed], [1]) });
  const audio = r.waveform.data, d = Array.from(r.duration.data, Number), dur = audio.length / SR, ev = []; let t = 0, from = null;
  const k = dur / d.reduce((a, b) => a + b, 0), lim = (x) => Math.min(dur, Math.max(0, x + SHIFT));
  d.forEach((x, i) => { const a = t; t += x * k; const c = chars[i - 1]; if (!c) return; if (c === "ˈ") { from ??= a; return; } ev.push([c, lim(from ?? a), lim(t)]); from = null; });
  let a = 0, b = audio.length - 1; while (a < b && Math.abs(audio[a]) < 0.01) a++; while (b > a && Math.abs(audio[b]) < 0.01) b--; // recorta silencios y mueve los tiempos con ellos
  a = Math.max(0, a - 960); b = Math.min(audio.length, b + 960);
  return { audio: audio.slice(a, b), ev: ev.map(([c, x, y]) => [c, Math.max(0, x - a / SR), Math.min((b - a) / SR, Math.max(0, y - a / SR))]) };
}
const breath = () => { const n = Math.round(0.34 * SR), o = new Float32Array(n); let l = 0, h = 0, s = 1; for (let i = 0; i < n; i++) { s = (s * 16807) % 2147483647; const x = s / 1073741823.5 - 1; l += 0.55 * (x - l); h += 0.17 * (l - h); o[i] = (l - h) * 0.05 * Math.sin(Math.PI * (i / n) ** 0.7) ** 2; } return o; };
onmessage = async ({ data: q }) => {
  try {
    const parts = [], phon = []; let n = 0; const put = (a) => { parts.push(a); n += a.length; };
    if (q.text === null) { await load(); return postMessage({ id: q.id, ready: true }); }
    q.text.split(/\[(pausa(?:\s+[\d.,]+)?|respira)\]/).forEach((x, i) => parts.push([i % 2, x])); const jobs = parts.splice(0);
    for (const [mark, x] of jobs) {
      if (mark) { if (x === "respira") { put(breath()); put(new Float32Array(1200)); } else put(new Float32Array(Math.round(Math.min(5, parseFloat((x.match(/[\d.,]+/)?.[0] || "0.6").replace(",", ".")) || 0.6) * SR))); continue; }
      for (const f of x.split(/(?<=[.!?;:…])\s+/)) {
        if (!/[\p{L}\d]/u.test(f)) continue;
        if (q.breaths && phon.length) put(breath());
        const r = await sentence(f, q.voice, q.speed); if (!r) continue; const t = n / SR;
        for (const [c, a, b] of r.ev) phon.push([c, t + a, t + b]); put(r.audio); put(new Float32Array(Math.round(q.pause * SR)));
      }
    }
    if (!phon.length) throw Error("No hay texto pronunciable.");
    const audio = new Float32Array(n); let k = 0; for (const a of parts) { audio.set(a, k); k += a.length; }
    postMessage({ id: q.id, audio, phonemes: phon }, [audio.buffer]);
  } catch (e) { postMessage({ id: q.id, error: /fetch|network/i.test(e.message) ? "Sin conexión para descargar la voz. Solo hace falta la primera vez." : e.message || String(e) }); }
};
