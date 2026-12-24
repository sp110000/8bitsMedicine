/* Voces neuronales dentro del navegador. Mismas voces, emociones, tono y visemas que studio/tts.py y studio/interpretacion.py (tests/test_web.py lo comprueba). */
const N = "natural";
export const VOICES = {
  "kokoro:em_alex": { voice: "em_alex", label: "Alex, masculina" }, f_natural: { voice: "ef_dora", speed: 0.98, fx: N, pause: 0.35, label: "Femenina natural" },
  f_calida: { voice: "ef_dora+if_sara", speed: 0.95, fx: N, pause: 0.4, label: "Femenina cálida" }, "kokoro:em_santa": { voice: "em_santa", label: "Santa, masculina grave" },
  narrador_es: { voice: "em_alex+em_santa", speed: 0.93, fx: N, pause: 0.45, label: "Narrador documental" }, m_grave: { voice: "im_nicola", speed: 0.95, fx: N, pause: 0.4, label: "Masculina grave" },
  m_calida: { voice: "em_alex+im_nicola", speed: 0.95, fx: N, pause: 0.4, label: "Masculina cálida" }, m_serena: { voice: "em_alex+bm_lewis", speed: 0.95, fx: N, pause: 0.4, label: "Masculina serena" },
  m_amable: { voice: "em_alex+am_puck", speed: 0.95, fx: N, pause: 0.4, label: "Masculina amable" }, m_clara: { voice: "em_santa+bm_george", speed: 0.95, fx: N, pause: 0.4, label: "Masculina clara" },
  m_pausada: { voice: "em_santa+pm_santa+im_nicola", speed: 0.86, fx: N, pause: 0.65, label: "Masculina grave y pausada" },
};
export const EMOTIONS = { neutral: [1, 1, 0, "Neutral"], intima: [0.93, 1.3, -3.5, "Íntima, contenida"], triste: [0.86, 1.7, -3, "Triste, pausada"], tensa: [1.05, 0.8, 0.5, "Tensa"], enfadada: [1.12, 0.6, 2.5, "Enfadada"], alegre: [1.08, 0.8, 1.5, "Alegre"], solemne: [0.9, 1.5, 0, "Solemne, documental"] };
const GROUPS = { PBM: "pbmβ", FV: "fvɱ", A: "aɐɑæʌ", E: "eɛəɜ", I: "iɪ", O: "oɔ", U: "uʊw", LNT: "lnɲŋʎtdðθ", S: "szʝ", KG: "kgɣxhɡ", R: "rɾɹ", CH: "ʃʒʧʤ", J: "jy" };
const VISEME = Object.fromEntries(Object.entries(GROUPS).flatMap(([v, cs]) => [...cs].map((c) => [c, v])));
export function visemes(list) {
  const out = [], r = (x) => Math.round(x * 1e4) / 1e4;
  for (const [f, a, b] of list) { const v = VISEME[f] || "sil", z = out.at(-1); if (z?.v === v && a - z.end < 0.01) z.end = r(b); else if (b > a) out.push({ v, start: r(a), end: r(b) }); }
  return out;
}
/** [[palabra, inicio, fin]], o vacío si las cifras o siglas impiden emparejarlas. Igual que palabras() en studio/interpretacion.py. */
export function words(text, list) {
  const tk = text.replace(/\[[^\]]*\]/g, " ").split(/\s+/).filter((w) => /[\p{L}\p{N}]/u.test(w)), g = []; let open = false;
  for (const [f, a, b] of list) {
    if (!/\p{L}/u.test(f)) { open = open && !(/^\s+$/.test(f) || ".?!…;:".includes(f)); continue; }
    if (g.length && a - g.at(-1)[1] > 0.25) open = false;
    if (open) g.at(-1)[1] = b; else { g.push([a, b]); open = true; }
  }
  return tk.length === g.length ? tk.map((w, i) => [w, ...g[i]]) : [];
}
const SR = 24000;
async function tone(audio) { // calidez, presencia y compresión suave: el mismo criterio que el filtro «natural» del motor
  const ac = new OfflineAudioContext(1, audio.length, SR), src = ac.createBufferSource(), b = ac.createBuffer(1, audio.length, SR); b.copyToChannel(audio, 0); src.buffer = b;
  const eq = (type, f, q, g = 0) => { const n = ac.createBiquadFilter(); n.type = type; n.frequency.value = f; n.Q.value = q; n.gain.value = g; return n; }, c = ac.createDynamicsCompressor();
  c.threshold.value = -22; c.ratio.value = 2.5; c.attack.value = 0.01; c.release.value = 0.2; c.knee.value = 6;
  // el compresor web añade 6 ms de anticipación: se descuentan para no desplazar la voz respecto a la boca
  [src, eq("highpass", 60, 0.707), eq("peaking", 110, 1, 2.5), eq("peaking", 3000, 1.2, 1.5), c, ac.destination].reduce((x, y) => x.connect(y)); src.start(0, 0.006);
  return (await ac.startRendering()).getChannelData(0);
}
export function wav(channels, rate) {
  const n = channels[0].length, k = channels.length, v = new DataView(new ArrayBuffer(44 + n * k * 2)), s = (o, t) => [...t].forEach((c, i) => v.setUint8(o + i, c.charCodeAt(0)));
  s(0, "RIFF"); v.setUint32(4, 36 + n * k * 2, true); s(8, "WAVEfmt "); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, k, true); v.setUint32(24, rate, true); v.setUint32(28, rate * k * 2, true); v.setUint16(32, k * 2, true); v.setUint16(34, 16, true); s(36, "data"); v.setUint32(40, n * k * 2, true);
  for (let i = 0, o = 44; i < n; i++) for (let c = 0; c < k; c++, o += 2) v.setInt16(o, Math.max(-1, Math.min(1, channels[c][i])) * 32767, true);
  return new Blob([v], { type: "audio/wav" });
}
let worker, next = 1; const waiting = new Map(); let onload = () => {};
function ask(q) {
  worker ??= Object.assign(new Worker(new URL("./voz-worker.js", import.meta.url), { type: "module" }), {
    onmessage: ({ data }) => { if ("progress" in data) return onload(data.progress); const w = waiting.get(data.id); waiting.delete(data.id); data.error ? w.no(Error(data.error)) : w.ok(data); },
    onerror: () => { for (const w of waiting.values()) w.no(Error("Este navegador no puede ejecutar la voz neuronal.")); waiting.clear(); worker = undefined; } });
  return new Promise((ok, no) => { const id = next++; waiting.set(id, { ok, no }); worker.postMessage({ id, ...q }); });
}
export const cached = async () => { try { return (await (await caches.open("videoscope-voces-1")).keys()).some((r) => r.url.endsWith(".onnx")); } catch { return false; } };
/** → { blob WAV, visemes, words } */
export async function speak({ text, voice, emotion = "neutral", speed = 1, intensity = 1, breaths = false }, progress = () => {}) {
  const v = VOICES[voice], [ev, ep, db] = EMOTIONS[emotion] || EMOTIONS.neutral; if (!v) throw Error("Voz no disponible: " + voice);
  onload = progress;
  const r = await ask({ text, voice: v.voice, breaths, speed: Math.max(0.5, Math.min(2, speed * (v.speed || 1) * (1 + (ev - 1) * intensity))), pause: (v.pause || 0.28) * (1 + (ep - 1) * intensity) });
  const a = v.fx ? await tone(r.audio) : r.audio; let p = 0; for (const x of a) p = Math.max(p, Math.abs(x));
  const g = Math.min(0.89, 10 ** ((db * intensity) / 20) * 0.63) / (p || 1);
  return { blob: wav([a.map((x) => x * g)], SR), visemes: visemes(r.phonemes), words: words(text, r.phonemes) };
}
