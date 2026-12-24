/* Exportación exacta sin servidor: cada fotograma se dibuja, se codifica con WebCodecs y se cuenta al releer el archivo. */
import { Output, Mp4OutputFormat, WebMOutputFormat, BufferTarget, StreamTarget, CanvasSource, AudioBufferSource, Input, BlobSource, ALL_FORMATS, canEncodeVideo, canEncodeAudio, VideoSampleSink } from "../vendor/mediabunny.min.mjs";
const SR = 48000;
/** Mezcla a 48 kHz estéreo. La música (duck) baja 9 dB mientras hay diálogo, como en studio/exportacion.py. */
export async function mix(cues, seconds, decode) {
  const n = Math.max(1, Math.round(seconds * SR)), bus = async (list) => {
    const ac = new OfflineAudioContext(2, n, SR);
    for (const c of list) {
      const src = ac.createBufferSource(), g = ac.createGain(), v = 10 ** (c.gain / 20), f = Math.min(c.duration / 2, c.fade), end = c.start + c.duration; src.buffer = await decode(c.data);
      g.gain.setValueAtTime(0, c.start); g.gain.linearRampToValueAtTime(v, c.start + f); g.gain.setValueAtTime(v, end - f); g.gain.linearRampToValueAtTime(0, end); src.connect(g).connect(ac.destination); src.start(c.start, c.skip, c.duration);
    }
    const b = await ac.startRendering(); return [b.getChannelData(0), b.getChannelData(1)];
  };
  const voice = await bus(cues.filter((c) => !c.duck)), back = cues.filter((c) => c.duck); if (!back.length) return voice;
  const m = await bus(back), H = 480, k = Math.ceil(n / H) + 1, on = new Float32Array(k);
  for (let i = 0; i < n; i++) if (Math.abs(voice[0][i]) > 0.01 || Math.abs(voice[1][i]) > 0.01) on[(i / H) | 0] = 1;
  const wide = on.map((_, i) => { for (let j = Math.max(0, i - 17); j <= Math.min(k - 1, i + 17); j++) if (on[j]) return 1; return 0; }), env = wide.map((_, i) => { let s = 0; for (let j = i - 12; j <= i + 12; j++) s += wide[Math.max(0, Math.min(k - 1, j))]; return s / 25; }), depth = 1 - 10 ** (-9 / 20);
  for (let c = 0; c < 2; c++) for (let i = 0; i < n; i++) { const x = i / H, j = x | 0, e = env[j] + (env[Math.min(k - 1, j + 1)] - env[j]) * (x - j); voice[c][i] += m[c][i] * (1 - e * depth); }
  return voice;
}
/** Sonoridad integrada en LUFS (ITU-R BS.1770-4, con sus dos puertas). */
export function loudness(ch) {
  const n = ch[0].length, hop = SR / 10, e = new Float64Array(Math.floor(n / hop));
  for (const x of ch) { let a1 = 0, a2 = 0, b1 = 0, b2 = 0, c1 = 0, c2 = 0; for (let i = 0; i < e.length * hop; i++) { const v = x[i], y = 1.53512485958697 * v + a1; a1 = -2.69169618940638 * v + 1.69065929318241 * y + a2; a2 = 1.19839281085285 * v - 0.73248077421585 * y; const z = y - 2 * b1 + b2 + 1.99004745483398 * c1 - 0.99007225036621 * c2; b2 = b1; b1 = y; c2 = c1; c1 = z; e[(i / hop) | 0] += z * z; } }
  const blocks = []; for (let i = 0; i + 4 <= e.length; i++) blocks.push((e[i] + e[i + 1] + e[i + 2] + e[i + 3]) / (4 * hop));
  const L = (p) => -0.691 + 10 * Math.log10(p), mean = (a) => a.reduce((x, y) => x + y, 0) / a.length, g = blocks.filter((p) => L(p) > -70); if (!g.length) return -Infinity;
  const r = L(mean(g)) - 10; return L(mean(g.filter((p) => L(p) > r)));
}
export function level(ch, target) { // null: solo evita la saturación
  let p = 0; for (const c of ch) for (let i = 0; i < c.length; i++) { const v = Math.abs(c[i]); if (v > p) p = v; }
  let g = 1; if (target !== null) { const l = loudness(ch); if (Number.isFinite(l)) g = 10 ** ((target - l) / 20); }
  g = Math.min(g, (target !== null ? 0.84 : 0.98) / (p || 1)); if (g !== 1) for (const c of ch) for (let i = 0; i < c.length; i++) c[i] *= g; return ch;
}
async function disk() { // el archivo crece en disco, no en memoria: un 4K largo no cabría
  try { const dir = await navigator.storage.getDirectory(); for await (const k of dir.keys()) if (k.startsWith("vs-export-")) await dir.removeEntry(k).catch(() => {}); const h = await dir.getFileHandle("vs-export-" + Date.now(), { create: true }), w = await h.createWritable(); return { target: new StreamTarget(w, { chunked: true }), blob: () => h.getFile() }; }
  catch { const t = new BufferTarget(); return { target: t, blob: async (type) => new Blob([t.buffer], { type }) }; }
}
/** Lector exacto de un clip: descodifica por marca de tiempo en vez de confiar en `currentTime`, que a veces muestra aún el fotograma anterior. null si no se puede. */
export async function reader(blob) {
  const track = await new Input({ source: new BlobSource(blob), formats: ALL_FORMATS }).getPrimaryVideoTrack().catch(() => null); if (!track || !(await track.canDecode().catch(() => false))) return null;
  const sink = new VideoSampleSink(track), canvas = document.createElement("canvas"); let it, now, next;
  const step = async () => { now?.close(); now = next; next = (await it.next()).value; }, close = async () => { now?.close(); next?.close(); now = next = undefined; await it?.return(); it = undefined; };
  return { canvas, close, at: async (t) => {
    if (!it || (now && t < now.timestamp - 1e-6) || (next && t > next.timestamp + 2)) { await close(); it = sink.samples(t); await step(); await step(); if (!now) { now = next; next = undefined; } }
    let fresh = canvas.stamp === undefined; while (next && next.timestamp <= t + 1e-6) await step(); if (!now) throw Error("No se pudo leer un fotograma del clip.");
    if (fresh || canvas.stamp !== now.timestamp) { if (canvas.width !== now.displayWidth || canvas.height !== now.displayHeight) { canvas.width = now.displayWidth; canvas.height = now.displayHeight; } now.draw(canvas.getContext("2d"), 0, 0); canvas.stamp = now.timestamp; }
    return canvas;
  } };
}
/** o: canvas,width,height,fps,frames,format,audio|null,paint(n),progress(n),aborted() → { blob, report } */
export async function encode(o) {
  const mp4 = o.format === "mp4", size = { width: o.width, height: o.height }, bitrate = Math.round(o.width * o.height * o.fps * (o.fps > 30 ? 0.14 : 0.2)); let vc, ac;
  for (const c of mp4 ? ["avc"] : ["vp9", "vp8"]) if (await canEncodeVideo(c, { ...size, bitrate })) { vc = c; break; }
  if (!vc) throw Error(mp4 ? "Este navegador no puede crear MP4 a ese tamaño. Elige WebM o una resolución menor." : "Este navegador no puede crear vídeo WebM. Elige MP4.");
  if (o.audio) { for (const c of mp4 ? ["aac", "opus"] : ["opus"]) if (await canEncodeAudio(c, { numberOfChannels: 2, sampleRate: SR, bitrate: 192000 })) { ac = c; break; } if (!ac) throw Error("Este navegador no puede codificar el audio. Elige el otro tipo de archivo."); }
  const d = await disk(), out = new Output({ format: mp4 ? new Mp4OutputFormat({ fastStart: false }) : new WebMOutputFormat(), target: d.target }), video = new CanvasSource(o.canvas, { codec: vc, bitrate, keyFrameInterval: 2, latencyMode: "quality" }), sound = ac && new AudioBufferSource({ codec: ac, bitrate: 192000 });
  try {
    out.addVideoTrack(video, { frameRate: o.fps }); if (sound) out.addAudioTrack(sound); await out.start(); let at = 0; const total = o.audio?.[0].length || 0;
    const hear = async (until) => { while (sound && at < Math.min(total, until)) { const n = Math.min(SR, total - at), b = new AudioBuffer({ length: n, numberOfChannels: 2, sampleRate: SR }); o.audio.forEach((c, i) => b.copyToChannel(c.subarray(at, at + n), i)); at += n; await sound.add(b); } };
    for (let n = 0; n < o.frames; n++) { if (o.aborted()) throw Error("Exportación cancelada."); await hear((n / o.fps + 1) * SR); await o.paint(n); await video.add(n / o.fps, 1 / o.fps); o.progress(n); if (n % 8 === 0) await new Promise((r) => setTimeout(r)); }
    await hear(total); await out.finalize();
  } catch (e) { await out.cancel().catch(() => {}); throw e; }
  const file = await d.blob(mp4 ? "video/mp4" : "video/webm"), type = mp4 ? "video/mp4" : "video/webm", track = await new Input({ source: new BlobSource(file), formats: ALL_FORMATS }).getPrimaryVideoTrack(), { packetCount } = await track.computePacketStats();
  if (packetCount !== o.frames) throw Error(`La verificación falló: el archivo tiene ${packetCount} fotogramas y debía tener ${o.frames}.`);
  return { blob: file.slice(0, file.size, type), report: { frames: packetCount, fps: o.fps, ...size, video: vc, audio: ac || null, bytes: file.size } };
}
