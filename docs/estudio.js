"use strict";
/* VideoScope Studio. Un solo dibujo (`draw`) sirve al visor y a la exportación: lo que se ve es lo que se entrega. */
const $ = (id) => document.getElementById(id),
  screenCanvas = $("screen"),
  ctx = screenCanvas.getContext("2d", { alpha: false });
let W = 1280, H = 720, // píxeles del lienzo
  BW = 1280, BH = 720; // unidades de composición (textos y marcas)
let shots = [], items = [], cast = {}, sceneText = "", selected = 0, picked = null, time = 0, mode = "", downloadURL, abortExport = false,
  past = [], future = [], dirty = false, zoom = 34;
const note = (s, error = false) => { $("status").textContent = s; $("status").classList.toggle("error", error); };
const fail = (e) => note(e.message || String(e), true);
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const num = (v, d, a, b) => (Number.isFinite(v) ? clamp(v, a, b) : d);
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const clock = (t) => Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0") + "." + String(Math.floor((t % 1) * 10));
const fields = ["line", "action", "name", "duration", "trim", "transition", "gesture", "camera", "strength", "size"];
const start = (i) => shots.slice(0, i).reduce((a, b) => a + b.duration, 0), length = () => start(shots.length);
const dataURL = (blob) => new Promise((ok, no) => { const f = new FileReader(); f.onload = () => ok(f.result); f.onerror = () => no(f.error); f.readAsDataURL(blob); });
const waitFile = (e, type) => new Promise((ok, no) => {
  e.addEventListener(type, ok, { once: true });
  e.addEventListener("error", () => no(Error("Formato no compatible en este navegador.")), { once: true });
});
const GRADES = { exposure: ["Exposición", -2, 2, 0], contrast: ["Contraste", 0.5, 1.6, 1], saturation: ["Saturación", 0, 2, 1], temperature: ["Temperatura", -1, 1, 0], tint: ["Matiz", -1, 1, 0],
  lift: ["Sombras", -0.2, 0.2, 0], gain: ["Altas luces", 0.6, 1.4, 1], vignette: ["Viñeta", 0, 1, 0], grain: ["Grano", 0, 1, 0] };
const neutral = () => Object.fromEntries(Object.entries(GRADES).map(([k, v]) => [k, v[3]]));

/* ---------- medios ---------- */
async function media(data) {
  if (!/^data:(image\/(png|jpeg|webp)|video\/(mp4|webm));base64,/.test(data)) throw Error("Usa una imagen PNG, JPG o WebP, o un vídeo WebM o MP4.");
  const video = data.startsWith("data:video"), e = video ? document.createElement("video") : new Image();
  if (video) { e.muted = true; e.playsInline = true; e.preload = "auto"; }
  const ready = waitFile(e, video ? "loadeddata" : "load");
  e.src = data;
  await ready;
  const w = e.videoWidth || e.width, h = e.videoHeight || e.height;
  if (!w || !h || w * h > 36000000) throw Error("Imagen vacía o demasiado grande.");
  const c = el("canvas", { width: 160, height: 90 });
  cover(c.getContext("2d"), e, 160, 90);
  return { el: e, video, data, w, h, thumb: c.toDataURL("image/jpeg", 0.65) };
}
/** Dibuja recortando para llenar, sin deformar la proporción. */
function cover(c, src, w, h, zoomBy = 1, dx = 0) {
  const sw = src.videoWidth || src.width, sh = src.videoHeight || src.height, k = Math.max(w / sw, h / sh) * zoomBy;
  c.drawImage(src, (w - sw * k) / 2 + dx * w, (h - sh * k) / 2, sw * k, sh * k);
}
async function card(s, n) { // cartón de storyboard: identifica un plano aún sin imagen
  const c = el("canvas", { width: 1280, height: 720 }), g = c.getContext("2d");
  g.fillStyle = "#1a2130"; g.fillRect(0, 0, 1280, 720);
  g.strokeStyle = "#3c4a63"; g.lineWidth = 3; g.strokeRect(60, 60, 1160, 600);
  g.fillStyle = "#8ea3c4"; g.font = "600 30px system-ui"; g.fillText("Plano " + n + (s.scene ? "  ·  " + s.scene : ""), 100, 130, 1080);
  g.fillStyle = "#e8ebf1"; g.font = "38px system-ui";
  wrap(g, s.action || (s.name ? s.name + ": " : "") + s.line, 1060).slice(0, 8).forEach((l, i) => g.fillText(l, 100, 215 + i * 52));
  const m = await media(c.toDataURL("image/jpeg", 0.9)); m.card = true; return m;
}
function wrap(g, text, width) {
  const lines = [""];
  for (const word of text.split(/\s+/)) {
    const i = lines.length - 1;
    if (lines[i] && g.measureText(lines[i] + " " + word).width > width) lines.push(word);
    else lines[i] += (lines[i] ? " " : "") + word;
  }
  return lines;
}
const make = (m) => ({ m, name: "", line: "", action: "", scene: "", duration: m.video ? clamp(m.el.duration || 4, 0.25, 300) : 4, trim: 0, transition: "cut",
  camera: "fixed", gesture: "still", strength: 0.8, size: 230, mouth: [480, 252], hand: [500, 415], offset: 0, voice: "", voiceDuration: 0, events: [], visemes: [], grade: neutral() });

/* ---------- visor ---------- */
function sceneGL() {
  const surface = document.createElement("canvas");
  surface.width = 1280;
  surface.height = 720;
  const g = surface.getContext("webgl2", {
    alpha: false,
    antialias: false,
    preserveDrawingBuffer: true,
  });
  if (!g) return null;
  const prog = g.createProgram();
  function shader(type, source) {
    const s = g.createShader(type);
    g.shaderSource(s, source);
    g.compileShader(s);
    if (!g.getShaderParameter(s, g.COMPILE_STATUS))
      throw Error(g.getShaderInfoLog(s));
    g.attachShader(prog, s);
  }
  shader(
    g.VERTEX_SHADER,
    `#version 300 es
 precision highp float;
 layout(location=0) in vec2 st;
 uniform vec4 actor,action,cam,mood;
 uniform vec2 prop;
 out vec2 uv;
 out float cavity;
 mat2 rotate(float v){return mat2(cos(v),sin(v),-sin(v),cos(v));}
 float fall(vec2 v){return exp(-dot(v,v));}
 void main(){
 vec2 xy=st*vec2(960.,540.);uv=st;
 float h=actor.z;vec2 axis=actor.xy-vec2(0.,.2*h);
 vec2 local=(xy-axis)/h;
 float head=fall(local/vec2(.50,.63));
 float chest=fall((local-vec2(0.,.75))/vec2(.91,.95));
 float hand=fall((xy-prop)/vec2(99.,123.));
 float z=-h*(.34*head+.22*chest+.09*fall(local/vec2(.11,.19)))-hand*43.;
 vec3 p=vec3((xy-vec2(480.,270.))*(1.+z/1900.),z);
 vec2 lip=(xy-actor.xy)/h;
 lip=rotate(-actor.w)*lip;
 float jaw=tanh(lip.y*39.)*fall(lip/vec2(.131,.092));
 float open=action.w;
 p.y+=h*jaw*open*.046;
 p.x-=h*lip.x*fall(lip/vec2(.15,.06))*mood.z*.37;
 cavity=max(open,0.)*fall(lip/vec2(.073,.012));
 vec2 eye=abs(local-vec2(0.,-.09))-vec2(.16,0.);
 p.y+=h*.027*mood.w*fall(eye/vec2(.068,.032));
 vec3 neck=vec3(axis-vec2(480.,270.)+vec2(0.,.4*h),-h*.3);
 vec3 q=p-neck;
 q.xz=rotate(action.x*head)*q.xz;q.yz=rotate(action.y*head)*q.yz;
 q.xy=rotate(action.z*head)*q.xy;
 p=q+neck;
 vec2 hip=axis-vec2(480.,270.)+vec2(0.,1.15*h);
 p.xy=hip+rotate(mood.x*chest)*(p.xy-hip);
 vec2 wrist=prop-vec2(480.,270.)+vec2(0.,122.);
 p.xy=wrist+rotate(mood.y*hand)*(p.xy-wrist);
 p.z-=hand*abs(mood.y)*255.;
 float w=1.+p.z/1900.;
 gl_Position=vec4((p.xy/vec2(480.,-270.)+cam.xy)*cam.z,p.z*.001,w);
 }`,
  );
  shader(
    g.FRAGMENT_SHADER,
    `#version 300 es
 precision highp float;
 in vec2 uv;in float cavity;uniform sampler2D source;out vec4 pixel;
 void main(){vec3 c=texture(source,uv).rgb;pixel=vec4(mix(c,vec3(.095,.028,.023),clamp(cavity*.82,0.,.8)),1.);}`,
  );
  g.linkProgram(prog);
  if (!g.getProgramParameter(prog, g.LINK_STATUS))
    throw Error("WebGL no pudo iniciar.");
  g.useProgram(prog);
  const vertices = [],
    indices = [],
    cols = 160,
    rows = 90;
  for (let y = 0; y <= rows; y++)
    for (let x = 0; x <= cols; x++) {
      vertices.push(x / cols, y / rows);
      const v = y * (cols + 1) + x;
      if (y < rows && x < cols)
        indices.push(v, v + 1, v + cols + 1, v + 1, v + cols + 2, v + cols + 1);
    }
  const buffer = (type, values) => {
    g.bindBuffer(type, g.createBuffer());
    g.bufferData(type, values, g.STATIC_DRAW);
  };
  buffer(g.ARRAY_BUFFER, new Float32Array(vertices));
  buffer(g.ELEMENT_ARRAY_BUFFER, new Uint16Array(indices));
  g.enableVertexAttribArray(0);
  g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0);
  g.bindTexture(g.TEXTURE_2D, g.createTexture());
  g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, g.LINEAR);
  for (let k of [g.TEXTURE_WRAP_S, g.TEXTURE_WRAP_T])
    g.texParameteri(g.TEXTURE_2D, k, g.CLAMP_TO_EDGE);
  const uniform = Object.fromEntries(
    ["cam", "actor", "action", "mood", "prop"].map((k) => [
      k,
      g.getUniformLocation(prog, k),
    ]),
  );
  let previous;
  return (s, t, amp) => {
    const sh = H, sw = Math.max(W, Math.round((H * 16) / 9));
    if (surface.width !== sw || surface.height !== sh) {
      surface.width = sw;
      surface.height = sh;
      g.viewport(0, 0, sw, sh);
    }
    if (previous !== s.m) {
      let src = s.m.el;
      if (Math.abs(s.m.w / s.m.h - 16 / 9) > 0.02) {
        src = el("canvas", { width: 1920, height: 1080 });
        cover(src.getContext("2d"), s.m.el, 1920, 1080);
      }
      g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, src);
      previous = s.m;
    }
    const u = t / s.duration,
      b = Math.tanh(5 * (u - 0.5)),
      sil = s.gesture === "still",
      power = sil ? 0 : s.strength;
    let open = amp,
      round = 0;
    if (s.visemes.length) [open, round] = mouthAt(s.visemes, t - s.offset);
    else if (s.events.length) {
      open = 0;
      const v = t - s.offset;
      for (const [ph, a, h] of s.events) {
        if (a - 0.08 > v || h + 0.08 < v) continue;
        const w = Math.exp(
          -(((v - (a + h) / 2 + 0.022) / Math.max(0.043, (h - a) * 0.64)) ** 2),
        );
        if ("ou".includes(ph)) round = Math.max(round, w);
        open = Math.max(
          open,
          w *
            ("a".includes(ph)
              ? 0.99
              : "eoiu".includes(ph)
                ? 0.59
                : "bmpβ .^$ˈ".includes(ph)
                  ? 0
                  : 0.13),
        );
      }
    } else if (!s.voice && s.gesture === "talk")
      open = 0.22 + 0.54 * Math.abs(Math.sin(t * 13));
    const a =
      power *
      (s.gesture === "deny"
        ? 0.215 * Math.sin(7 * t)
        : 0.068 * b + 0.035 * Math.sin(t * 2.5));
    const pitch =
      power *
      (s.gesture === "nod"
        ? 0.18 * Math.sin(6 * t)
        : 0.034 * Math.sin(t * 3.6) + open * 0.035);
    const fixed = s.camera === "fixed";
    g.uniform4f(
      uniform.cam,
      s.camera === "pan" ? 0.087 * b : 0,
      0,
      fixed
        ? 1.02
        : s.camera === "pan"
          ? 1.14
          : 1.045 + 0.105 * (s.camera === "out" ? 1 - u : u),
      0,
    );
    g.uniform4f(uniform.actor, ...s.mouth, s.size, s.tilt || 0);
    g.uniform2f(uniform.prop, ...s.hand);
    g.uniform4f(
      uniform.action,
      a,
      pitch,
      power * 0.028 * Math.sin(2.25 * t),
      s.gesture === "listen" ? 0 : open * power,
    );
    g.uniform4f(
      uniform.mood,
      0.037 * b * power,
      power * (s.gesture === "reach" ? 0.207 : 0.018) * b,
      round * power,
      power * Math.exp(-1 * (((t - 0.86) % 3.31) / 0.068) ** 2),
    );
    g.clear(g.COLOR_BUFFER_BIT);
    g.drawElements(g.TRIANGLES, indices.length, g.UNSIGNED_SHORT, 0);
    ctx.drawImage(surface, clamp((s.mouth[0] / 960) * sw - W / 2, 0, sw - W), 0, W, H, 0, 0, W, H);
  };
}
/* Visemas con coarticulación: mismas formas y transiciones que studio/interpretacion.py */
const MOUTH = { sil: [0, 0], PBM: [0, 0.1], FV: [0.12, 0], A: [1, 0], E: [0.58, 0], I: [0.32, 0], O: [0.62, 0.8], U: [0.3, 1], LNT: [0.26, 0], S: [0.16, 0], KG: [0.3, 0], R: [0.28, 0.1], CH: [0.24, 0.55], J: [0.26, 0] };
function mouthAt(list, t) {
  let weight = 0, a = 0, r = 0;
  for (const x of list) {
    const edge = Math.min(0.045, Math.max(0.02, (x.end - x.start) / 2)), d = Math.max(x.start - t, t - x.end);
    if (d >= edge) continue;
    const w = d <= -edge ? 1 : 0.5 + 0.5 * Math.cos((Math.PI * (d + edge)) / (2 * edge)), m = MOUTH[x.v] || MOUTH.sil;
    weight += w; a += w * m[0]; r += w * m[1];
  }
  return [a / Math.max(weight, 1), r / Math.max(weight, 1)];
}
function gradeGL() {
  const c = document.createElement("canvas"), g = c.getContext("webgl2", { alpha: false, antialias: false, preserveDrawingBuffer: true });
  if (!g) return null;
  const p = g.createProgram();
  for (const [type, src] of [[g.VERTEX_SHADER, `#version 300 es
in vec2 a;out vec2 uv;void main(){uv=a;gl_Position=vec4(a*vec2(2.,-2.)+vec2(-1.,1.),0.,1.);}`], [g.FRAGMENT_SHADER, `#version 300 es
precision highp float;in vec2 uv;uniform sampler2D s;uniform vec4 a,b;uniform vec4 d;out vec4 o;
float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
void main(){vec3 c=pow(texture(s,uv).rgb,vec3(2.2))*exp2(a.x)*vec3(1.+.22*a.w,1.+.12*b.x,1.-.22*a.w)*b.z;
c=pow(max(c,0.),vec3(1./2.2));c=(c-.42)*a.y+.42+b.y*(1.-c);float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,a.z);
vec2 v=uv-.5;c*=1.-b.w*smoothstep(.12,.62,dot(v,v)*1.6);c+=(h(floor(uv*d.xy)+d.z*17.)-.5)*.13*d.w*(1.-l*.6);o=vec4(clamp(c,0.,1.),1.);}`]]) {
    const sh = g.createShader(type); g.shaderSource(sh, src); g.compileShader(sh);
    if (!g.getShaderParameter(sh, g.COMPILE_STATUS)) throw Error(g.getShaderInfoLog(sh));
    g.attachShader(p, sh);
  }
  g.linkProgram(p); g.useProgram(p);
  g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), g.STATIC_DRAW);
  const at = g.getAttribLocation(p, "a"); g.enableVertexAttribArray(at); g.vertexAttribPointer(at, 2, g.FLOAT, false, 0, 0);
  g.bindTexture(g.TEXTURE_2D, g.createTexture());
  for (const k of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, k, g.LINEAR);
  for (const k of [g.TEXTURE_WRAP_S, g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D, k, g.CLAMP_TO_EDGE);
  const u = Object.fromEntries(["a", "b", "d"].map((k) => [k, g.getUniformLocation(p, k)]));
  return (q, frame) => {
    if (c.width !== W || c.height !== H) { c.width = W; c.height = H; g.viewport(0, 0, W, H); }
    g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, screenCanvas);
    g.uniform4f(u.a, q.exposure, q.contrast, q.saturation, q.temperature); g.uniform4f(u.b, q.tint, q.lift, q.gain, q.vignette);
    g.uniform4f(u.d, BW, BH, frame % 997, q.grain);
    g.drawArrays(g.TRIANGLE_STRIP, 0, 4); ctx.drawImage(c, 0, 0);
  };
}
let drawGL, drawGrade;
try { drawGL = sceneGL(); drawGrade = gradeGL(); } catch (e) { console.warn(e); }
function resize(w, h) {
  W = w; H = h; BW = w > h ? 1280 : 720; BH = w > h ? 720 : 1280;
  if (screenCanvas.width !== w || screenCanvas.height !== h) { screenCanvas.width = w; screenCanvas.height = h; }
}
const preview = () => ($("aspect").value === "v" ? resize(720, 1280) : resize(1280, 720));
function draw(s, t, amp = 0, at = time) {
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.fillStyle = "#07090d"; ctx.fillRect(0, 0, W, H);
  if (s) {
    const warp = drawGL && !s.m.video && s.gesture !== "still";
    if (warp) drawGL(s, t, amp);
    else {
      const u = t / s.duration, e = u * u * (3 - 2 * u); // aceleración suave en los movimientos de cámara
      const fit = s.m.card ? Math.min(W / s.m.w, H / s.m.h) / Math.max(W / s.m.w, H / s.m.h) : 1; // el cartón se ve entero
      const z = fit !== 1 ? fit : s.camera === "in" ? 1.02 + 0.09 * e : s.camera === "out" ? 1.11 - 0.09 * e : s.camera === "pan" ? 1.12 : 1;
      cover(ctx, s.m.el, W, H, z, s.camera === "pan" ? 0.05 - 0.1 * e : 0);
    }
    if (drawGrade && Object.entries(GRADES).some(([k, v]) => s.grade[k] !== v[3])) drawGrade(s.grade, Math.round(at * 24));
    if (s.transition === "fade") {
      const d = Math.min(0.5, s.duration / 3), a = Math.max(0, 1 - t / d, 1 - (s.duration - t) / d);
      if (a > 0) { ctx.fillStyle = `rgba(0,0,0,${Math.min(1, a)})`; ctx.fillRect(0, 0, W, H); }
    }
  }
  ctx.setTransform(W / BW, 0, 0, H / BH, 0, 0);
  if (!s) {
    ctx.fillStyle = "#97a1b2"; ctx.font = "26px system-ui"; ctx.textAlign = "center"; ctx.fillText("Añade un plano para empezar", BW / 2, BH / 2); return;
  }
  if ($("watermark").checked) {
    ctx.save(); ctx.font = "600 25px system-ui, sans-serif"; ctx.textAlign = "right"; ctx.textBaseline = "top"; ctx.fillStyle = "rgba(255,255,255,.76)";
    ctx.shadowColor = "rgba(0,0,0,.65)"; ctx.shadowBlur = 5; ctx.fillText("BySP Studios", BW - 40, 32); ctx.restore();
  }
  for (const x of items) if (x.track === "title" && at >= x.start && at < x.start + x.duration) {
    const k = Math.min(1, (at - x.start) / 0.35, (x.start + x.duration - at) / 0.35);
    ctx.save(); ctx.globalAlpha = Math.max(0, k); ctx.fillStyle = "#fff"; ctx.textAlign = "center"; ctx.shadowColor = "#000b"; ctx.shadowBlur = 12; ctx.font = "600 58px system-ui, sans-serif";
    const ls = wrap(ctx, x.text, BW * 0.82); ls.forEach((l, i) => ctx.fillText(l, BW / 2, BH * 0.5 + (i - (ls.length - 1) / 2) * 70)); ctx.restore();
  }
  const cue = $("subs").checked && subtitle(s, t);
  if (cue) {
    ctx.textAlign = "center"; ctx.lineJoin = "round"; ctx.lineWidth = 6; ctx.font = "600 34px system-ui, sans-serif"; ctx.strokeStyle = "#0b0d11"; ctx.fillStyle = "#fff";
    const ls = wrap(ctx, cue, BW * 0.84);
    ls.forEach((l, i) => { const y = BH * 0.905 - 43 * (ls.length - 1 - i); ctx.strokeText(l, BW / 2, y); ctx.fillText(l, BW / 2, y); });
  }
}
/** Trozos de subtítulo de un plano: [texto, inicio, fin] relativos al plano. Hasta 42 caracteres por línea y dos líneas. */
function cues(s) {
  const text = s.line.replace(/\[[^\]]*\]/g, " ").replace(/\s+/g, " ").trim();
  if (!text) return [];
  const parts = [""];
  for (const w of text.split(" ")) {
    const i = parts.length - 1;
    if (parts[i].length + w.length > 76 || (/[.?!…]$/.test(parts[i]) && parts[i].length > 40)) parts.push(w); else parts[i] += (parts[i] ? " " : "") + w;
  }
  const from = s.offset, end = s.voice && s.voiceDuration ? Math.min(s.duration, from + s.voiceDuration + 0.35) : s.duration, total = parts.reduce((a, b) => a + b.length, 0);
  let t = from;
  return parts.map((p) => { const a = t; t += ((end - from) * p.length) / total; return [p, a, t]; });
}
const subtitle = (s, t) => cues(s).find((c) => t >= c[1] && t < c[2])?.[0];

/* ---------- proyectos ---------- */
async function unzip(file) {
  if (file.size > 400 * 1024 * 1024) throw Error("ZIP superior a 400 MB.");
  const buf = await file.arrayBuffer(),
    view = new DataView(buf),
    u = (i) => view.getUint16(i, true),
    d = (i) => view.getUint32(i, true),
    dec = new TextDecoder(),
    entries = new Map();
  let p = buf.byteLength - 22;
  while (p >= 0 && p > buf.byteLength - 65558 && d(p) !== 0x06054b50) p--;
  if (p < 0 || d(p) !== 0x06054b50) throw Error("Archivo ZIP inválido");
  let cursor = d(p + 16);
  for (let n = 0; n < u(p + 10); n++) {
    if (d(cursor) !== 0x02014b50) throw Error("Directorio ZIP incompleto");
    const filename = dec.decode(
      new Uint8Array(buf, cursor + 46, u(cursor + 28)),
    );
    entries.set(filename, cursor);
    cursor += 46 + u(cursor + 28) + u(cursor + 30) + u(cursor + 32);
  }
  let budget = 180 * 1024 * 1024;
  return async (name, type) => {
    const entry = entries.get("scene8/" + name);
    if (entry == null) throw Error("Falta " + name + " en el proyecto V8.");
    const pos = d(entry + 42),
      a = pos + 30 + u(pos + 26) + u(pos + 28),
      size = d(entry + 24),
      codec = u(entry + 10);
    if (
      ![0, 8].includes(codec) ||
      size > 16000000 ||
      size > budget ||
      d(pos) !== 0x04034b50
    )
      throw Error("Entrada no admitida.");
    let blob = new Blob([buf.slice(a, a + d(entry + 20))], { type });
    if (codec === 8) {
      const r = blob
          .stream()
          .pipeThrough(new DecompressionStream("deflate-raw"))
          .getReader(),
        parts = [];
      let total = 0;
      while (true) {
        const next = await r.read();
        if (next.done) break;
        total += next.value.length;
        if (total > size) {
          await r.cancel();
          throw Error("Tamaño ZIP incompatible.");
        }
        parts.push(next.value);
      }
      blob = new Blob(parts, { type });
    }
    if (blob.size !== size) throw Error("Entrada truncada");
    budget -= size;
    return type ? dataURL(blob) : blob.text();
  };
}
async function v8(file) {
  const read = await unzip(file),
    plan = JSON.parse(await read("montaje.json")),
    cast = JSON.parse(await read("cast.json")),
    lines = (await read("guion.txt")).trim().split(/\r?\n/);
  if (!Array.isArray(plan) || plan.length !== lines.length || plan.length > 500)
    throw Error("Montaje y guion no coinciden.");
  const views = [],
    result = [];
  for (let j = 0; j < 9; j++) {
    note("Preparando lámina " + (j + 1) + " de 9");
    const img = (await media(await read(j + ".png", "image/png"))).el,
      w = Math.floor(img.width / 2),
      h = Math.floor(img.height / 2);
    const c = document.createElement("canvas");
    c.width = 960;
    c.height = 540;
    for (let k = 0; k < 4; k++) {
      c.getContext("2d").drawImage(
        img,
        (k % 2) * w + 3,
        Math.floor(k / 2) * h + 3,
        w - 6,
        h - 6,
        0,
        0,
        960,
        540,
      );
      views.push(await media(c.toDataURL("image/jpeg", 0.96)));
    }
  }
  const hands = {
    0: [498, 353],
    3: [570, 453],
    8: [661, 348],
    12: [564, 390],
    18: [233, 430],
    19: [544, 322],
    20: [415, 288],
    24: [521, 431],
    26: [598, 403],
    34: [370, 216],
  };
  for (let i = 0; i < plan.length; i++) {
    const { shot, who, start, end, voice, events } = plan[i],
      s = make(views[shot]);
    const roles = { 0: "IL", 3: "IL", 8: "IL", 11: "ILR" }[shot] || who;
    const face = [5, 7, 15, 30, 35].includes(shot)
      ? null
      : cast[shot]?.[roles.indexOf(who)];
    Object.assign(s, {
      line: lines[i].replace(/^\d+\s+\S+\s+/, ""),
      name: { I: "Inés", R: "Rosa", L: "Leo" }[who] || who,
      duration: end - start,
      offset: voice - start,
      events: face ? events : [],
      voice: await read("voices/" + i + ".wav", "audio/wav"),
      camera: i % 3 ? "in" : "out",
      gesture: hands[shot] ? "reach" : face ? "talk" : "still",
      hand: hands[shot] || s.hand,
    });
    if (face) {
      s.mouth = [
        (face[10] + face[12]) / 2,
        (face[11] + face[13]) / 2 - 0.016 * face[3],
      ];
      s.size = face[3];
      s.tilt = Math.atan2(face[13] - face[11], face[12] - face[10]);
    }
    result.push(validate(s));
  }
  return result;
}
function validate(s) {
  const ok = s.m && Number.isFinite(s.duration) && s.duration >= 0.25 && s.duration <= 300 && Number.isFinite(s.offset) && s.offset >= 0 && s.offset <= s.duration &&
    ["name", "line", "voice"].every((k) => typeof s[k] === "string") && (!s.voice || /^data:audio\/[a-z0-9.+-]+;base64,/i.test(s.voice)) &&
    [s.mouth, s.hand].every((p) => Array.isArray(p) && p.length === 2 && p.every(Number.isFinite)) && Number.isFinite(s.size) && Number.isFinite(s.strength) &&
    Array.isArray(s.events) && s.events.every((x) => Array.isArray(x) && typeof x[0] === "string" && Number.isFinite(x[1]) && Number.isFinite(x[2]));
  if (!ok) throw Error("Datos de plano inválidos.");
  const d = make(s.m), g = s.grade || {};
  return { ...d, ...Object.fromEntries(Object.keys(d).filter((k) => k in s).map((k) => [k, s[k]])), tilt: num(s.tilt, 0, -4, 4),
    action: String(s.action || "").slice(0, 600), scene: String(s.scene || "").slice(0, 120), trim: num(s.trim, 0, 0, 3600), transition: s.transition === "fade" ? "fade" : "cut",
    voiceDuration: num(s.voiceDuration, 0, 0, 300),
    grade: Object.fromEntries(Object.entries(GRADES).map(([k, v]) => [k, num(g[k], v[3], v[1], v[2])])),
    visemes: Array.isArray(s.visemes) ? s.visemes.filter((x) => x && typeof x.v === "string" && Number.isFinite(x.start) && Number.isFinite(x.end)) : [] };
}
function validItem(x) {
  if (!["title", "fx", "music"].includes(x.track) || !Number.isFinite(x.start) || x.start < 0 || !Number.isFinite(x.duration) || x.duration <= 0) throw Error("Clip inválido.");
  if (x.track !== "title" && !/^data:audio\/[a-z0-9.+-]+;base64,/i.test(x.data || "")) throw Error("Audio de pista inválido.");
  return { id: crypto.randomUUID(), track: x.track, start: x.start, duration: x.duration, gain: num(x.gain, 0, -60, 12), text: String(x.text || "").slice(0, 160), data: x.data || "", name: String(x.name || "").slice(0, 80) };
}
async function restore(file) {
  if (file.size > 450 * 1024 * 1024) throw Error("El proyecto excede 450 MB.");
  let obj; try { obj = JSON.parse(await file.text()); } catch { throw Error("El archivo no es un proyecto JSON."); }
  if (![1, 2].includes(obj.version) || !Array.isArray(obj.media) || !Array.isArray(obj.shots) || obj.shots.length > 1000) throw Error("Proyecto VideoScope inválido.");
  const images = [];
  for (const item of obj.media) images.push(await media(typeof item === "string" ? item : item.data));
  return { shots: obj.shots.map((s) => validate({ ...s, m: images[s.m] })), items: (obj.items || []).map(validItem), name: String(obj.name || file.name.replace(/\.json$/i, "")).slice(0, 120),
    cast: obj.cast && typeof obj.cast === "object" ? obj.cast : {}, script: String(obj.script || ""), settings: obj.settings || {} };
}
function link(blob, name) {
  if (downloadURL) URL.revokeObjectURL(downloadURL);
  const a = $("download"); a.hidden = false; a.download = name; a.href = downloadURL = URL.createObjectURL(blob); a.textContent = "Descargar " + name; a.click();
}
const slug = () => $("projectName").value.normalize("NFD").replace(/[^\w ]/g, "").trim().replace(/\s+/g, "-") || "VideoScope";
function save() {
  const assets = [...new Set(shots.map((s) => s.m))];
  link(new Blob([JSON.stringify({ version: 2, name: $("projectName").value, script: $("script").value, cast, items,
    settings: { aspect: $("aspect").value, res: $("res").value, fps: $("fps").value, format: $("format").value, subs: $("subs").checked, loud: $("loud").checked },
    media: assets.map((m) => m.data), shots: shots.map((s) => ({ ...s, m: assets.indexOf(s.m) })) })], { type: "application/json" }), slug() + ".videoscope.json");
  dirty = false;
}
const snapshot = () => ({ shots: shots.map((s) => ({ ...s, grade: { ...s.grade } })), items: items.map((x) => ({ ...x })), cast: { ...cast }, selected });
function edit(fn) { past.push(snapshot()); if (past.length > 60) past.shift(); future = []; dirty = true; return fn(); }
function travel(from, to) { if (mode || !from.length) return; to.push(snapshot()); ({ shots, items, cast, selected } = from.pop()); picked = null; dirty = true; refresh(); }

/* ---------- línea de tiempo ---------- */
function updateClock() {
  $("clock").textContent = clock(time) + " / " + clock(length()); $("scrub").max = length() || 1; $("scrub").value = time; $("head").style.left = time * zoom + "px";
}
function select(i, position) {
  selected = clamp(i, 0, Math.max(0, shots.length - 1));
  const s = shots[selected];
  time = clamp(position ?? start(selected), 0, length());
  for (const key of fields) { $(key).disabled = !s; if (s) $(key).value = s[key]; }
  $("trim").disabled = !s?.m.video;
  $("title").textContent = s ? "Plano " + (selected + 1) + (s.scene ? " · " + s.scene : "") : "Plano";
  $("voiceInfo").textContent = !s?.voice ? "Sin voz" : s.visemes.length ? "Voz con tiempos de fonema del modelo" : s.events.length ? "Voz con tiempos de fonemas importados" : "Voz sincronizada por volumen";
  [...$("strip").children].forEach((c, j) => c.classList.toggle("on", j === selected && !picked));
  for (const c of document.querySelectorAll(".clip[data-item]")) c.classList.toggle("on", c.dataset.item === picked);
  const x = items.find((k) => k.id === picked);
  $("itemPanel").hidden = !x || page !== "edit";
  for (const e of document.querySelectorAll(".needs-shot")) e.hidden = !s || (e.dataset.page === "edit" && !!x) || e.dataset.page !== page;
  $("noShot").hidden = !!s || !["edit", "color"].includes(page);
  if (x) { $("itemTitle").textContent = { title: "Título", fx: "Efecto", music: "Música" }[x.track]; $("itemText").value = x.text; $("itemStart").value = +x.start.toFixed(3); $("itemDuration").value = +x.duration.toFixed(3); $("itemGain").value = x.gain; $("itemTextBox").hidden = x.track !== "title"; $("itemGainBox").hidden = x.track === "title"; }
  if (s) for (const k in GRADES) { $("g-" + k).value = s.grade[k]; $("g-" + k).title = s.grade[k]; }
  updateClock();
  if (s?.m.video && !mode) { const v = s.m.el; v.onseeked = () => { if (!mode && shots[selected] === s) draw(s, time - start(selected)); }; v.currentTime = clipTime(s, time - start(selected)); }
  draw(s, time - start(selected));
}
const clipTime = (s, t) => clamp(s.trim + t, 0, Math.max(0, s.m.el.duration - 0.001));
function clip(lane, text, at, dur, cls) {
  const b = el("button", { className: "clip " + (cls || ""), title: text }, el("span", { textContent: text })); b.style.left = at * zoom + "px"; b.style.width = Math.max(6, dur * zoom - 1) + "px"; $(lane).append(b); return b;
}
function drag(b, handler) { // handler(dx en segundos, borde, fin)
  b.addEventListener("pointerdown", (e) => {
    if (mode || e.button) return;
    const a = document.activeElement;
    if (a?.matches("input,textarea,select")) { // confirmar el campo redibuja los clips: se selecciona aquí para no perder el clic
      a.blur();
      if (!b.isConnected) { e.preventDefault(); b.onclick(); return; }
    }
    const x0 = e.clientX, edge = e.target.tagName === "U"; let moved = false;
    const move = (m) => { if (Math.abs(m.clientX - x0) > 4) moved = true; if (moved) handler((m.clientX - x0) / zoom, edge, false); };
    const up = (m) => { removeEventListener("pointermove", move); removeEventListener("pointerup", up); removeEventListener("pointercancel", up); if (moved) { b.dataset.moved = 1; handler((m.clientX - x0) / zoom, edge, true); } };
    addEventListener("pointermove", move); addEventListener("pointerup", up); addEventListener("pointercancel", up);
  });
}
function refresh(i = selected) {
  for (const k of ["strip", "lane-title", "lane-voice", "lane-fx", "lane-music"]) $(k).replaceChildren();
  $("total").textContent = shots.length + (shots.length === 1 ? " plano · " : " planos · ") + clock(length());
  const end = Math.max(length(), ...items.map((x) => x.start + x.duration), 20) + 5, width = Math.min(32000, Math.max($("lanes").clientWidth, Math.ceil(end * zoom)));
  for (const k of ["strip", "lane-title", "lane-voice", "lane-fx", "lane-music"]) $(k).style.width = width + "px";
  const r = $("ruler"); r.width = width; const g = r.getContext("2d"), step = [0.5, 1, 2, 5, 10, 30, 60].find((x) => x * zoom > 55) || 60;
  g.fillStyle = "#97a1b2"; g.font = "11px system-ui"; for (let t = 0; t * zoom < width; t += step) { g.fillRect(t * zoom, 15, 1, 7); g.fillText(clock(t), t * zoom + 3, 12); }
  let t = 0;
  shots.forEach((s, j) => {
    const at = t; t += s.duration;
    const b = clip("strip", j + 1 + (s.name ? " · " + s.name : ""), at, s.duration); b.style.backgroundImage = `url(${s.m.thumb})`; b.append(el("u"));
    b.onclick = () => { if (b.dataset.moved) return delete b.dataset.moved; if (!mode) { picked = null; select(j); } };
    drag(b, (d, edge, done) => {
      if (edge) { const v = clamp(Math.round((s.duration + d) * 100) / 100, 0.25, 300); if (done) edit(() => { shots[j].duration = v; refresh(j); }); else b.style.width = v * zoom + "px"; return; }
      b.style.transform = `translateX(${d * zoom}px)`; b.style.zIndex = 5;
      if (done) { const to = at + d + s.duration / 2; let k = locate(clamp(to, 0, length() - 0.001)); edit(() => { shots.splice(k, 0, shots.splice(j, 1)[0]); refresh(k); }); }
    });
    if (s.voice) { const v = clip("lane-voice", s.line || "Voz", at + s.offset, Math.min(s.duration - s.offset, s.voiceDuration || s.duration)); v.onclick = () => { if (!mode) { picked = null; select(j); } }; }
  });
  for (const x of items) {
    const b = clip("lane-" + x.track, x.track === "title" ? x.text : x.name, x.start, x.duration); b.dataset.item = x.id; b.append(el("u"));
    b.onclick = () => { if (b.dataset.moved) return delete b.dataset.moved; if (!mode) { picked = x.id; go("edit"); select(selected, time); } };
    drag(b, (d, edge, done) => {
      const a = edge ? x.start : Math.max(0, x.start + d), w = edge ? Math.max(0.1, x.duration + d) : x.duration;
      if (done) edit(() => { const y = items.find((k) => k.id === x.id); y.start = +a.toFixed(3); y.duration = +w.toFixed(3); picked = y.id; refresh(); }); else { b.style.left = a * zoom + "px"; b.style.width = w * zoom + "px"; }
    });
  }
  $("undo").disabled = !past.length; $("redo").disabled = !future.length; $("play").disabled = !shots.length; castPanel(); select(i, Math.min(time, length()) >= start(i) && locate(time) === i ? time : undefined);
}
function locate(at) { let t = 0; for (let i = 0; i < shots.length; i++) { t += shots[i].duration; if (t > at + 1e-6) return i; } return Math.max(0, shots.length - 1); }
function busy(on) {
  for (const e of document.querySelectorAll("button,input,select,textarea")) if (!["cancel", "stopgen"].includes(e.id)) { if (on) { e.dataset.was = e.disabled ? 1 : ""; e.disabled = true; } else if ("was" in e.dataset) { e.disabled = e.dataset.was === "1"; delete e.dataset.was; } }
  $("cancel").hidden = !on || !["play", "record", "export"].includes(mode); $("progress").hidden = !on;
  if (on) $("progress").removeAttribute("value"); else $("progress").value = 0;
}
async function job(fn) { if (mode) return; mode = "loading"; busy(true); try { await fn(); } catch (e) { fail(e); } finally { mode = ""; busy(false); if (shots.length) select(selected, time); } }

/* ---------- edición ---------- */
$("media").onchange = () => job(async () => {
  const a = []; for (const file of $("media").files) a.push(make(await media(await dataURL(file)))); $("media").value = "";
  mode = ""; busy(false);
  const s = shots[selected], i = shots.length;
  if (a.length === 1 && s?.m.card) edit(() => { s.m = a[0].m; if (s.m.video) s.duration = Math.min(300, Math.max(0.25, Math.min(s.duration, s.m.el.duration))); refresh(); });
  else edit(() => { shots.push(...a); refresh(i); });
  note(s?.m.card && a.length === 1 ? "Imagen asignada al plano del storyboard." : a.length + (a.length === 1 ? " plano añadido." : " planos añadidos."));
});
const audioLength = async (blob) => { const ac = new OfflineAudioContext(1, 1, 48000); return (await ac.decodeAudioData(await blob.arrayBuffer())).duration; };
for (const id of ["music", "fx"]) $(id).onchange = () => job(async () => {
  const f = $(id).files[0]; $(id).value = ""; if (!f) return;
  const d = await audioLength(f), data = await dataURL(f), x = validItem({ track: id, start: time, duration: id === "music" ? Math.min(d, Math.max(1, length() - time) || d) : d, gain: id === "music" ? -14 : -4, data: data.replace(/^data:[^;,]*/, "data:" + (/^audio\//.test(f.type) ? f.type.split(";")[0] : "audio/mpeg")), name: f.name });
  mode = ""; busy(false); edit(() => { items.push(x); picked = x.id; refresh(); }); note("Pista añadida. En la exportación, la música baja bajo los diálogos.");
});
$("addTitle").onclick = () => { const x = validItem({ track: "title", start: time, duration: 3, text: "Título" }); edit(() => { items.push(x); picked = x.id; go("edit"); refresh(); }); $("itemText").select(); };
for (const [id, k] of [["itemText", "text"], ["itemStart", "start"], ["itemDuration", "duration"], ["itemGain", "gain"]]) $(id).onchange = () => {
  const x = items.find((y) => y.id === picked); if (!x) return;
  edit(() => { x[k] = k === "text" ? $(id).value.slice(0, 160) : num(parseFloat($(id).value), x[k], ...{ start: [0, 36000], duration: [0.1, 36000], gain: [-60, 12] }[k]); refresh(); });
};
$("itemRemove").onclick = () => edit(() => { items = items.filter((x) => x.id !== picked); picked = null; refresh(); });
$("project").onchange = () => job(async () => {
  const f = $("project").files[0]; $("project").value = ""; if (!f) return;
  const p = f.name.toLowerCase().endsWith(".zip") ? { shots: (await v8(f)).map((s) => validate(s)), items: [], cast: {}, script: "", name: f.name.replace(/\.zip$/i, ""), settings: {} } : await restore(f);
  if (!p.shots.length && !p.script) throw Error("El proyecto está vacío.");
  mode = ""; busy(false);
  edit(() => { ({ shots, items, cast } = p); picked = null; $("projectName").value = p.name; $("script").value = p.script; $("watermark").checked = false;
    for (const k of ["aspect", "res", "fps", "format"]) if ([...$(k).options].some((o) => o.value === String(p.settings[k]))) $(k).value = p.settings[k];
    for (const k of ["subs", "loud"]) if (typeof p.settings[k] === "boolean") $(k).checked = p.settings[k];
    preview(); refresh(0); });
  dirty = false; note("Proyecto abierto: " + shots.length + " planos.");
});
$("voice").onchange = () => job(async () => { const s = shots[selected], f = $("voice").files[0]; $("voice").value = ""; if (s && f) { await attachVoice(s, f); note("Voz añadida al plano."); } });
async function attachVoice(s, blob, visemes = []) {
  const d = await audioLength(blob), data = await dataURL(blob);
  if (d > 299) throw Error("Divide la voz en fragmentos de menos de 299 s.");
  edit(() => Object.assign(s, { voice: data.replace(/^data:[^;,]*/, "data:" + (/^audio\//.test(blob.type) ? blob.type.split(";")[0] : "audio/mpeg")), voiceDuration: d, offset: 0, events: [], visemes, duration: Math.max(s.duration, Math.ceil((d + 0.15) * 100) / 100) }));
  refresh();
}
$("mute").onclick = () => { const s = shots[selected]; if (s) edit(() => { Object.assign(s, { voice: "", voiceDuration: 0, events: [], visemes: [], offset: 0 }); refresh(); }); };
$("save").onclick = () => (shots.length || $("script").value ? save() : note("Añade un plano o un guion antes de guardar."));
$("copy").onclick = () => shots.length && edit(() => { shots.splice(selected + 1, 0, { ...shots[selected], grade: { ...shots[selected].grade } }); refresh(selected + 1); });
$("remove").onclick = () => shots.length && edit(() => { shots.splice(selected, 1); refresh(clamp(selected, 0, Math.max(0, shots.length - 1))); });
for (const [id, dir] of [["back", -1], ["next", 1]]) $(id).onclick = () => { const j = selected + dir; if (shots[j]) edit(() => { [shots[j], shots[selected]] = [shots[selected], shots[j]]; refresh(j); }); };
$("split").onclick = () => {
  const s = shots[selected], t = time - start(selected); if (!s) return;
  if (t < 0.25 || s.duration - t < 0.25) return note("Coloca el cabezal dentro del plano, a más de 0,25 s de sus bordes.");
  if (s.voice && s.offset + s.voiceDuration > t) return note("La voz cruza el corte. Divide después del diálogo o quita la voz.", true);
  edit(() => { const b = { ...s, grade: { ...s.grade }, duration: s.duration - t, trim: s.trim + (s.m.video ? t : 0), voice: "", voiceDuration: 0, visemes: [], events: [], line: "", offset: 0 }; s.duration = t; shots.splice(selected + 1, 0, b); refresh(selected + 1); });
};
for (const k of fields) $(k).onchange = () => {
  const s = shots[selected]; if (!s) return;
  edit(() => {
    s[k] = ["size", "strength", "duration", "trim"].includes(k) ? num(parseFloat($(k).value), s[k], Number($(k).min), Number($(k).max)) : $(k).value;
    s.offset = clamp(s.offset, 0, s.duration - 0.05); refresh();
  });
  if (k === "line" && s.voice) note("El diálogo cambió: vuelve a generar la voz para que coincida.");
};
$("undo").onclick = () => travel(past, future); $("redo").onclick = () => travel(future, past);
$("watermark").onchange = $("subs").onchange = () => draw(shots[selected], time - start(selected));
$("aspect").onchange = () => { preview(); select(selected, time); };
$("zoom").oninput = () => { zoom = Number($("zoom").value); refresh(); };
$("scrub").oninput = () => { const t = Number($("scrub").value); picked = null; select(locate(t), t); };
$("ruler").onpointerdown = (e) => { if (mode) return; const t = clamp(e.offsetX / zoom, 0, length()); select(locate(t), t); };
screenCanvas.onclick = (e) => {
  const k = $("anchor").value, s = shots[selected]; if (mode || !s || !k) return;
  const r = screenCanvas.getBoundingClientRect(), sw = Math.max(W, (H * 16) / 9), x0 = clamp((s.mouth[0] / 960) * sw - W / 2, 0, sw - W);
  edit(() => { s[k] = [((x0 + ((e.clientX - r.left) / r.width) * W) / sw) * 960, ((e.clientY - r.top) / r.height) * 540]; if (k === "mouth") s.tilt = 0; else s.gesture = "reach"; refresh(); });
  note("Punto marcado.");
};
$("new").onclick = () => { if (dirty && !confirm("Hay cambios sin guardar. ¿Empezar un proyecto nuevo?")) return; edit(() => { shots = []; items = []; cast = {}; picked = null; $("script").value = ""; $("projectName").value = "Proyecto sin título"; $("watermark").checked = false; refresh(0); }); dirty = false; note("Proyecto nuevo."); };
addEventListener("beforeunload", (e) => { if (dirty) e.preventDefault(); });
addEventListener("keydown", (e) => {
  const k = e.key.toLowerCase();
  if ((e.ctrlKey || e.metaKey) && k === "z" && !e.target.matches("input,textarea")) { e.preventDefault(); return e.shiftKey ? travel(future, past) : travel(past, future); }
  if (e.target.matches("input,textarea,select") || e.ctrlKey || e.metaKey) return;
  if (k === " ") { e.preventDefault(); mode === "play" ? (abortExport = true) : run(false); }
  if (mode) return;
  if (k === "arrowright" || k === "arrowleft") { const f = Number($("fps").value), t = clamp((Math.round(time * f) + (k === "arrowright" ? 1 : -1)) / f, 0, length()); e.preventDefault(); select(locate(t), t); }
  if (k === "s" && page === "edit") $("split").click();
  if (k === "delete" || k === "backspace") picked ? $("itemRemove").click() : $("remove").click();
});

/* ---------- módulos ---------- */
let page = "edit";
function go(p) {
  page = p; document.body.dataset.page = p;
  for (const b of $("pages").children) { b.classList.toggle("on", b.dataset.go === p); b.setAttribute("aria-current", b.dataset.go === p ? "page" : "false"); }
  for (const e of document.querySelectorAll("main [data-page]")) e.hidden = !e.dataset.page.split(" ").includes(p);
  select(selected, time);
  if (p === "cast" && token) actors().catch(fail); if (p === "generate" && token) hardware().catch(fail); if (p === "science" && token) scenes().catch(fail); if (p === "ai" && token) aiState().catch(fail);
}
for (const b of $("pages").children) b.onclick = () => go(b.dataset.go);
for (const [k, [label, a, b]] of Object.entries(GRADES)) { const i = el("input", { type: "range", id: "g-" + k, min: a, max: b, step: 0.01 }); i.oninput = () => { const s = shots[selected]; if (s) { s.grade[k] = Number(i.value); draw(s, time - start(selected)); } }; i.onpointerdown = i.onkeydown = () => { past.push(snapshot()); future = []; dirty = true; $("undo").disabled = false; }; $("grades").append(el("label", {}, label, i)); }
$("gradeReset").onclick = () => { const s = shots[selected]; if (s) edit(() => { s.grade = neutral(); refresh(); }); };
$("gradeAll").onclick = () => { const s = shots[selected]; if (s) edit(() => { for (const x of shots) x.grade = { ...s.grade }; refresh(); }); note("Color aplicado a todos los planos."); };

$("scriptFile").onchange = () => job(async () => { const f = $("scriptFile").files[0]; $("scriptFile").value = ""; if (f) { if (f.size > 2e6) throw Error("Guion superior a 2 MB."); $("script").value = await f.text(); dirty = true; } });
function parseScript(text) {
  const out = []; let scene = "", action = "";
  const flush = () => { if (action) out.push({ scene, name: "", line: "", action }); action = ""; };
  for (const raw of text.replace(/\r/g, "").split("\n")) {
    const l = raw.trim(), d = l.match(/^([\p{Lu}][\p{Lu}\p{M}\d .'-]{0,30})(?:\s*\([^)]*\))?\s*:\s*(.+)$/u);
    if (!l) flush(); else if (/^(INT|EXT|INT\.?\/EXT)[. ]/i.test(l)) { flush(); scene = l; }
    else if (d) { flush(); for (const part of d[2].match(/.{1,470}(?:\s|$)/gu) || [d[2].slice(0, 470)]) out.push({ scene, name: d[1].trim(), line: part.trim(), action: "" }); }
    else action = (action + " " + l).trim().slice(0, 600);
  }
  flush(); return out;
}
const pace = (x) => { const words = (x.line || x.action || "").split(/\s+/).length; return Math.round(clamp(x.line ? words / 2.4 + 0.8 : 3 + words / 12, 2, 20) * 100) / 100; };
async function storyboard(p) {
  if (!p.length) throw Error("Escribe al menos una acción o un diálogo."); if (shots.length + p.length > 500) throw Error("Máximo 500 planos por proyecto.");
  const a = []; for (const x of p) a.push({ ...make(await card(x, shots.length + a.length + 1)), ...x, name: x.name.slice(0, 32), scene: x.scene.slice(0, 120), duration: pace(x) }); return a;
}
$("breakdown").onclick = () => job(async () => {
  const p = parseScript($("script").value);
  if (p.length && shots.length && !confirm("Esto añade " + p.length + " planos al final del montaje actual. ¿Continuar?")) return;
  const a = await storyboard(p), n = shots.length;
  mode = ""; busy(false); edit(() => { shots.push(...a); go("edit"); refresh(n); }); note(p.length + " planos creados. Selecciona uno y añade su imagen o vídeo para sustituir el cartón.");
});
function castPanel() {
  const names = [...new Set(shots.map((s) => s.name).filter(Boolean))];
  $("castNames").replaceChildren(...names.map((n) => el("option", { value: n })));
  $("castVoices").replaceChildren(...(names.length ? names.map((n) => {
    const sel = el("select", {}, el("option", { value: "", textContent: "Sin asignar" }), ...voices.filter((v) => v.available).map((v) => el("option", { value: v.id, textContent: v.label })));
    if (cast[n] && !voices.some((v) => v.id === cast[n])) sel.append(el("option", { value: cast[n], textContent: cast[n] }));
    sel.value = cast[n] || ""; sel.onchange = () => edit(() => { cast[n] = sel.value; $("undo").disabled = false; }); return el("label", {}, n, sel);
  }) : [el("p", { className: "dim", textContent: "Aún no hay personajes en el montaje." })]));
}

/* ---------- motor local ---------- */
let token = "", voices = [], thumbs = [];
const isLocal = ["localhost", "127.0.0.1", "[::1]"].includes(location.hostname) && location.pathname.startsWith("/videoscope/");
async function local(path, body, raw) {
  if (!token) throw Error("Conecta el motor local primero.");
  const r = await fetch(path, { method: body ? "POST" : "GET", headers: { "X-Token": token, "Content-Type": raw ? "application/octet-stream" : "application/json" }, body: body ? (raw ? body : JSON.stringify(body)) : undefined, mode: "same-origin", redirect: "error", cache: "no-store" });
  if (!r.ok) { let m = ""; try { m = (await r.json()).error; } catch {} throw Error(r.status === 401 ? "Token incorrecto." : "Motor local: " + (m || "error " + r.status)); }
  return r;
}
async function connect(value) {
  token = value.trim(); if (!token) throw Error("Introduce el token de tu servidor local.");
  try {
    const c = await (await local("/api/vs/voices")).json();
    voices = Object.entries(c.voices).map(([id, v]) => ({ id, ...v }));
    for (const id of ["speaker", "actorVoice"]) { const keep = id === "actorVoice" ? [el("option", { value: "", textContent: "Sin asignar" })] : []; $(id).replaceChildren(...keep, ...voices.map((v) => el("option", { value: v.id, textContent: v.label + (v.available ? "" : " (no disponible)"), disabled: !v.available, title: v.reason || "" }))); }
    $("speaker").value = voices.find((v) => v.id === c.default)?.available ? c.default : voices.find((v) => v.available)?.id || "";
    $("emotion").replaceChildren(...Object.entries(c.emotions).map(([value, textContent]) => el("option", { value, textContent })));
    $("engine").textContent = "Motor conectado"; $("engine").classList.add("ok"); $("engineOff").hidden = true; $("engineOn").hidden = false; $("medical").href = "/?token=" + encodeURIComponent(token); exportHint(); castPanel();
    note(voices.filter((v) => v.available).length + " voces disponibles en este equipo.");
  } catch (e) { token = ""; hush(); $("engine").textContent = "Motor sin conectar"; $("engine").classList.remove("ok"); $("engineOff").hidden = false; $("engineOn").hidden = true; exportHint(); throw e; }
}
$("engine").onclick = () => go("ai");
$("engineConnect").onclick = () => job(() => connect($("engineToken2").value));
$("loadVoices").onclick = () => job(() => connect($("engineToken").value));
async function perform(s, voice, emotion) {
  if (!s.line.trim() || !voice) throw Error("Hace falta un diálogo y una voz.");
  const r = await (await local("/api/vs/perform", { text: s.line, voice, speed: Number($("speed").value), emotion: emotion || $("emotion").value || "neutral", intensity: Number($("intensity").value), breaths: $("breaths").checked })).json();
  if (!/^\/out\/_say\/[a-f0-9]+\.wav$/.test(r.wav)) throw Error("Ruta de audio inválida.");
  const b = await (await local(r.wav)).blob(); return [b.slice(0, b.size, "audio/wav"), r.visemes];
}
$("synthesize").onclick = () => job(async () => { const s = shots[selected]; if (!s) return; note("Generando la voz…"); await attachVoice(s, ...(await perform(s, $("speaker").value))); if (s.name && !cast[s.name]) cast[s.name] = $("speaker").value; note("Voz añadida con tiempos de fonema."); });
$("audition").onclick = () => job(async () => { const s = shots[selected]; if (!s) return; note("Generando la prueba…"); const [b] = await perform(s, $("speaker").value), u = URL.createObjectURL(b), a = new Audio(u); a.onended = () => URL.revokeObjectURL(u); await a.play(); note("Reproduciendo la prueba. El plano no ha cambiado."); });
$("synthesizeAll").onclick = () => job(async () => {
  const todo = shots.filter((s) => s.line.trim() && !s.voice), no = todo.find((s) => !(cast[s.name] || $("speaker").value)); if (!todo.length) return note("Todos los diálogos tienen voz."); if (no) throw Error("Asigna una voz a " + (no.name || "todos los personajes") + ".");
  for (let i = 0; i < todo.length; i++) { note(`Voz ${i + 1} de ${todo.length}`); $("progress").value = i / todo.length; await attachVoice(todo[i], ...(await perform(todo[i], cast[todo[i].name] || $("speaker").value))); }
  note(todo.length + " diálogos generados.");
});
async function actors() {
  const { actors: list } = await (await local("/api/vs/actors")).json(); thumbs.forEach(URL.revokeObjectURL); thumbs = [];
  const cards = [];
  for (const a of list) {
    const c = el("div", { className: "card" });
    if (a.references[0]) { const u = URL.createObjectURL(await (await local(`/api/vs/actors/${a.id}/${a.references[0]}`)).blob()); thumbs.push(u); c.append(el("img", { src: u, alt: "Referencia de " + a.name })); }
    const ref = el("input", { className: "pick", type: "file", accept: "image/png,image/jpeg,image/webp" });
    ref.onchange = () => job(async () => { if (ref.files[0]) { await local("/api/vs/actors/reference", { id: a.id, data: await dataURL(ref.files[0]) }); await actors(); note("Referencia guardada sin metadatos de ubicación."); } });
    const b = (t, fn) => el("button", { textContent: t, onclick: () => job(fn) });
    c.append(el("b", { textContent: a.name }), el("p", { className: "dim", textContent: (a.kind === "real" ? "Persona real autorizada" : "Personaje sintético") + ` · ${a.references.length} referencias · ${a.history.length} proyectos` }),
      el("div", { className: "row" }, b("Editar", async () => fillActor(a)), el("label", { className: "file", textContent: "Referencia" }, ref),
        b("Usar aquí", async () => { await local("/api/vs/actors/use", { id: a.id, project: $("projectName").value }); if (a.voice) cast[a.name] = a.voice; castPanel(); await actors(); note(a.name + " añadido al proyecto. Escribe su nombre en los planos."); }),
        b("Borrar", async () => { if (confirm("¿Borrar a " + a.name + " y sus referencias de este equipo?")) { await local("/api/vs/actors/delete", { id: a.id }); await actors(); } })));
    cards.push(c);
  }
  $("actors").replaceChildren(...(cards.length ? cards : [el("p", { className: "dim", textContent: "Crea tu primer actor con el formulario." })]));
}
let actorId = "";
function fillActor(a) { actorId = a?.id || ""; $("actorTitle").textContent = a ? a.name : "Nuevo actor"; const f = $("actorForm"); f.reset(); if (a) for (const e of f.elements) if (e.name) { if (e.type === "checkbox") e.checked = a[e.name]; else e.value = Array.isArray(a[e.name]) ? a[e.name].join("\n") : a[e.name]; } }
$("actorNew").onclick = () => fillActor();
$("actorForm").onsubmit = (e) => { e.preventDefault(); const d = { id: actorId || undefined }; for (const i of $("actorForm").elements) if (i.name) d[i.name] = i.type === "checkbox" ? i.checked : i.name === "allowed_projects" ? i.value.split("\n").map((x) => x.trim()).filter(Boolean) : i.value; job(async () => { fillActor(await (await local("/api/vs/actors/save", d)).json()); await actors(); note("Actor guardado en tu carpeta privada."); }); };
async function hardware() {
  const h = await (await local("/api/vs/status")).json();
  $("hardware").replaceChildren(el("p", {}, el("b", { textContent: h.label })), el("p", { textContent: `${h.cpus} núcleos · ${h.ram_gb} GB de RAM · ${h.gpus.map((g) => g.name + " " + g.vram_gb + " GB").join(", ") || "sin GPU NVIDIA"}` }), el("p", { textContent: h.consejo }), el("p", { textContent: h.ffmpeg ? "FFmpeg disponible" : "Falta FFmpeg: instálalo para exportar" }));
  const { models } = await (await local("/api/vs/models?all=1&task=" + $("task").value)).json(), t = el("table", {}, el("tr", {}, ...["Modelo", "Uso comercial", "Memoria", "Estado"].map((x) => el("th", { textContent: x }))));
  for (const m of models) t.append(el("tr", {}, el("td", {}, el("b", { textContent: m.nombre })), el("td", { textContent: { si: "Sí", condicionado: "Con condiciones", no: "No" }[m.comercial] + " · " + m.licencia + (m.nota ? ". " + m.nota : "") }), el("td", { textContent: (m.vram_gb ? m.vram_gb + " GB de VRAM" : "Funciona en CPU") + (m.cabe ? "" : " · no cabe en este equipo") }), el("td", { textContent: { probado: "Integrado y probado", conector: "Conector disponible, sin validar aquí", evaluado: "Solo evaluado, sin integrar" }[m.estado] })));
  $("models").replaceChildren(el("div", { className: "scroll" }, t));
}
$("task").onchange = () => token && hardware().catch(fail);
async function scenes() {
  const all = await (await local("/api/bioscenes")).json();
  $("bioscenes").replaceChildren(...Object.entries(all).map(([f, doc]) => el("div", { className: "card" }, el("b", { textContent: doc.title || doc.meta?.title || f }), el("p", { className: "dim", textContent: f }), el("button", { textContent: "Producir borrador y añadir", onclick: () => job(async () => {
    const { job: id } = await (await local("/api/bioscene/produce", { doc, quality: "preview" })).json();
    for (;;) { await new Promise((r) => setTimeout(r, 2000)); const j = await (await local("/api/jobs/" + id)).json(); note(j.log.at(-1)?.slice(0, 160) || "En cola"); if (j.status === "error") throw Error("El motor médico no pudo producir la escena."); if (j.status !== "done") continue;
      const m = await media(await dataURL((await (await local(j.result.mp4)).blob()).slice(0, undefined, "video/mp4"))); mode = ""; busy(false); edit(() => { shots.push({ ...make(m), name: "Ciencia" }); refresh(shots.length - 1); }); note("Escena científica añadida al montaje."); return; }
  }) }))));
}

/* ---------- reproducción y exportación ---------- */
const range = () => { const k = $("scope").value; if (k === "all") return [0, shots.length]; let a = selected, b = selected + 1; if (k === "scene") { const n = shots[selected].scene; while (a > 0 && shots[a - 1].scene === n) a--; while (b < shots.length && shots[b].scene === n) b++; } return [a, b]; };
function audioCues(from, until) { // [data, inicio en el tramo, salto, duración, dB, fondo]
  const out = [], add = (data, at, dur, gain, duck) => { const a = Math.max(at, from), b = Math.min(at + dur, until); if (b - a > 0.001) out.push({ data, start: a - from, skip: a - at, duration: b - a, gain, duck, fade: duck ? 0.4 : 0.004 }); };
  shots.forEach((s, i) => s.voice && add(s.voice, start(i) + s.offset, Math.min(s.duration - s.offset, s.voiceDuration || 300), 0, false));
  for (const x of items) if (x.track !== "title") add(x.data, x.start, x.duration, x.gain, x.track === "music");
  return out;
}
const bytes = (d) => Uint8Array.from(atob(d.split(",")[1]), (c) => c.charCodeAt(0)).buffer;
async function envelopes(fps) { // volumen por fotograma, solo para voces sin visemas sobre imagen fija
  const map = new Map(), ac = new OfflineAudioContext(1, 1, 48000);
  for (const s of shots) if (s.voice && !s.visemes.length && !s.events.length && s.gesture !== "still" && !map.has(s.voice)) {
    const a = (await ac.decodeAudioData(bytes(s.voice))).getChannelData(0), n = Math.round(48000 / fps), e = []; for (let i = 0; i < a.length; i += n) { let m = 0; for (let j = i; j < Math.min(a.length, i + n); j++) m = Math.max(m, Math.abs(a[j])); e.push(clamp(m * 2.2 - 0.06, 0, 1)); } map.set(s.voice, e);
  } return map;
}
function seek(v, t) { if (Math.abs(v.currentTime - t) < 1e-4 && v.readyState >= 2) return; return new Promise((ok, no) => { const z = setTimeout(() => no(Error("El navegador no pudo situar el vídeo en " + t.toFixed(2) + " s.")), 15000); v.onseeked = () => { clearTimeout(z); ok(); }; v.currentTime = t; }); }
async function exportExact() {
  const [a, b] = range(), from = start(a), until = start(b), fps = Number($("fps").value), frames = Math.max(1, Math.round((until - from) * fps)), p = Number($("res").value), long = (p * 16) / 9, v = $("aspect").value === "v", w = v ? p : long, h = v ? long : p, keep = [selected, time];
  mode = "export"; abortExport = false; busy(true); let id;
  try {
    note("Preparando el audio…"); const env = await envelopes(fps);
    ({ id } = await (await local("/api/vs/export/start", { width: w, height: h, fps, frames, format: $("format").value, audio: audioCues(from, until), lufs: $("loud").checked ? -16 : undefined })).json());
    resize(w, h); const t0 = performance.now(); let sent = Promise.resolve();
    for (let n = 0; n < frames; n++) {
      if (abortExport) { await sent; throw Error("Exportación cancelada."); }
      const at = from + n / fps, i = clamp(locate(at), a, b - 1), s = shots[i], t = at - start(i);
      if (s.m.video) { const x = clipTime(s, t + 0.5 / fps); await seek(s.m.el, x); }
      time = at; draw(s, t, env.get(s.voice)?.[Math.round((t - s.offset) * fps)] || 0, at);
      const px = ctx.getImageData(0, 0, w, h).data; await sent; sent = local(`/api/vs/export/${id}/frame/${n}`, px, true); sent.catch(() => {});
      $("progress").value = n / frames; if (n % 12 === 0) { updateClock(); const eta = ((performance.now() - t0) / (n + 1)) * (frames - n) / 1000; note(`Fotograma ${n + 1} de ${frames}` + (n > 24 ? `, quedan ${clock(eta)}` : "")); }
    }
    await sent; note("Codificando y verificando…"); const r = await (await local(`/api/vs/export/${id}/finish`, {})).json(); id = null;
    link(await (await local(r.url)).blob(), r.name); note(`Exportado y verificado: ${r.report.frames} fotogramas, ${r.report.width}×${r.report.height}, ${r.report.fps} fps.`);
  } catch (e) { if (id) local(`/api/vs/export/${id}/cancel`, {}).catch(() => {}); fail(e); } finally { mode = ""; preview(); busy(false); select(...keep); }
}
async function run(record) {
  if (mode || !shots.length) return;
  const [ra, rb] = record ? range() : [0, shots.length], from = record ? start(ra) : time >= length() - 0.02 ? 0 : time, until = start(rb), keep = [selected, time];
  mode = record ? "record" : "play"; abortExport = false; busy(true); let stream, prev, ac;
  try {
    ac = new AudioContext(); await ac.resume(); const env = await envelopes(24), out = record ? ac.createMediaStreamDestination() : ac.destination, sources = [];
    for (const c of audioCues(from, until)) { const src = ac.createBufferSource(), g = ac.createGain(); src.buffer = await ac.decodeAudioData(bytes(c.data)); g.gain.value = 10 ** (c.gain / 20); src.connect(g).connect(out); sources.push([src, c]); if (abortExport) return; }
    let rec, done; const chunks = [];
    if (record) {
      stream = screenCanvas.captureStream(24); stream.addTrack(out.stream.getAudioTracks()[0]);
      const mimeType = ["video/webm;codecs=vp8,opus", "video/mp4"].find((x) => MediaRecorder.isTypeSupported(x)); if (!mimeType) throw Error("Este navegador no dispone de grabación compatible.");
      rec = new MediaRecorder(stream, { mimeType, videoBitsPerSecond: 6e6 }); rec.ondataavailable = (e) => e.data.size && chunks.push(e.data); done = new Promise((ok) => (rec.onstop = ok)); rec.onerror = () => (abortExport = true); rec.start(1000);
    }
    note(record ? "Grabando en tiempo real. Mantén la pestaña visible." : "Reproduciendo"); const base = ac.currentTime + 0.05; let last = -1;
    for (const [src, c] of sources) src.start(base + c.start, c.skip, c.duration);
    while (!abortExport) {
      time = Math.min(until, from + Math.max(0, ac.currentTime - base)); if (time >= until) break;
      const i = locate(time), s = shots[i], t = time - start(i);
      if (last !== i) { prev?.pause(); prev = s.m.video ? s.m.el : null; if (prev) { prev.onseeked = null; prev.currentTime = clipTime(s, t); if (s.trim + t < prev.duration) await prev.play().catch(() => {}); } last = i; }
      draw(s, t, env.get(s.voice)?.[Math.round((t - s.offset) * 24)] || 0); updateClock(); $("progress").value = (time - from) / (until - from); await new Promise(requestAnimationFrame);
    }
    if (rec) { rec.stop(); await done; if (!abortExport && chunks.length) link(new Blob(chunks, { type: rec.mimeType }), slug() + (rec.mimeType.includes("mp4") ? ".mp4" : ".webm")); }
    note(abortExport ? "Detenido." : record ? "Grabación terminada. Puede haber perdido fotogramas; para una exportación exacta usa el motor local." : "Fin de la reproducción.");
  } catch (e) { fail(e); } finally { prev?.pause(); stream?.getTracks().forEach((t) => t.stop()); if (ac) await ac.close(); const at = time; mode = ""; busy(false); record ? select(...keep) : select(locate(at), at); }
}
$("play").onclick = () => run(false);
$("cancel").onclick = () => (abortExport = true);
$("export").onclick = () => { if (!shots.length) return note("Añade un plano antes de exportar."); if (token) return exportExact(); if ($("aspect").value === "v" || $("format").value !== "webm" || $("res").value !== "720") note("Sin motor local solo se graba en tiempo real a 720p."); run(true); };
const exportHint = () => ($("exportMode").textContent = token ? "Exportación fotograma a fotograma con FFmpeg. El archivo se verifica antes de entregarlo." : "Sin motor local, la página graba en tiempo real a 720p y puede perder fotogramas.");
$("srt").onclick = () => {
  const f = (t) => { const m = Math.round(t * 1000); return [m / 3600000, (m / 60000) % 60, (m / 1000) % 60].map((x) => String(Math.floor(x)).padStart(2, "0")).join(":") + "," + String(m % 1000).padStart(3, "0"); };
  const out = shots.flatMap((s, i) => cues(s).map(([t, a, b]) => [t, start(i) + a, start(i) + b])); if (!out.length) return note("No hay diálogos."); link(new Blob([out.map(([t, a, b], i) => `${i + 1}\n${f(a)} --> ${f(b)}\n${t}\n`).join("\n")], { type: "application/x-subrip" }), slug() + ".srt");
};
$("board").onclick = () => job(async () => {
  if (!shots.length) throw Error("No hay planos."); const cols = 4, w = 400, h = 330, pages = Math.min(shots.length, 120), c = el("canvas", { width: cols * w + 20, height: Math.ceil(pages / cols) * h + 20 }), g = c.getContext("2d"); g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height);
  for (let i = 0; i < pages; i++) { const s = shots[i], x = 20 + (i % cols) * w, y = 20 + Math.floor(i / cols) * h; if (s.m.video) await seek(s.m.el, clipTime(s, s.duration / 2)); g.save(); g.beginPath(); g.rect(x, y, 380, 214); g.clip(); g.translate(x, y); cover(g, s.m.el, 380, 214); g.restore(); g.fillStyle = "#111"; g.font = "600 15px system-ui"; g.fillText(`${i + 1}  ${s.name}  ${s.duration.toFixed(1)} s`, x, y + 234, 380); g.font = "14px system-ui"; wrap(g, s.line || s.action, 370).slice(0, 4).forEach((l, k) => g.fillText(l, x, y + 254 + k * 18)); }
  link(await new Promise((r) => c.toBlob(r)), slug() + "-storyboard.png"); note("Storyboard listo.");
});

/* ---------- ComfyUI ---------- */
function wan(image) {
  const n = (class_type, inputs) => ({ class_type, inputs });
  const graph = {
    1: n("UNETLoader", {
      unet_name: image
        ? "wan2.1_i2v_480p_14B_fp16.safetensors"
        : "wan2.1_t2v_1.3B_fp16.safetensors",
      weight_dtype: "default",
    }),
    2: n("CLIPLoader", {
      clip_name: "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
      type: "wan",
      device: "default",
    }),
    3: n("VAELoader", { vae_name: "wan_2.1_vae.safetensors" }),
    4: n("CLIPTextEncode", { clip: ["2", 0], text: "{{prompt}}" }),
    5: n("CLIPTextEncode", {
      clip: ["2", 0],
      text: "frozen, still frame, mannequin, deformed fingers, watermark, subtitles, cuts, distorted face",
    }),
    6: n("ModelSamplingSD3", { model: ["1", 0], shift: 8 }),
    7: n("EmptyHunyuanLatentVideo", {
      width: 832,
      height: 480,
      length: 81,
      batch_size: 1,
    }),
    8: n("KSampler", {
      model: ["6", 0],
      positive: ["4", 0],
      negative: ["5", 0],
      latent_image: ["7", 0],
      seed: crypto.getRandomValues(new Uint32Array(1))[0],
      steps: 24,
      cfg: 6,
      sampler_name: "uni_pc",
      scheduler: "simple",
      denoise: 1,
    }),
    9: n("VAEDecode", { samples: ["8", 0], vae: ["3", 0] }),
    10: n("CreateVideo", { images: ["9", 0], fps: 16 }),
    11: n("SaveVideo", {
      video: ["10", 0],
      filename_prefix: "VideoScope",
      format: "mp4",
      codec: "h264",
    }),
  };
  if (image) {
    graph[12] = n("LoadImage", { image });
    graph[13] = n("CLIPVisionLoader", {
      clip_name: "clip_vision_h.safetensors",
    });
    graph[14] = n("CLIPVisionEncode", {
      clip_vision: ["13", 0],
      image: ["12", 0],
      crop: "center",
    });
    graph[7] = n("WanImageToVideo", {
      ...graph[7].inputs,
      start_image: ["12", 0],
      clip_vision_output: ["14", 0],
      positive: ["4", 0],
      negative: ["5", 0],
      vae: ["3", 0],
    });
    Object.assign(graph[8].inputs, {
      positive: ["7", 0],
      negative: ["7", 1],
      latent_image: ["7", 2],
    });
  }
  return graph;
}
function prepare(graph, idea) {
  let found = false;
  const allowed = new Set(
    Object.values(wan("image.png"))
      .map((n) => n.class_type)
      .concat([
        "EmptyHunyuanLatentVideo",
        "VAEDecodeTiled",
        "LoraLoaderModelOnly",
        "ModelSamplingFlux",
      ]),
  );
  for (const [id, n] of Object.entries(graph)) {
    if (!/^\d+$/.test(id) || !allowed.has(n.class_type) || !n.inputs)
      throw Error("Flujo incompatible. Usa nodos locales Wan.");
    for (const v of Object.values(n.inputs))
      if (typeof v === "string" && /(\.\.|:\/\/|^[/\\])/.test(v))
        throw Error("Ruta externa o relativa no permitida.");
    if (n.class_type === "SaveVideo") n.inputs.filename_prefix = "VideoScope";
    if (
      n.class_type === "CLIPTextEncode" &&
      n.inputs.text?.includes("{{prompt}}")
    ) {
      n.inputs.text = n.inputs.text.replaceAll("{{prompt}}", () => idea);
      found = true;
    }
  }
  if (!found) throw Error("Falta {{prompt}} en CLIPTextEncode.");
  return graph;
}
let controller;
$("stopgen").onclick = () => controller?.abort();
$("generate").onclick = () =>
  job(async () => {
    controller = new AbortController();
    const api = async (path, options = {}) => {
      const r = await fetch("http://127.0.0.1:8188/" + path, {
        ...options,
        redirect: "error",
        credentials: "omit",
        signal: controller.signal,
      });
      if (!r.ok)
        throw Error(
          "ComfyUI " + r.status + " · " + (await r.text()).slice(0, 300),
        );
      return r;
    };
    const state = (t) => ($("job").textContent = t);
    $("stopgen").hidden = false;
    try {
      const idea = $("prompt").value.trim(),
        custom = $("workflow").files[0];
      let image;
      if (!idea) throw Error("Describe el plano primero.");
      if ($("reference").checked) {
        const m = shots[selected]?.m;
        if (!m || m.video || custom)
          throw Error(
            "Selecciona una imagen y desactiva el flujo personalizado.",
          );
        const form = new FormData(),
          c = document.createElement("canvas");
        c.width = m.el.width;
        c.height = m.el.height;
        c.getContext("2d").drawImage(m.el, 0, 0);
        form.append(
          "image",
          await new Promise((ok) => c.toBlob(ok)),
          "VS-" + crypto.randomUUID() + ".png",
        );
        image = (
          await (
            await api("upload/image", { method: "POST", body: form })
          ).json()
        ).name;
        if (!image) throw Error("No se pudo guardar la referencia local.");
      }
      const prompt = prepare(
        custom ? JSON.parse(await custom.text()) : wan(image),
        idea,
      );
      const { prompt_id: id } = await (
        await api("prompt", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ prompt }),
        })
      ).json();
      if (!id) throw Error("ComfyUI no aceptó el plano.");
      state("En cola local · " + id);
      for (let i = 0; i < 3600; i++) {
        await new Promise((ok) => setTimeout(ok, 2000));
        const h = (
          await (await api("history/" + encodeURIComponent(id))).json()
        )[id];
        if (!h) continue;
        if (h.status?.status_str === "error")
          throw Error("Falló el modelo. Consulta el registro de ComfyUI.");
        const file = Object.values(h.outputs || {})
          .flatMap((o) => Object.values(o).flat())
          .find(
            (f) => f?.type === "output" && /\.(mp4|webm)$/i.test(f.filename),
          );
        if (!file) {
          if (h.status?.completed)
            throw Error("El flujo no guardó un MP4 o WebM.");
          continue;
        }
        const { filename, subfolder = "" } = file;
        const b = await (
          await api(
            "view?" +
              new URLSearchParams({ filename, subfolder, type: "output" }),
          )
        ).blob();
        const m = await media(
          await dataURL(
            b.slice(
              0,
              b.size,
              /mp4$/i.test(filename) ? "video/mp4" : "video/webm",
            ),
          ),
        );
        mode = "";
        busy(false);
        edit(() => {
          shots.push({ ...make(m), action: idea.slice(0, 600) });
          refresh(shots.length - 1);
        });
        state("Vídeo añadido al montaje.");
        return;
      }
      throw Error("Tiempo agotado. Revisa la cola local.");
    } catch (e) {
      state(
        controller.signal.aborted
          ? "Espera detenida. La tarea puede continuar en ComfyUI."
          : e instanceof TypeError
            ? "Comprueba ComfyUI local, el origen permitido y los modelos instalados."
            : e.message,
      );
    } finally {
      $("stopgen").hidden = true;
    }
  });

/* ---------- IA: una sola lista de acciones para tu asistente y para los clientes MCP ---------- */
const shotAt = (n) => { const i = Number(n) - 1; if (!Number.isInteger(i) || !shots[i]) throw Error("No existe el plano " + n + "."); return i; };
const summary = () => ({ project: $("projectName").value, duration: +length().toFixed(2), cast: { ...cast },
  shots: shots.map((s, i) => ({ shot: i + 1, ...Object.fromEntries(["scene", "name", "line", "action"].filter((k) => s[k]).map((k) => [k, s[k]])), start: +start(i).toFixed(2), duration: s.duration, transition: s.transition, camera: s.camera, media: s.m.card ? "cartón sin imagen" : s.m.video ? "vídeo" : "imagen", voice: !!s.voice })),
  titles: items.filter((x) => x.track === "title").map((x) => ({ text: x.text, start: x.start, duration: x.duration })) });
/* Cada acción prepara lo asíncrono con el editor bloqueado y devuelve el cambio, que se aplica de una vez y se puede deshacer. */
const ACTIONS = {
  state: () => summary,
  script: async ({ text }) => { const a = await storyboard(parseScript(text)), n = shots.length; return () => { edit(() => { shots.push(...a); $("script").value = ($("script").value.trim() + "\n\n" + text).trim(); refresh(n); }); return { added: a.length, first: n + 1 }; }; },
  add_shot: async (a) => {
    const at = a.after === undefined ? shots.length : a.after; if (!Number.isInteger(at) || at < 0 || at > shots.length) throw Error("Posición inexistente: " + a.after + ".");
    if (!a.action?.trim() && !a.line?.trim()) throw Error("Un plano necesita acción o diálogo.");
    const [s] = await storyboard([{ scene: a.scene || "", name: a.name || "", line: (a.line || "").slice(0, 480), action: (a.action || "").slice(0, 600) }]); if (a.duration !== undefined) s.duration = clamp(a.duration, 0.25, 300);
    return () => { edit(() => { shots.splice(at, 0, s); refresh(at); }); return { shot: at + 1 }; };
  },
  update_shot: async (a) => {
    const i = shotAt(a.shot), s = shots[i], c = {};
    for (const [k, max] of [["line", 480], ["action", 600], ["name", 32]]) if (a[k] !== undefined) c[k] = a[k].slice(0, max);
    for (const k of ["transition", "camera"]) if (a[k] !== undefined) { if (![...$(k).options].some((o) => o.value === a[k])) throw Error(`«${a[k]}» no es un valor de ${k}.`); c[k] = a[k]; }
    if (a.duration !== undefined) c.duration = clamp(a.duration, 0.25, 300);
    if (s.m.card && (c.line !== undefined || c.action !== undefined || c.name !== undefined)) c.m = await card({ ...s, ...c }, i + 1);
    return () => { edit(() => { Object.assign(s, c); s.offset = clamp(s.offset, 0, s.duration - 0.05); refresh(i); }); return { shot: i + 1, ...(c.line !== undefined && s.voice ? { warning: "El diálogo cambió: vuelve a generar la voz." } : {}) }; };
  },
  move_shot: ({ shot, to }) => { const i = shotAt(shot), j = shotAt(to); return () => { edit(() => { shots.splice(j, 0, shots.splice(i, 1)[0]); refresh(j); }); return { shot: j + 1 }; }; },
  remove_shot: ({ shot }) => { const i = shotAt(shot); return () => { edit(() => { shots.splice(i, 1); refresh(clamp(i, 0, Math.max(0, shots.length - 1))); }); return { shots: shots.length }; }; },
  add_title: (a) => { const x = validItem({ track: "title", start: a.start, duration: clamp(a.duration ?? 3, 0.1, 36000), text: a.text.slice(0, 160) }); return () => { edit(() => { items.push(x); refresh(); }); return { ok: true }; }; },
  grade: ({ shot, ...g }) => { const which = shot === undefined ? shots : [shots[shotAt(shot)]]; if (!which.length) throw Error("No hay planos."); return () => { edit(() => { for (const s of which) for (const k in g) s.grade[k] = num(g[k], s.grade[k], GRADES[k][1], GRADES[k][2]); refresh(); }); return { shots: which.length }; }; },
  voice: async (a) => {
    const i = shotAt(a.shot), s = shots[i], v = a.voice || cast[s.name] || $("speaker").value; if (!voices.some((x) => x.id === v && x.available)) throw Error("Voz no disponible: " + v);
    if (a.emotion && ![...$("emotion").options].some((o) => o.value === a.emotion)) throw Error("Emoción desconocida: " + a.emotion);
    const r = await perform(s, v, a.emotion); return async () => { await attachVoice(s, ...r); return { shot: i + 1, voice: v, seconds: +s.voiceDuration.toFixed(2) }; };
  },
  undo: () => { if (!past.length) throw Error("No hay nada que deshacer."); return () => { travel(past, future); return { shots: shots.length }; }; },
};
async function act({ action, args }) {
  if (!Object.hasOwn(ACTIONS, action)) throw Error("Acción desconocida.");
  for (let i = 0; mode; i++) { if (i > 300) throw Error("El editor está ocupado."); await new Promise((r) => setTimeout(r, 200)); }
  let apply; mode = "loading"; busy(true); try { apply = await ACTIONS[action](args); } finally { mode = ""; busy(false); }
  return apply();
}
let listening = "";
async function listen() {
  const me = (listening = Array.from(crypto.getRandomValues(new Uint8Array(12)), (x) => x.toString(16).padStart(2, "0")).join(""));
  while (listening === me) {
    try {
      const c = await (await local("/api/vs/canal/next", { editor: me })).json();
      if (listening !== me) break;
      if (c.replaced) { hush(); note("Otra pestaña del estudio recibe ahora las órdenes de las IA."); break; }
      if (!c.id) continue;
      let r; try { r = { data: await act(c) }; if (c.action !== "state") note("Una IA ha cambiado el montaje. Puedes deshacerlo."); } catch (e) { r = { error: e.message || String(e) }; }
      await local("/api/vs/canal/result", { editor: me, id: c.id, ...r });
    } catch { await new Promise((r) => setTimeout(r, 3000)); }
  }
}
function hush() { const me = listening; listening = ""; $("aiAllow").checked = false; if (me && token) local("/api/vs/canal/close", { editor: me }).catch(() => {}); }
$("aiAllow").onchange = () => ($("aiAllow").checked ? (listen(), note("Las IA conectadas ya pueden editar este montaje.")) : (hush(), note("Permiso retirado.")));

const DESC = { script: (a) => "Crear planos desde un guion:\n" + a.text, add_shot: (a) => "Añadir plano: " + (a.name ? a.name + ": " : "") + (a.line || a.action || ""), update_shot: ({ shot, ...a }) => `Cambiar plano ${shot}: ` + Object.entries(a).map(([k, v]) => (LABEL[k] || k) + " → " + v).join(", "),
  move_shot: (a) => `Mover plano ${a.shot} a la posición ${a.to}`, remove_shot: (a) => "Quitar plano " + a.shot, add_title: (a) => `Título «${a.text}» en ${a.start} s`, grade: ({ shot, ...g }) => (shot ? "Color del plano " + shot : "Color de todos los planos") + ": " + Object.entries(g).map(([k, v]) => GRADES[k][0] + " " + v).join(", "),
  voice: (a) => "Generar la voz del plano " + a.shot, undo: () => "Deshacer el último cambio", state: () => "Leer el montaje" };
const LABEL = { line: "diálogo", action: "acción", name: "personaje", duration: "duración", transition: "transición", camera: "cámara" };
let talk = [];
const say = (who, text, ...more) => { const m = el("div", { className: "msg " + who }, el("b", { textContent: who === "me" ? "Tú" : "IA" }), el("p", { textContent: text }), ...more); if (!talk.length) $("aiLog").replaceChildren(); $("aiLog").append(m); m.scrollIntoView({ block: "nearest" }); };
$("aiAsk").onclick = () => job(async () => {
  const text = $("aiText").value.trim(); if (!text) throw Error("Escribe qué quieres hacer.");
  note("Tu IA está pensando. En un equipo sin GPU puede tardar minutos…");
  const r = await (await local("/api/vs/ai/ask", { text, state: summary(), history: talk })).json(), more = [];
  say("me", text); talk.push({ role: "user", content: text }, { role: "assistant", content: r.reply || "Hecho" }); talk = talk.slice(-4); $("aiText").value = "";
  if (r.actions.length) {
    const yes = el("button", { className: "main", textContent: "Aplicar cambios" }), no = el("button", { textContent: "Descartar" }), box = el("div", { className: "row" }, yes, no);
    no.onclick = () => { box.replaceChildren(el("span", { className: "dim", textContent: "Descartado" })); };
    yes.onclick = async () => {
      if (mode) return; const before = past.slice(), mark = snapshot(); let n = 0, error = ""; yes.disabled = no.disabled = true;
      for (const a of r.actions) try { await act(a); n++; } catch (e) { error = e.message; break; }
      if (n && !r.actions.some((a) => a.action === "undo")) past = [...before.slice(-59), mark]; // un solo paso de deshacer
      box.replaceChildren(el("span", { className: "dim", textContent: error ? `${n} de ${r.actions.length} aplicados. ${error}` : "Aplicado. Se deshace en un paso." })); error ? note(error, true) : note(n + (n === 1 ? " cambio aplicado." : " cambios aplicados."));
    };
    more.push(el("ul", {}, ...r.actions.map((a) => el("li", { textContent: DESC[a.action](a.args) }))), box);
  }
  if (r.notice) more.push(el("p", { className: "dim", textContent: r.notice }));
  if (r.warnings.length) more.push(el("p", { className: "dim", textContent: "Descartado por no ser válido: " + r.warnings.join("; ") }));
  say("ai", r.reply || (r.actions.length ? "Propongo estos cambios:" : "Sin respuesta."), ...more); note(r.actions.length ? "Revisa los cambios propuestos." : "Respuesta recibida.");
});
const HELP = { 8765: "En Anticristo de escritorio: Ajustes → Servidor local (programación). Actívalo y copia el token. La versión web y la de Android no tienen este servidor.", 11434: "No necesita token.", 1234: "Activa el servidor en la pestaña Developer. No suele necesitar token.", 8080: "Arráncalo con llama-server. No suele necesitar token." };
$("aiPreset").onchange = () => { $("aiUrl").value = $("aiPreset").value; $("aiToken").value = ""; $("aiHelp").textContent = HELP[$("aiPreset").value.match(/:(\d+)/)?.[1]] || "Solo se admiten programas de este mismo equipo."; };
$("aiPreset").onchange();
function aiShow(s) {
  $("aiInfo").textContent = s.configured ? `Configurada: ${s.model} en ${s.url}` : "Sin conectar"; $("aiForget").hidden = !s.configured; $("aiModelBox").hidden = s.models.length < 2;
  $("aiModel").replaceChildren(...s.models.map((m) => el("option", { value: m, textContent: m }))); if (s.model) $("aiModel").value = s.model;
}
const aiState = async () => { const s = await (await local("/api/vs/ai")).json(); aiShow(s); if (s.configured && !$("aiToken").value) { $("aiUrl").value = s.url; $("aiPreset").value = [...$("aiPreset").options].some((o) => o.value === s.url) ? s.url : ""; } };
const aiConnect = (model) => job(async () => { note("Conectando con tu IA…"); aiShow(await (await local("/api/vs/ai/connect", { url: $("aiUrl").value, token: $("aiToken").value, model })).json()); note("IA conectada."); });
$("aiConnect").onclick = () => aiConnect(); $("aiModel").onchange = () => aiConnect($("aiModel").value);
$("aiForget").onclick = () => job(async () => { aiShow(await (await local("/api/vs/ai/forget", {})).json()); $("aiToken").value = ""; note("Conexión y token borrados de este equipo."); });
const mcp = () => location.origin + "/mcp/" + token, copy = (t) => job(async () => { await navigator.clipboard.writeText(t); note("Copiado. Contiene tu token: no lo compartas."); });
$("mcpUrl").onclick = () => copy(mcp()); $("mcpClaude").onclick = () => copy("claude mcp add --transport http videoscope " + mcp());
$("mcpJson").onclick = () => copy(JSON.stringify({ mcpServers: { videoscope: { type: "http", url: mcp() } } }, null, 2));

/* ---------- arranque ---------- */
$("localVoice").hidden = $("engineForm").hidden = !isLocal;
preview(); go("edit"); refresh(); exportHint();
{ const m = location.hash.match(/^#token=([\w-]+)$/); if (isLocal && m) { history.replaceState(null, "", location.pathname); $("engineToken").value = m[1]; job(() => connect(m[1])); } }
