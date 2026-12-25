"use strict";
/* VideoScope Studio. Un solo dibujo (`draw`) sirve al visor y a la exportación: lo que se ve es lo que se entrega. */
const $ = (id) => document.getElementById(id),
  screenCanvas = $("screen"),
  ctx = screenCanvas.getContext("2d", { alpha: false });
let W = 1280, H = 720, // píxeles del lienzo
  BW = 1280, BH = 720; // unidades de composición (textos y marcas)
let shots = [], items = [], cast = {}, sceneText = "", selected = 0, picked = null, time = 0, mode = "", downloadURL, abortExport = false,
  past = [], future = [], dirty = false, zoom = 34, pid = crypto.randomUUID(), lastExport = null, snapping = true;
const FONT = "Archivo, system-ui, sans-serif"; // la misma letra en cualquier equipo: el visor y el archivo exportado coinciden
const note = (s, error = false) => { $("status").textContent = s; $("status").classList.toggle("error", error); };
const fail = (e) => note(e.message || String(e), true);
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const num = (v, d, a, b) => (Number.isFinite(v) ? clamp(v, a, b) : d);
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const clock = (t) => Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0") + "." + String(Math.floor((t % 1) * 10));
const fields = ["line", "action", "name", "duration", "trim", "rate", "volume", "transition", "gesture", "camera", "strength", "size", "focus"];
const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));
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
  return { id: crypto.randomUUID(), el: e, video, data, w, h, thumb: c.toDataURL("image/jpeg", 0.65) };
}
const decoded = new Map(); // audio ya descodificado, los últimos 24
const decode = (data) => { if (!decoded.has(data)) { decoded.set(data, new OfflineAudioContext(1, 1, 48000).decodeAudioData(bytes(data))); if (decoded.size > 24) decoded.delete(decoded.keys().next().value); } return decoded.get(data); };
/** Sonido original de un vídeo, o null si no lleva. */
const soundOf = (m) => (m.sound ??= m.video ? new OfflineAudioContext(1, 1, 48000).decodeAudioData(bytes(m.data)).catch(() => null) : Promise.resolve(null));
/** Dibuja recortando para llenar, sin deformar la proporción. */
function cover(c, src, w, h, zoomBy = 1, dx = 0, focus = 0.5) { // focus: qué parte del ancho se conserva al recortar
  const sw = src.videoWidth || src.width, sh = src.videoHeight || src.height, k = Math.max(w / sw, h / sh) * zoomBy;
  const over = Math.max(0, sw * k - w); c.drawImage(src, (w - sw * k) / 2 + dx * w + clamp((0.5 - focus) * sw * k, -over / 2, over / 2), (h - sh * k) / 2, sw * k, sh * k);
}
async function card(s, n) { // cartón de storyboard: identifica un plano aún sin imagen
  const c = el("canvas", { width: 1280, height: 720 }), g = c.getContext("2d");
  g.fillStyle = "#29292b"; g.fillRect(0, 0, 1280, 720);
  g.strokeStyle = "#4a4a4e"; g.lineWidth = 3; g.strokeRect(60, 60, 1160, 600);
  g.fillStyle = "#a9a9ae"; g.font = "600 30px " + FONT; g.fillText("Plano " + n + (s.scene ? "   " + s.scene : ""), 100, 130, 1080);
  g.fillStyle = "#f1f1f2"; g.font = "38px " + FONT;
  wrap(g, s.action || (s.name ? s.name + ": " : "") + s.line, 1060).slice(0, 8).forEach((l, i) => g.fillText(l, 100, 215 + i * 52));
  const m = await media(c.toDataURL("image/jpeg", 0.9)); m.card = true;
  const q = el("canvas", { width: 160, height: 90 }), t = q.getContext("2d"); t.fillStyle = "#3a3a3d"; t.fillRect(0, 0, 160, 90); t.fillStyle = "#f1f1f2"; t.font = "600 15px " + FONT; // miniatura legible: el cartón reducido no se lee
  wrap(t, (s.name ? s.name + ": " : "") + (s.line || s.action), 140).slice(0, 4).forEach((l, i) => t.fillText(l, 10, 22 + i * 18, 140)); m.thumb = q.toDataURL("image/jpeg", 0.8); return m;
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
const make = (m) => ({ m, name: "", line: "", action: "", scene: "", duration: m.video ? clamp(m.el.duration || 4, 0.25, 300) : 4, trim: 0, rate: 1, volume: 0, transition: "cut",
  camera: "fixed", gesture: "still", strength: 0.8, size: 230, mouth: [480, 252], hand: [500, 415], tilt: 0, offset: 0, voice: "", voiceDuration: 0, events: [], visemes: [], words: [], focus: 0.5, grade: neutral() });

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
  ctx.fillStyle = "#000"; ctx.fillRect(0, 0, W, H);
  if (s) {
    const warp = drawGL && !s.m.video && s.gesture !== "still";
    if (warp) drawGL(s, t, amp);
    else {
      const u = t / s.duration, e = u * u * (3 - 2 * u); // aceleración suave en los movimientos de cámara
      const fit = s.m.card ? Math.min(W / s.m.w, H / s.m.h) / Math.max(W / s.m.w, H / s.m.h) : 1; // el cartón se ve entero
      const z = fit !== 1 ? fit : s.camera === "in" ? 1.02 + 0.09 * e : s.camera === "out" ? 1.11 - 0.09 * e : s.camera === "pan" ? 1.12 : 1;
      cover(ctx, s.m.frame || s.m.el, W, H, z, s.camera === "pan" ? 0.05 - 0.1 * e : 0, s.focus);
    }
    if (drawGrade && Object.entries(GRADES).some(([k, v]) => s.grade[k] !== v[3])) drawGrade(s.grade, Math.round(at * 24));
    if (s.transition === "fade") {
      const d = Math.min(0.5, s.duration / 3), a = Math.max(0, 1 - t / d, 1 - (s.duration - t) / d);
      if (a > 0) { ctx.fillStyle = `rgba(0,0,0,${Math.min(1, a)})`; ctx.fillRect(0, 0, W, H); }
    }
  }
  ctx.setTransform(W / BW, 0, 0, H / BH, 0, 0);
  if (!s) {
    ctx.fillStyle = "#a2a2a6"; ctx.font = "26px " + FONT; ctx.textAlign = "center"; ctx.textBaseline = "alphabetic"; ctx.fillText("Arrastra aquí una imagen o un vídeo", BW / 2, BH / 2); return;
  }
  for (const x of items) if (x.track === "overlay" && at >= x.start && at < x.start + x.duration) {
    const w = BW * x.scale, h = (w * x.m.h) / x.m.w; ctx.globalAlpha = x.opacity; ctx.drawImage(x.m.frame || x.m.el, x.x * BW - w / 2, x.y * BH - h / 2, w, h); ctx.globalAlpha = 1;
  }
  if ($("watermark").checked) {
    ctx.save(); ctx.font = "600 25px " + FONT; ctx.textAlign = "right"; ctx.textBaseline = "top"; ctx.fillStyle = "rgba(255,255,255,.76)";
    ctx.shadowColor = "rgba(0,0,0,.65)"; ctx.shadowBlur = 5; ctx.fillText("BySP Studios", BW - 40, 32); ctx.restore();
  }
  for (const x of items) if (x.track === "title" && at >= x.start && at < x.start + x.duration) {
    const k = Math.min(1, (at - x.start) / 0.35, (x.start + x.duration - at) / 0.35);
    ctx.save(); ctx.globalAlpha = Math.max(0, k); ctx.fillStyle = "#fff"; ctx.textAlign = "center"; ctx.shadowColor = "#000b"; ctx.shadowBlur = 12; ctx.font = `600 ${x.size}px ${FONT}`;
    const ls = wrap(ctx, x.text, BW * 0.82), y = BH * { center: 0.5, lower: 0.8, top: x.box ? 0.1 : 0.16 }[x.pos];
    if (x.box) { // cartel de titular: letra negra sobre amarillo, legible en el móvil
      const w = Math.max(...ls.map((l) => ctx.measureText(l).width)) + x.size, h = ls.length * x.size * 1.2 + x.size * 0.7, y0 = Math.max(12, y - h / 2 - x.size * 0.35); ctx.shadowBlur = 0; ctx.fillStyle = "#ffd84a"; ctx.beginPath(); ctx.roundRect((BW - w) / 2, y0, w, h, 10); ctx.fill(); ctx.fillStyle = "#111";
      ls.forEach((l, i) => ctx.fillText(l, BW / 2, y0 + x.size * (1.2 + i * 1.2)));
    } else ls.forEach((l, i) => ctx.fillText(l, BW / 2, y + (i - (ls.length - 1) / 2) * x.size * 1.2)); ctx.restore();
  }
  const karaoke = $("subs").checked && $("caps").value === "word" && s.words.length;
  if (karaoke) spoken(s, t);
  const cue = $("subs").checked && !karaoke && subtitle(s, t);
  if (cue) {
    ctx.textAlign = "center"; ctx.lineJoin = "round"; ctx.lineWidth = 6; ctx.font = "600 34px " + FONT; ctx.strokeStyle = "#0b0d11"; ctx.fillStyle = "#fff";
    const ls = wrap(ctx, cue, BW * 0.84);
    ls.forEach((l, i) => { const y = BH * 0.905 - 43 * (ls.length - 1 - i); ctx.strokeText(l, BW / 2, y); ctx.fillText(l, BW / 2, y); });
  }
}
/** Subtítulo por grupos de hasta cuatro palabras, con la que suena resaltada. Usa los tiempos de la propia voz. */
function spoken(s, t) {
  const at = t - s.offset, groups = [[]]; s.words.forEach((w, i) => { const g = groups.at(-1), before = s.words[i - 1]; if (g.length && (g.length > 3 || /[.?!…,;:]$/.test(before[0]) || w[1] - before[2] > 0.35)) groups.push([w]); else g.push(w); });
  const k = groups.findIndex((g, i) => at >= g[0][1] - 0.04 && at < Math.min(groups[i + 1]?.[0][1] - 0.04 || 1e9, g.at(-1)[2] + 0.45)); if (k < 0) return;
  const size = BW > BH ? 44 : 54, g = groups[k]; ctx.font = `800 ${size}px ${FONT}`; ctx.textAlign = "left"; ctx.lineJoin = "round"; ctx.lineWidth = 9; ctx.strokeStyle = "#0b0d11";
  const rows = [[]]; let w = 0; const gap = size * 0.26; for (const x of g) { const n = ctx.measureText(x[0]).width; if (w && w + n > BW * 0.86) { rows.push([]); w = 0; } rows.at(-1).push([x, n]); w += n + gap; }
  rows.forEach((r, i) => { let x = (BW - r.reduce((a, [, n]) => a + n, 0) - gap * (r.length - 1)) / 2; const y = BH * (BW > BH ? 0.9 : 0.74) - size * 1.15 * (rows.length - 1 - i); for (const [q, n] of r) { ctx.strokeText(q[0], x, y); ctx.fillStyle = at >= q[1] - 0.04 && at < q[2] + 0.04 ? "#ffd84a" : "#fff"; ctx.fillText(q[0], x, y); x += n + gap; } });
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
    action: String(s.action || "").slice(0, 600), scene: String(s.scene || "").slice(0, 120), trim: num(s.trim, 0, 0, 3600), rate: num(s.rate, 1, 0.25, 4), volume: num(s.volume, -60, -60, 12), /* los proyectos antiguos no usaban el sonido del clip */ focus: num(s.focus, 0.5, 0, 1), transition: s.transition === "fade" ? "fade" : "cut",
    voiceDuration: num(s.voiceDuration, 0, 0, 300),
    grade: Object.fromEntries(Object.entries(GRADES).map(([k, v]) => [k, num(g[k], v[3], v[1], v[2])])),
    visemes: Array.isArray(s.visemes) ? s.visemes.filter((x) => x && typeof x.v === "string" && Number.isFinite(x.start) && Number.isFinite(x.end)) : [],
    words: Array.isArray(s.words) ? s.words.filter((x) => Array.isArray(x) && typeof x[0] === "string" && Number.isFinite(x[1]) && Number.isFinite(x[2])).slice(0, 400) : [] };
}
function validItem(x) {
  if (!["title", "fx", "music", "overlay"].includes(x.track) || !Number.isFinite(x.start) || x.start < 0 || !Number.isFinite(x.duration) || x.duration <= 0) throw Error("Clip inválido.");
  if (x.track === "overlay" ? !x.m?.el : x.track !== "title" && !/^data:audio\/[a-z0-9.+-]+;base64,/i.test(x.data || "")) throw Error("Audio de pista inválido.");
  return { id: crypto.randomUUID(), track: x.track, start: x.start, duration: x.duration, gain: num(x.gain, 0, -60, 12), text: String(x.text || "").slice(0, 160), data: x.data || "", name: String(x.name || "").slice(0, 80),
    pos: ["center", "lower", "top"].includes(x.pos) ? x.pos : "center", size: num(x.size, 58, 16, 200), box: Boolean(x.box), x: num(x.x, 0.5, 0, 1), y: num(x.y, 0.5, 0, 1), scale: num(x.scale, 0.35, 0.05, 1.5), opacity: num(x.opacity, 1, 0, 1), ...(x.m ? { m: x.m } : {}) };
}
async function restore(file) {
  if (file.size > 450 * 1024 * 1024) throw Error("El proyecto excede 450 MB.");
  let obj; try { obj = JSON.parse(await file.text()); } catch { throw Error("El archivo no es un proyecto JSON."); }
  return unpack(obj, file.name.replace(/\.json$/i, ""));
}
async function unpack(obj, name) {
  if (![1, 2].includes(obj.version) || !Array.isArray(obj.media) || !Array.isArray(obj.shots) || obj.shots.length > 1000) throw Error("Proyecto VideoScope inválido.");
  const images = [];
  for (const item of obj.media) images.push(await media(typeof item === "string" ? item : item.data));
  return { order: images, shots: obj.shots.map((s) => validate({ ...s, m: images[s.m] })), items: await Promise.all((obj.items || []).map(async (x) => validItem(x.track === "overlay" ? { ...x, m: await media(images[x.m]?.data || "") } : x))), name: String(obj.name || name).slice(0, 120),
    cast: obj.cast && typeof obj.cast === "object" ? obj.cast : {}, script: String(obj.script || ""), settings: obj.settings || {} };
}
function link(blob, name) {
  if (downloadURL) URL.revokeObjectURL(downloadURL);
  const a = $("download"); a.hidden = false; a.download = name; a.href = downloadURL = URL.createObjectURL(blob); a.textContent = "Descargar " + name; a.click();
}
const slug = () => $("projectName").value.normalize("NFD").replace(/[^\w ]/g, "").trim().replace(/\s+/g, "-") || "VideoScope";
const assets = () => [...new Set([...shots.map((s) => s.m), ...items.filter((x) => x.m).map((x) => x.m)])];
const pack = (list = assets()) => ({ version: 2, name: $("projectName").value, script: $("script").value, cast: { ...cast }, items: items.map((x) => (x.m ? { ...x, m: list.indexOf(x.m) } : x)),
  settings: { aspect: $("aspect").value, res: $("res").value, fps: $("fps").value, format: $("format").value, caps: $("caps").value, subs: $("subs").checked, loud: $("loud").checked }, shots: shots.map((s) => ({ ...s, m: list.indexOf(s.m) })) });
function save() {
  const list = assets(); link(new Blob([JSON.stringify({ ...pack(list), media: list.map((m) => m.data) })], { type: "application/json" }), slug() + ".videoscope.json"); note("Proyecto guardado en tu carpeta de descargas.");
}
/* Autoguardado en este navegador (IndexedDB). Cada medio se escribe una sola vez; nada sale del equipo. */
const tx = async (how, fn) => { const db = await (tx.db ??= new Promise((ok, no) => { const q = indexedDB.open("videoscope", 1); q.onupgradeneeded = () => { q.result.createObjectStore("media"); q.result.createObjectStore("project"); }; q.onsuccess = () => ok(q.result); q.onerror = () => no(q.error); }));
  return new Promise((ok, no) => { const t = db.transaction(["media", "project"], how); let v; const q = fn(t.objectStore("media"), t.objectStore("project")); if (q) q.onsuccess = () => (v = q.result); t.oncomplete = () => ok(v); t.onerror = t.onabort = () => no(t.error); }); };
const stored = new Set(); let saving = 0;
function touch() { dirty = true; $("saved").textContent = "Guardando…"; clearTimeout(saving); saving = setTimeout(autosave, 1200); }
async function autosave() {
  if (mode) { saving = setTimeout(autosave, 1200); return; }
  if (!shots.length && !items.length && !$("script").value.trim()) { dirty = false; $("saved").textContent = ""; return; }
  const list = assets(), me = pid, fresh = list.filter((m) => !stored.has(me + "/" + m.id)); dirty = false;
  try {
    await tx("readwrite", (m, p) => { for (const x of fresh) m.put(x.data, me + "/" + x.id); p.put({ ...pack(list), media: list.map((x) => x.id), date: Date.now(), poster: shots[0]?.m.thumb || "" }, me); });
    for (const x of fresh) stored.add(me + "/" + x.id); if (!dirty) $("saved").textContent = "Guardado en este navegador";
  } catch { dirty = true; $("saved").textContent = "Sin espacio para guardar. Descarga el proyecto."; }
}
function load(p) {
  ({ shots, items, cast } = p); picked = null; $("projectName").value = p.name; $("script").value = p.script; $("watermark").checked = false;
  for (const k of ["aspect", "res", "fps", "format", "caps"]) if ([...$(k).options].some((o) => o.value === String(p.settings[k]))) $(k).value = p.settings[k];
  for (const k of ["subs", "loud"]) if (typeof p.settings[k] === "boolean") $(k).checked = p.settings[k];
  preview(); time = 0; refresh(0);
}
async function openStored(id) {
  const o = await tx("readonly", (_, p) => p.get(id)); if (!o) return; const list = o.media, data = [];
  for (const k of list) data.push(await tx("readonly", (m) => m.get(id + "/" + k)));
  const p = await unpack({ ...o, media: data }, o.name); [pid, past, future] = [id, [], []]; assetIds(p, list); mode = ""; busy(false); load(p); dirty = false; $("saved").textContent = "Guardado en este navegador"; recents().catch(() => {});
}
/** Conserva el identificador de cada medio para no volver a escribirlo. */
function assetIds(p, list) { const seen = [...new Set(p.shots.map((s) => s.m))]; for (const m of seen) { const k = p.order?.indexOf(m) ?? -1; if (list[k]) { m.id = list[k]; stored.add(pid + "/" + m.id); } } }
async function recents() {
  const [keys, all] = [await tx("readonly", (_, p) => p.getAllKeys()), await tx("readonly", (_, p) => p.getAll())], list = keys.map((id, i) => ({ id, ...all[i] })).filter((x) => x.id !== pid).sort((a, b) => b.date - a.date);
  $("recentBox").hidden = !list.length;
  $("recent").replaceChildren(...list.map((x) => el("div", { className: "recent" }, el("button", { onclick: () => job(async () => { await openStored(x.id); note("Proyecto abierto: " + shots.length + " planos."); }) }, el("img", { src: x.poster || "studio.png", alt: "" }), el("span", {}, el("b", { textContent: x.name }), el("small", { textContent: new Date(x.date).toLocaleString("es", { dateStyle: "medium", timeStyle: "short" }) }))),
    el("button", { className: "icon", textContent: "×", title: "Borrar de este navegador", onclick: () => confirm("¿Borrar «" + x.name + "» de este navegador? No se puede deshacer.") && job(async () => { await tx("readwrite", (m, p) => { p.delete(x.id); m.delete(IDBKeyRange.bound(x.id + "/", x.id + "/\uffff")); }); await recents(); }) }))));
  return list;
}
const snapshot = () => ({ shots: shots.map((s) => ({ ...s, grade: { ...s.grade } })), items: items.map((x) => ({ ...x })), cast: { ...cast }, selected });
function edit(fn) { past.push(snapshot()); if (past.length > 60) past.shift(); future = []; touch(); return fn(); }
function travel(from, to) { if (mode || !from.length) return; to.push(snapshot()); ({ shots, items, cast, selected } = from.pop()); picked = null; touch(); refresh(); }

/* ---------- línea de tiempo ---------- */
function updateClock() {
  $("clock").textContent = clock(time) + " / " + clock(length()); $("scrub").max = length() || 1; $("scrub").value = time; $("head").style.left = time * zoom + "px";
}
function select(i, position) {
  selected = clamp(i, 0, Math.max(0, shots.length - 1));
  const s = shots[selected];
  time = clamp(position ?? start(selected), 0, length());
  for (const key of fields) { $(key).disabled = !s; if (s) $(key).value = key === "duration" ? +s[key].toFixed(3) : s[key]; }
  $("clipBox").hidden = !s?.m.video; if (s?.m.video) { $("volumeBox").hidden = true; $("clipSound").textContent = ""; soundOf(s.m).then((a) => { if (shots[selected] === s) { $("volumeBox").hidden = !a; $("clipSound").textContent = a ? "" : "Este clip no tiene sonido."; } }); }
  $("title").textContent = s ? "Plano " + (selected + 1) + (s.scene ? ", " + s.scene : "") : "Plano";
  $("voiceInfo").textContent = !s?.voice ? "Sin voz" : s.visemes.length ? "Voz con tiempos de fonema del modelo" : s.events.length ? "Voz con tiempos de fonemas importados" : "Voz sincronizada por volumen";
  [...$("strip").children].forEach((c, j) => c.classList.toggle("on", j === selected && !picked));
  for (const c of document.querySelectorAll(".clip[data-item]")) c.classList.toggle("on", c.dataset.item === picked);
  const x = items.find((k) => k.id === picked);
  $("itemPanel").hidden = !x || tab !== "edit"; document.querySelector("[data-tab=deliver]").hidden = tab !== "deliver";
  for (const e of document.querySelectorAll(".needs-shot")) e.hidden = !s || (e.dataset.tab === "edit" && !!x) || e.dataset.tab !== tab;
  $("noShot").hidden = tab === "deliver" || !!s || (!!x && tab === "edit");
  [...$("bin").children].forEach((c, j) => c.classList.toggle("on", j === selected));
  if (x) { $("itemTitle").textContent = { title: "Título", fx: "Efecto", music: "Música", overlay: "Superpuesto" }[x.track]; $("itemText").value = x.text; $("itemBox").checked = x.box; $("itemStart").value = +x.start.toFixed(3); $("itemDuration").value = +x.duration.toFixed(3); $("itemGain").value = x.gain; $("itemTextBox").hidden = x.track !== "title"; $("itemGainBox").hidden = !x.data; $("itemOverBox").hidden = x.track !== "overlay"; $("itemPos").value = x.pos; $("itemSize").value = x.size; $("itemScale").value = x.scale; $("itemOpacity").value = x.opacity; }
  if (s) for (const k in GRADES) { $("g-" + k).value = s.grade[k]; $("g-" + k).title = s.grade[k]; }
  updateClock();
  if (!mode) for (const [v, t] of videosAt(s, time - start(selected), time)) { v.onseeked = () => { if (!mode && shots[selected] === s) draw(s, time - start(selected)); }; v.currentTime = t; }
  draw(s, time - start(selected));
}
const clipTime = (s, t) => clamp(s.trim + t * s.rate, 0, Math.max(0, s.m.el.duration - 0.001));
/** Vídeos visibles en un instante del montaje: [elemento, tiempo de su archivo, velocidad, medio]. */
const videosAt = (s, t, at) => [...(s?.m.video ? [[s.m.el, clipTime(s, t), s.rate, s.m]] : []), ...items.filter((x) => x.m?.video && at >= x.start && at < x.start + x.duration).map((x) => [x.m.el, clamp(at - x.start, 0, Math.max(0, x.m.el.duration - 0.001)), 1, x.m])];
/** Imán: acerca un instante al corte, borde de clip o cabezal más próximo (8 píxeles). */
function stick(t, not) {
  if (!snapping) return t; const pts = [0, time]; let a = 0; for (const s of shots) pts.push((a += s.duration)); for (const x of items) if (x.id !== not) pts.push(x.start, x.start + x.duration);
  const b = pts.reduce((p, q) => (Math.abs(q - t) < Math.abs(p - t) ? q : p)); return Math.abs(b - t) * zoom <= 8 ? b : t;
}
const HUES = ["#0f7f8c", "#8a4bb0", "#a8551c", "#3d7a3a", "#b03a63", "#3b62b5", "#7d6a14", "#5a5f6b"]; // un color por personaje, en el orden en que aparecen
const hue = (n) => { const i = [...new Set(shots.map((s) => s.name).filter(Boolean))].indexOf(n); return HUES[i < 0 ? 7 : i % 7]; };
const waves = new Map();
async function wave(b, data, skip, dur) { // forma de onda dibujada sobre el clip
  try {
    if (!waves.has(data)) waves.set(data, decode(data).then((a) => { const c = a.getChannelData(0), k = a.sampleRate / 50, out = new Float32Array(Math.ceil(c.length / k)); for (let i = 0; i < c.length; i++) { const j = (i / k) | 0, v = Math.abs(c[i]); if (v > out[j]) out[j] = v; } return out; }));
    const p = await waves.get(data); if (!b.isConnected) return; const w = Math.round(clamp(dur * zoom, 8, 3000)), c = el("canvas", { width: w, height: 28 }), g = c.getContext("2d"); g.fillStyle = "#ffffff70";
    for (let x = 0; x < w; x += 2) { const v = p[Math.round((skip + (x / w) * dur) * 50)] || 0, h = Math.max(1, v * 26); g.fillRect(x, 14 - h / 2, 1.2, h); } b.prepend(c);
  } catch { /* sin onda: el clip sigue siendo utilizable */ }
}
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
    const x0 = e.clientX, edge = e.target.tagName === "U" ? (e.target.className === "l" ? "l" : "r") : ""; let moved = false;
    const move = (m) => { if (Math.abs(m.clientX - x0) > 4) moved = true; if (moved) handler((m.clientX - x0) / zoom, edge, false); };
    const up = (m) => { removeEventListener("pointermove", move); removeEventListener("pointerup", up); removeEventListener("pointercancel", up); if (moved) { b.dataset.moved = 1; handler((m.clientX - x0) / zoom, edge, true); } };
    addEventListener("pointermove", move); addEventListener("pointerup", up); addEventListener("pointercancel", up);
  });
}
function refresh(i = selected) {
  const lanes = ["strip", "lane-title", "lane-overlay", "lane-voice", "lane-fx", "lane-music"]; for (const k of lanes) $(k).replaceChildren();
  $("total").textContent = shots.length + (shots.length === 1 ? " plano, " : " planos, ") + clock(length());
  const end = Math.max(length(), ...items.map((x) => x.start + x.duration), 20) + 5, width = Math.min(32000, Math.max($("lanes").clientWidth, Math.ceil(end * zoom)));
  for (const k of lanes) $(k).style.width = width + "px";
  const r = $("ruler"); r.width = width; const g = r.getContext("2d"), step = [0.5, 1, 2, 5, 10, 30, 60].find((x) => x * zoom > 55) || 60;
  g.fillStyle = getComputedStyle(document.body).getPropertyValue("--mut"); g.font = "11px " + FONT; for (let t = 0; t * zoom < width; t += step) { g.fillRect(t * zoom, 15, 1, 7); g.fillText(clock(t), t * zoom + 3, 12); }
  let t = 0;
  shots.forEach((s, j) => {
    const at = t; t += s.duration;
    const b = clip("strip", j + 1 + (s.name ? " " + s.name : ""), at, s.duration); b.style.backgroundImage = `url(${s.m.thumb})`; b.append(el("u", { className: "l" }), el("u"));
    b.onclick = () => { if (b.dataset.moved) return delete b.dataset.moved; if (!mode) { picked = null; if (tab === "deliver") tab = "edit"; go(page); select(j); } };
    drag(b, (d, edge, done) => {
      if (edge === "l") { // recorta el principio: el vídeo entra más tarde y el plano se acorta
        const k = clamp(d, s.m.video ? -s.trim / s.rate : s.duration - 300, s.duration - 0.25); if (done) edit(() => { const x = shots[j]; x.duration = Math.round((x.duration - k) * 1000) / 1000; if (x.m.video) x.trim = Math.max(0, x.trim + k * x.rate); if (x.voice) x.offset = Math.max(0, x.offset - k); refresh(j); }); else { b.style.left = (at + k) * zoom + "px"; b.style.width = (s.duration - k) * zoom + "px"; } return;
      }
      if (edge) { const v = clamp(Math.round((stick(at + s.duration + d) - at) * 100) / 100, 0.25, 300); if (done) edit(() => { shots[j].duration = v; refresh(j); }); else b.style.width = v * zoom + "px"; return; }
      b.style.transform = `translateX(${d * zoom}px)`; b.style.zIndex = 5;
      if (done) { const to = at + d + s.duration / 2; let k = locate(clamp(to, 0, length() - 0.001)); edit(() => { shots.splice(k, 0, shots.splice(j, 1)[0]); refresh(k); }); }
    });
    if (s.voice) { const v = clip("lane-voice", s.line || "Voz", at + s.offset, Math.min(s.duration - s.offset, s.voiceDuration || s.duration)); v.style.background = hue(s.name); wave(v, s.voice, 0, Math.min(s.duration - s.offset, s.voiceDuration || s.duration)); v.onclick = () => { if (!mode) { picked = null; select(j); } }; }
  });
  for (const x of items) {
    const b = clip("lane-" + x.track, x.track === "title" ? x.text : x.name, x.start, x.duration); b.dataset.item = x.id; if (x.data) wave(b, x.data, 0, x.duration); b.append(el("u"));
    b.onclick = () => { if (b.dataset.moved) return delete b.dataset.moved; if (!mode) { picked = x.id; go("edit"); select(selected, time); } };
    drag(b, (d, edge, done) => {
      let a = x.start, w = x.duration; if (edge) w = Math.max(0.1, stick(x.start + x.duration + d, x.id) - x.start); else { a = Math.max(0, x.start + d); const l = stick(a, x.id), e = stick(a + w, x.id); a = Math.max(0, l !== a ? l : e !== a + w ? e - w : a); }
      if (done) edit(() => { const y = items.find((k) => k.id === x.id); y.start = +a.toFixed(3); y.duration = +w.toFixed(3); picked = y.id; refresh(); }); else { b.style.left = a * zoom + "px"; b.style.width = w * zoom + "px"; }
    });
  }
  $("undo").disabled = !past.length; $("redo").disabled = !future.length; $("play").disabled = !shots.length; castPanel(); bin(); select(i, Math.min(time, length()) >= start(i) && locate(time) === i ? time : undefined);
}
function bin() {
  $("bin").replaceChildren(...(shots.length ? shots.map((s, i) => el("button", { className: "shot", onclick: () => { if (!mode) { picked = null; select(i); } } }, el("img", { src: s.m.thumb, alt: "", loading: "lazy" }), el("span", {}, el("b", { textContent: i + 1 + (s.name ? " " + s.name : "") }), el("small", { textContent: s.line || s.action || (s.m.video ? "Vídeo" : "Imagen") })), el("i", { textContent: s.duration.toFixed(1) + " s" }))) : [el("p", { className: "dim", textContent: "Arrastra archivos a cualquier parte de la ventana, o escribe un guion y conviértelo en planos." })]));
}
function locate(at) { let t = 0; for (let i = 0; i < shots.length; i++) { t += shots[i].duration; if (t > at + 1e-6) return i; } return Math.max(0, shots.length - 1); }
function busy(on) {
  if (on) document.body.dataset.mode = mode; else delete document.body.dataset.mode;
  for (const e of document.querySelectorAll("button,input,select,textarea")) if (!["cancel", "stopgen", "aiPause", "theme"].includes(e.id) && !(e.id === "play" && mode === "play") && !e.closest(".live")) { if (on) { e.dataset.was = e.disabled ? 1 : ""; e.disabled = true; } else if ("was" in e.dataset) { e.disabled = e.dataset.was === "1"; delete e.dataset.was; } }
  $("cancel").hidden = !on || !["play", "record", "export"].includes(mode); $("progress").hidden = !on;
  if (on) $("progress").removeAttribute("value"); else $("progress").value = 0;
}
async function job(fn) { if (mode) return; mode = "loading"; busy(true); try { await fn(); } catch (e) { fail(e); } finally { mode = ""; busy(false); if (shots.length) select(selected, time); } }

/* ---------- edición ---------- */
const addMedia = (files) => job(async () => {
  const a = []; for (const file of files) a.push(make(await media(await dataURL(file))));
  mode = ""; busy(false);
  const s = shots[selected], i = shots.length, one = a.length === 1 && s?.m.card;
  if (one) edit(() => { s.m = a[0].m; if (s.m.video) s.duration = Math.min(300, Math.max(0.25, Math.min(s.duration, s.m.el.duration))); refresh(); });
  else edit(() => { shots.push(...a); refresh(i); });
  note(one ? "Imagen asignada al plano del storyboard." : a.length + (a.length === 1 ? " plano añadido." : " planos añadidos."));
});
$("media").onchange = () => { const f = [...$("media").files]; $("media").value = ""; if (f.length) addMedia(f); };
$("overlay").onchange = () => job(async () => {
  const f = $("overlay").files[0]; $("overlay").value = ""; if (!f) return; if (!shots.length) throw Error("Añade antes un plano de fondo.");
  const m = await media(await dataURL(f)), x = validItem({ track: "overlay", m, name: f.name, start: time, duration: m.video ? Math.min(300, m.el.duration) : 4 });
  mode = ""; busy(false); edit(() => { items.push(x); picked = x.id; go("edit"); refresh(); }); note("Superpuesto añadido. Arrástralo en el visor para colocarlo.");
});
const audioLength = async (blob) => { const ac = new OfflineAudioContext(1, 1, 48000); return (await ac.decodeAudioData(await blob.arrayBuffer())).duration; };
const addSound = (id, f) => job(async () => {
  const d = await audioLength(f), data = await dataURL(f), x = validItem({ track: id, start: time, duration: id === "music" ? Math.min(d, Math.max(1, length() - time) || d) : d, gain: id === "music" ? -14 : -4, data: data.replace(/^data:[^;,]*/, "data:" + (/^audio\//.test(f.type) ? f.type.split(";")[0] : "audio/mpeg")), name: f.name });
  mode = ""; busy(false); edit(() => { items.push(x); picked = x.id; refresh(); }); note("Pista añadida. La música baja sola bajo los diálogos.");
});
for (const id of ["music", "fx"]) $(id).onchange = () => { const f = $(id).files[0]; $(id).value = ""; if (f) addSound(id, f); };
$("addTitle").onclick = () => { const x = validItem({ track: "title", start: time, duration: 3, text: "Título" }); edit(() => { items.push(x); picked = x.id; go("edit"); refresh(); }); $("itemText").select(); };
$("itemBox").onchange = () => { const x = items.find((i) => i.id === picked); if (x) edit(() => { x.box = $("itemBox").checked; refresh(); }); };
for (const [id, k] of [["itemText", "text"], ["itemStart", "start"], ["itemDuration", "duration"], ["itemGain", "gain"], ["itemPos", "pos"], ["itemSize", "size"], ["itemScale", "scale"], ["itemOpacity", "opacity"]]) $(id).onchange = () => {
  const x = items.find((y) => y.id === picked); if (!x) return;
  edit(() => { x[k] = k === "text" ? $(id).value.slice(0, 160) : k === "pos" ? $(id).value : num(parseFloat($(id).value), x[k], ...{ start: [0, 36000], duration: [0.1, 36000], gain: [-60, 12], size: [16, 200], scale: [0.05, 1.5], opacity: [0, 1] }[k]); refresh(); });
};
$("itemRemove").onclick = () => edit(() => { items = items.filter((x) => x.id !== picked); picked = null; refresh(); });
const openFile = (f) => job(async () => {
  const p = f.name.toLowerCase().endsWith(".zip") ? { shots: (await v8(f)).map((s) => validate(s)), items: [], cast: {}, script: "", name: f.name.replace(/\.zip$/i, ""), settings: {} } : await restore(f);
  if (!p.shots.length && !p.script) throw Error("El proyecto está vacío.");
  mode = ""; busy(false); if (dirty) await autosave(); pid = crypto.randomUUID(); edit(() => load(p)); recents().catch(() => {}); note("Proyecto abierto: " + shots.length + " planos.");
});
$("project").onchange = () => { const f = $("project").files[0]; $("project").value = ""; if (f) openFile(f); };
addEventListener("dragover", (e) => { if (e.dataTransfer.types.includes("Files")) { e.preventDefault(); document.body.classList.add("dropping"); } });
addEventListener("dragleave", (e) => { if (!e.relatedTarget) document.body.classList.remove("dropping"); });
addEventListener("drop", (e) => {
  if (!e.dataTransfer.types.includes("Files")) return; e.preventDefault(); document.body.classList.remove("dropping"); if (mode) return;
  const f = [...e.dataTransfer.files], v = f.filter((x) => /^(image|video)\//.test(x.type)), a = f.find((x) => /^audio\//.test(x.type)), p = f.find((x) => /\.(json|zip)$/i.test(x.name));
  if (p) openFile(p); else if (v.length) addMedia(v); else if (a) addSound("music", a); else note("Arrastra imágenes, vídeos, audio o un proyecto.", true);
});
$("voice").onchange = () => job(async () => { const s = shots[selected], f = $("voice").files[0]; $("voice").value = ""; if (s && f) { await attachVoice(s, f); note("Voz añadida al plano."); } });
async function attachVoice(s, blob, visemes = [], words = []) {
  const d = await audioLength(blob), data = await dataURL(blob);
  if (d > 299) throw Error("Divide la voz en fragmentos de menos de 299 s.");
  edit(() => Object.assign(s, { voice: data.replace(/^data:[^;,]*/, "data:" + (/^audio\//.test(blob.type) ? blob.type.split(";")[0] : "audio/mpeg")), voiceDuration: d, offset: 0, events: [], visemes, words, duration: Math.max(s.duration, Math.ceil((d + 0.15) * 100) / 100) }));
  refresh();
}
$("mute").onclick = () => { const s = shots[selected]; if (s) edit(() => { Object.assign(s, { voice: "", voiceDuration: 0, events: [], visemes: [], words: [], offset: 0 }); refresh(); }); };
$("save").onclick = () => (shots.length || $("script").value ? save() : note("Añade un plano o un guion antes de guardar."));
$("copy").onclick = () => shots.length && edit(() => { shots.splice(selected + 1, 0, { ...shots[selected], grade: { ...shots[selected].grade } }); refresh(selected + 1); });
$("remove").onclick = () => shots.length && edit(() => { shots.splice(selected, 1); refresh(clamp(selected, 0, Math.max(0, shots.length - 1))); });
for (const [id, dir] of [["back", -1], ["next", 1]]) $(id).onclick = () => { const j = selected + dir; if (shots[j]) edit(() => { [shots[j], shots[selected]] = [shots[selected], shots[j]]; refresh(j); }); };
$("split").onclick = () => {
  const s = shots[selected], t = time - start(selected); if (!s) return;
  if (t < 0.25 || s.duration - t < 0.25) return note("Coloca el cabezal dentro del plano, a más de 0,25 s de sus bordes.");
  if (s.voice && s.offset + s.voiceDuration > t) return note("La voz cruza el corte. Divide después del diálogo o quita la voz.", true);
  edit(() => { const b = { ...s, grade: { ...s.grade }, duration: s.duration - t, trim: s.trim + (s.m.video ? t * s.rate : 0), voice: "", voiceDuration: 0, visemes: [], events: [], line: "", offset: 0 }; s.duration = t; shots.splice(selected + 1, 0, b); refresh(selected + 1); });
};
for (const k of fields) $(k).onchange = () => {
  const s = shots[selected]; if (!s) return;
  edit(() => {
    s[k] = ["size", "strength", "duration", "trim", "rate", "volume", "focus"].includes(k) ? num(parseFloat($(k).value), s[k], Number($(k).min), Number($(k).max)) : $(k).value;
    s.offset = clamp(s.offset, 0, s.duration - 0.05); refresh();
  });
  if (k === "line" && s.voice) note("El diálogo cambió: vuelve a generar la voz para que coincida.");
};
$("undo").onclick = () => travel(past, future); $("redo").onclick = () => travel(future, past);
$("watermark").onchange = $("subs").onchange = () => draw(shots[selected], time - start(selected));
$("aspect").onchange = () => { preview(); select(selected, time); };
$("zoom").oninput = () => { zoom = Number($("zoom").value); refresh(); };
$("scrub").oninput = () => { const t = Number($("scrub").value); picked = null; select(locate(t), t); };
$("ruler").onpointerdown = (e) => {
  if (mode) return; const to = (m) => { const t = clamp((m.clientX - $("ruler").getBoundingClientRect().left) / zoom, 0, length()); select(locate(t), t); }; to(e);
  const up = () => { removeEventListener("pointermove", to); removeEventListener("pointerup", up); }; addEventListener("pointermove", to); addEventListener("pointerup", up);
};
screenCanvas.onpointerdown = (e) => { // colocar un superpuesto arrastrándolo
  const x = items.find((k) => k.id === picked && k.track === "overlay"); if (mode || !x) return;
  const r = screenCanvas.getBoundingClientRect(), [x0, y0, a, b] = [e.clientX, e.clientY, x.x, x.y]; let on = false;
  const move = (m) => { if (!on) { if (Math.hypot(m.clientX - x0, m.clientY - y0) < 4) return; on = true; edit(() => {}); } x.x = clamp(a + (m.clientX - x0) / r.width, 0, 1); x.y = clamp(b + (m.clientY - y0) / r.height, 0, 1); draw(shots[selected], time - start(selected)); };
  const up = () => { removeEventListener("pointermove", move); removeEventListener("pointerup", up); if (on) refresh(); }; addEventListener("pointermove", move); addEventListener("pointerup", up);
};
screenCanvas.onclick = (e) => {
  const k = $("anchor").value, s = shots[selected]; if (mode || !s || !k) return;
  const r = screenCanvas.getBoundingClientRect(), sw = Math.max(W, (H * 16) / 9), x0 = clamp((s.mouth[0] / 960) * sw - W / 2, 0, sw - W);
  edit(() => { s[k] = [((x0 + ((e.clientX - r.left) / r.width) * W) / sw) * 960, ((e.clientY - r.top) / r.height) * 540]; if (k === "mouth") s.tilt = 0; else s.gesture = "reach"; refresh(); });
  note("Punto marcado.");
};
$("new").onclick = async () => { if (mode) return; if (dirty) await autosave(); if (dirty && !confirm("El proyecto actual no se ha podido guardar. ¿Empezar otro?")) return; pid = crypto.randomUUID(); edit(() => { shots = []; items = []; cast = {}; picked = null; $("script").value = ""; $("projectName").value = "Proyecto sin título"; $("watermark").checked = false; refresh(0); }); recents().catch(() => {}); note("Proyecto nuevo. El anterior sigue en «Proyectos en este navegador»."); };
$("projectName").oninput = $("script").oninput = touch;
addEventListener("beforeunload", (e) => { if (dirty || mode === "export") e.preventDefault(); });
addEventListener("keydown", (e) => {
  const k = e.key.toLowerCase();
  if ((e.ctrlKey || e.metaKey) && k === "z" && !e.target.matches("input,textarea")) { e.preventDefault(); return e.shiftKey ? travel(future, past) : travel(past, future); }
  if (e.ctrlKey || e.metaKey) { if (k === "s") { e.preventDefault(); if (!mode) $("save").click(); } if (k === "k") { e.preventDefault(); if (!mode) palette(); } return; }
  if (e.target.matches("input:not([type=range]):not([type=checkbox]),textarea,select") || $("palette").open) return;
  if (k === " ") { e.preventDefault(); mode === "play" ? (abortExport = true) : run(false); }
  if (mode) return;
  if (k === "home" || k === "end") { e.preventDefault(); $(k === "home" ? "toStart" : "toEnd").click(); }
  if (k === "f") $("full").click(); if (k === "d") $("copy").click(); if (k === "n") $("snap").click(); if (k === "z" && e.shiftKey) $("fit").click();
  if (k === "arrowright" || k === "arrowleft") { const f = Number($("fps").value), t = clamp((Math.round(time * f) + (k === "arrowright" ? 1 : -1)) / f, 0, length()); e.preventDefault(); select(locate(t), t); }
  if (k === "s") $("split").click();
  if (k === "delete" || k === "backspace") picked ? $("itemRemove").click() : $("remove").click();
});

/* ---------- módulos ---------- */
let page = "edit", tab = "edit", side = "edit";
const narrow = () => matchMedia("(max-width:900px)").matches;
function go(p) { // a la izquierda, el módulo; a la derecha, los ajustes. En el móvil se ve uno cada vez.
  if (p === "color" || p === "deliver") { tab = p; page = narrow() ? p : side; } else { page = side = p; if (p === "edit") tab = "edit"; }
  document.body.dataset.page = page;
  for (const b of $("pages").children) { b.classList.toggle("on", b.dataset.go === page); b.setAttribute("aria-current", b.dataset.go === page ? "page" : "false"); }
  for (const b of $("tabs").children) { b.classList.toggle("on", b.dataset.tabgo === tab); b.setAttribute("aria-selected", b.dataset.tabgo === tab); }
  for (const e of document.querySelectorAll("[data-side]")) e.hidden = e.dataset.side !== side;
  select(selected, time);
  if (p === "cast" && token) actors().catch(fail); if (p === "generate" && token) hardware().catch(fail); if (p === "science" && token) scenes().catch(fail); if (p === "novel" && token) novels().catch(fail); if (p === "ai" && token) { aiState().catch(fail); jobs(); }
}
for (const b of $("pages").children) b.onclick = () => go(b.dataset.go);
for (const b of $("tabs").children) b.onclick = () => { if (b.dataset.tabgo !== "edit") return go(b.dataset.tabgo); tab = "edit"; if (narrow()) page = "edit"; go(page); };
$("toExport").onclick = () => go("deliver");
$("toStart").onclick = () => shots.length && !mode && select(0, 0); $("toEnd").onclick = () => shots.length && !mode && select(shots.length - 1, length());
$("snap").onclick = () => { snapping = !snapping; $("snap").setAttribute("aria-pressed", snapping); note(snapping ? "Imán activado." : "Imán desactivado."); };
$("fit").onclick = () => { zoom = clamp(($("lanes").clientWidth - 20) / Math.max(1, length(), ...items.map((x) => x.start + x.duration)), 4, 160); $("zoom").value = zoom; refresh(); $("lanes").scrollLeft = 0; };
$("lanes").addEventListener("wheel", (e) => { if (!e.ctrlKey || mode) return; e.preventDefault(); const x = e.clientX - $("lanes").getBoundingClientRect().left, t = ($("lanes").scrollLeft + x) / zoom; zoom = clamp(zoom * (e.deltaY < 0 ? 1.15 : 0.87), 4, 160); $("zoom").value = zoom; refresh(); $("lanes").scrollLeft = t * zoom - x; }, { passive: false });
$("guides").onclick = () => { $("safe").hidden = !$("safe").hidden; $("guides").setAttribute("aria-pressed", !$("safe").hidden); };
new ResizeObserver(() => { const c = screenCanvas, f = $("safe").style; f.inset = "auto"; f.left = c.offsetLeft + c.offsetWidth * 0.05 + "px"; f.top = c.offsetTop + c.offsetHeight * 0.05 + "px"; f.width = c.offsetWidth * 0.9 + "px"; f.height = c.offsetHeight * 0.9 + "px"; }).observe(screenCanvas);
$("full").onclick = () => (document.fullscreenElement ? document.exitFullscreen() : $("stage").requestFullscreen?.().catch(() => {}));
const setTheme = (t) => { document.documentElement.dataset.theme = t; try { localStorage.setItem("vs-tema", t); } catch {} };
$("theme").onclick = () => { setTheme(document.documentElement.dataset.theme === "light" ? "dark" : "light"); if (!mode) refresh(); };
$("gripTime").onpointerdown = (e) => { const h0 = $("workspace").offsetHeight, y0 = e.clientY, move = (m) => document.body.style.setProperty("--time-h", clamp(h0 + y0 - m.clientY, 150, innerHeight * 0.6) + "px"), up = () => { removeEventListener("pointermove", move); removeEventListener("pointerup", up); }; e.preventDefault(); addEventListener("pointermove", move); addEventListener("pointerup", up); };
/* Buscador de acciones: todo lo que hace el estudio, y los planos por su diálogo */
const COMMANDS = [["Importar imagen o vídeo", "media"], ["Superponer imagen o vídeo", "overlay"], ["Añadir música", "music"], ["Añadir efecto de sonido", "fx"], ["Añadir título", "addTitle"], ["Dividir en el cabezal", "split", "S"], ["Duplicar plano", "copy", "D"], ["Quitar selección", "remove", "Supr"], ["Deshacer", "undo", "Ctrl Z"], ["Rehacer", "redo"], ["Reproducir", "play", "Espacio"], ["Ver todo el montaje", "fit"], ["Imán", "snap", "N"], ["Zonas seguras", "guides"], ["Pantalla completa", "full", "F"], ["Crear planos desde el guion", "breakdown"], ["Generar la voz de este plano", "synthesize"], ["Generar las voces que faltan", "synthesizeAll"], ["Exportar vídeo", "export"], ["Descargar subtítulos SRT", "srt"], ["Descargar storyboard", "board"], ["Aplicar este color a todos los planos", "gradeAll"], ["Guardar proyecto", "save", "Ctrl S"], ["Abrir proyecto", "project"], ["Proyecto nuevo", "new"], ["Cambiar tema claro u oscuro", "theme"]];
let found = [], hit = 0;
function palette() { $("paletteText").value = ""; listCommands(); $("palette").showModal(); $("paletteText").focus(); }
function listCommands() {
  const f = (t) => t.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase(), q = f($("paletteText").value.trim());
  found = [...[...$("pages").children].map((b) => ["Ir a " + b.textContent.trim(), () => go(b.dataset.go)]), ...COMMANDS.map(([t, id, key]) => [t, () => $(id).click(), key])].filter(([t]) => f(t).includes(q));
  if (q) shots.forEach((s, i) => { if (f(s.name + " " + s.line + " " + s.action).includes(q) && found.length < 60) found.push([`Plano ${i + 1}: ${(s.name ? s.name + ": " : "") + (s.line || s.action)}`.slice(0, 90), () => { picked = null; select(i); }]); });
  hit = 0; $("paletteList").replaceChildren(...(found.length ? found.map(([t, fn, key], i) => el("button", { onclick: () => { $("palette").close(); fn(); } }, el("span", { textContent: t }), ...(key ? [el("kbd", { textContent: key })] : []))) : [el("p", { className: "dim", textContent: "No hay ninguna acción ni diálogo con ese texto." })])); mark();
}
const mark = () => [...$("paletteList").children].forEach((c, i) => { c.classList.toggle("on", i === hit); if (i === hit) c.scrollIntoView({ block: "nearest" }); });
$("commands").onclick = palette; $("paletteText").oninput = listCommands; $("palette").onclick = (e) => e.target === $("palette") && $("palette").close();
$("paletteText").onkeydown = (e) => { const d = { ArrowDown: 1, ArrowUp: -1 }[e.key]; if (d) { e.preventDefault(); hit = clamp(hit + d, 0, found.length - 1); mark(); } if (e.key === "Enter") { e.preventDefault(); $("paletteList").children[hit]?.click?.(); } };
for (const [k, [label, a, b]] of Object.entries(GRADES)) { const i = el("input", { type: "range", id: "g-" + k, min: a, max: b, step: 0.01 }); i.oninput = () => { const s = shots[selected]; if (s) { s.grade[k] = Number(i.value); draw(s, time - start(selected)); } }; i.onpointerdown = i.onkeydown = () => { past.push(snapshot()); future = []; touch(); $("undo").disabled = false; }; $("grades").append(el("label", {}, label, i)); }
const LOOKS = { "Natural": {}, "Cálido": { temperature: 0.28, saturation: 1.06, contrast: 1.04 }, "Frío": { temperature: -0.3, contrast: 1.06, saturation: 0.92 }, "Noche": { exposure: -0.55, temperature: -0.35, saturation: 0.8, contrast: 1.12, vignette: 0.4 }, "Recuerdo": { saturation: 0.62, lift: 0.05, temperature: 0.18, grain: 0.35, vignette: 0.3 }, "Blanco y negro": { saturation: 0, contrast: 1.14, grain: 0.25 }, "Clínico": { exposure: 0.12, saturation: 0.86, temperature: -0.08, contrast: 1.03 } };
$("looks").append(...Object.entries(LOOKS).map(([t, g]) => el("button", { textContent: t, onclick: () => { const s = shots[selected]; if (s) edit(() => { s.grade = { ...neutral(), ...g }; refresh(); }); } })));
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
  mode = ""; busy(false); edit(() => { shots.push(...a); go("edit"); refresh(n); }); note(p.length + " planos creados. Selecciona uno e importa su imagen o vídeo para sustituir el cartón.");
});
function castPanel() {
  const names = [...new Set(shots.map((s) => s.name).filter(Boolean))];
  $("castNames").replaceChildren(...names.map((n) => el("option", { value: n })));
  $("castVoices").replaceChildren(...(names.length ? names.map((n) => {
    const sel = el("select", {}, el("option", { value: "", textContent: "Sin asignar" }), ...voices.filter((v) => v.available).map((v) => el("option", { value: v.id, textContent: v.label })));
    if (cast[n] && !voices.some((v) => v.id === cast[n])) sel.append(el("option", { value: cast[n], textContent: cast[n] }));
    sel.value = cast[n] || ""; sel.onchange = () => edit(() => { cast[n] = sel.value; $("undo").disabled = false; }); const l = el("label", {}, el("span", { className: "who", textContent: n }), sel); l.style.setProperty("--c", hue(n)); return l;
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
const webVoices = () => import("./lib/voces.js"); // se cargan al necesitarlas
function showVoices(best, emotions) {
  for (const id of ["speaker", "actorVoice"]) { const keep = id === "actorVoice" ? [el("option", { value: "", textContent: "Sin asignar" })] : []; $(id).replaceChildren(...keep, ...voices.map((v) => el("option", { value: v.id, textContent: v.label + (v.available ? "" : " (no disponible)"), disabled: !v.available, title: v.reason || "" }))); }
  $("speaker").value = voices.find((v) => v.id === best)?.available ? best : voices.find((v) => v.available)?.id || "";
  $("emotion").replaceChildren(...Object.entries(emotions).map(([value, textContent]) => el("option", { value, textContent }))); castPanel();
}
async function useWebVoices() {
  const w = await webVoices(); voices = Object.entries(w.VOICES).map(([id, v]) => ({ id, label: v.label, available: true, web: true }));
  showVoices("kokoro:em_alex", Object.fromEntries(Object.entries(w.EMOTIONS).map(([k, v]) => [k, v[3]])));
  $("voiceEngine").textContent = (await w.cached()) ? "Español latino. Se generan en este navegador, sin enviar el texto a nadie." : "Español latino. La primera vez se descargan 92 MB; después funcionan sin conexión y sin enviar el texto a nadie.";
}
async function connect(value) {
  token = value.trim(); if (!token) throw Error("Introduce el token de tu servidor local.");
  try {
    const c = await (await local("/api/vs/voices")).json(), w = (await webVoices()).VOICES;
    voices = Object.entries(c.voices).map(([id, v]) => (!v.available && w[id] ? { id, ...v, available: true, web: true, reason: "Se genera en el navegador" } : { id, ...v })); // sin modelo en el motor, la hace el navegador
    showVoices(c.default, c.emotions); $("voiceEngine").textContent = "Se generan en el motor de tu equipo."; $("voiceToken").hidden = true;
    $("engine").textContent = "Motor conectado"; $("engine").classList.add("ok"); $("engineOff").hidden = $("novelOff").hidden = true; $("engineOn").hidden = $("novelOn").hidden = false; $("medical").href = "/?token=" + encodeURIComponent(token); exportHint();
    note(voices.filter((v) => v.available).length + " voces disponibles en este equipo.");
  } catch (e) { token = ""; hush(); $("engine").textContent = "Modo web"; $("engine").classList.remove("ok"); $("engineOff").hidden = $("novelOff").hidden = false; $("engineOn").hidden = $("novelOn").hidden = true; exportHint(); throw e; }
}
$("engine").onclick = () => go("ai");
$("engineConnect").onclick = () => job(() => connect($("engineToken2").value));
$("loadVoices").onclick = () => job(() => connect($("engineToken").value));
async function perform(s, voice, emotion) {
  if (!s.line.trim() || !voice) throw Error("Hace falta un diálogo y una voz.");
  const how = { voice, speed: Number($("speed").value), emotion: emotion || $("emotion").value || "neutral", intensity: Number($("intensity").value), breaths: $("breaths").checked };
  if (!token || voices.find((v) => v.id === voice)?.web) {
    const { blob, visemes, words } = await (await webVoices()).speak({ text: s.line, ...how }, (p) => { $("progress").value = p; note(p < 1 ? `Descargando la voz: ${Math.round(p * 92)} de 92 MB. Solo la primera vez.` : "Generando la voz…"); }); if (!token) $("voiceEngine").textContent = "Español latino. Se generan en este navegador, sin enviar el texto a nadie."; return [blob, visemes, words];
  }
  const r = await (await local("/api/vs/perform", { text: s.line, ...how })).json();
  if (!/^\/out\/_say\/[a-f0-9]+\.wav$/.test(r.wav)) throw Error("Ruta de audio inválida.");
  const b = await (await local(r.wav)).blob(); return [b.slice(0, b.size, "audio/wav"), r.visemes, r.words];
}
$("synthesize").onclick = () => job(async () => { const s = shots[selected]; if (!s) return; note("Generando la voz…"); await attachVoice(s, ...(await perform(s, $("speaker").value))); if (s.name && !cast[s.name]) cast[s.name] = $("speaker").value; note("Voz añadida con tiempos de fonema."); });
$("audition").onclick = () => job(async () => { const s = shots[selected]; if (!s) return; note("Generando la prueba…"); const [b] = await perform(s, $("speaker").value), u = URL.createObjectURL(b), a = new Audio(u); a.onended = () => URL.revokeObjectURL(u); await a.play(); note("Reproduciendo la prueba. El plano no ha cambiado."); });
$("synthesizeCast").onclick = $("synthesizeAll").onclick = () => job(async () => {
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
    c.append(el("b", { textContent: a.name }), el("p", { className: "dim", textContent: (a.kind === "real" ? "Persona real autorizada" : "Personaje sintético") + `, ${a.references.length} referencias, ${a.history.length} proyectos` }),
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
/* ---------- novelas ---------- */
let novel = null, novelRun = 0, novelPics = new Map(), novelDirty = false; const MOODS = { tension: "Tensión", triste: "Triste", calida: "Cálida", misterio: "Misterio", triunfo: "Triunfo", ninguna: "Sin música" };
const nv = async (op, body) => (await local("/api/vs/novels" + (op ? "/" + op : ""), body)).json();
const PHASES = { guion: "Guion", personajes: "Personajes y rostros", voces: "Voces", imagenes: "Imágenes de los planos", video: "Actuación en vídeo" };
const STAGES = { voces: ["Voces", "En este equipo, en minutos."], retratos: ["Retratos de los personajes", "Kaggle, unos minutos."], claves: ["Imágenes de los planos", "Kaggle, unos 45 s por imagen."], video: ["Actuación en vídeo", "Kaggle. Es la etapa larga: horas."], labios: ["Labios", "En este equipo; mucho mejor con GPU."] };
async function novels() {
  const { novels: list } = await nv(); if (novel) return watchNovel();
  $("novels").replaceChildren(...(list.length ? list.map((x) => el("div", { className: "recent" }, el("button", { onclick: () => job(() => openNovel(x.id)) }, el("span", {}, el("b", { textContent: x.titulo }), el("small", { textContent: `${clockText(x.segundos)}, ${x.planos_total} planos, ${x.hechos.video[0]} en vídeo` }))),
    el("button", { className: "icon", title: "Borrar novela", textContent: "×", onclick: () => job(async () => { if (confirm(`¿Borrar «${x.titulo}» y todo lo generado para ella?`)) { await nv("delete", { id: x.id }); await novels(); } }) }))) : [el("p", { className: "dim", textContent: "Aún no has creado ninguna." })]));
}
const clockText = (s) => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;
async function openNovel(id) { const r = await nv(id); novel = r.novela; novel.id = id; novelDirty = false; $("novelHome").hidden = true; $("novelEdit").hidden = false; novelForm(); novelState(r); novelTab(r.hechos.voces[0] > 0); watchNovel(); }
const novelTab = (make) => { $("nvStory").hidden = make; $("nvMake").hidden = !make; $("nvTabStory").classList.toggle("on", !make); $("nvTabMake").classList.toggle("on", make); };
$("nvTabStory").onclick = () => novelTab(false); $("nvTabMake").onclick = () => job(async () => { if (novelDirty) await saveNovel(); novelTab(true); });
const field = (label, value, set, opts = {}) => { const { tag = "input", ...more } = opts, i = el(tag, { value, ...more }); i.oninput = i.onchange = () => { set(i.value); novelDirty = true; }; return el("label", { textContent: label }, i); };
const choose = (label, value, list, set) => { const s = el("select", {}, ...list.map(([v, t]) => el("option", { value: v, textContent: t }))); s.value = value; s.onchange = () => { set(s.value); novelDirty = true; }; return el("label", { textContent: label }, s); };
const key = (o, base) => { let i = 1; while (o[base + i]) i++; return base + i; };
function novelForm() {
  const n = novel; $("nvTitle").value = n.titulo; $("nvHook").value = n.gancho; $("nvMoral").value = n.moraleja || ""; $("nvLiteral").checked = !!n.literal; $("nvPhases").checked = !!n.por_fases;
  const flag = (o, k, label) => { const c = el("input", { type: "checkbox", checked: !!o[k] }); c.onchange = () => { if (c.checked) o[k] = true; else delete o[k]; novelDirty = true; }; return el("label", { className: "check" }, c, label); };
  const drop = (o, k) => el("button", { textContent: "Quitar", onclick: () => { if (Array.isArray(o)) o.splice(k, 1); else { delete o[k]; for (const e of n.escenas) e.presentes = e.presentes.filter((x) => x !== k); } novelDirty = true; novelForm(); } });
  const usable = voices.filter((v) => v.available && !v.web && !/^(edge|voz_)/.test(v.id)).map((v) => [v.id, v.label]);
  $("nvCast").replaceChildren(...Object.entries(n.personajes).map(([k, p]) => el("div", { className: "card" }, el("div", { className: "cols" }, field("Nombre", p.nombre, (v) => (p.nombre = v), { maxLength: 30 }), choose("Voz", p.voz, usable.some(([v]) => v === p.voz) ? usable : [[p.voz, p.voz], ...usable], (v) => (p.voz = v))),
    field("Aspecto y vestuario, en inglés", p.referencia || "", (v) => { if (v) p.referencia = v; else delete p.referencia; }, { tag: "textarea", rows: 3, maxLength: 500 }), flag(p, "local", "Reservado a este equipo: nunca se envía a Kaggle"), flag(p, "sin_rostro", "Solo voz: no tiene rostro"), drop(n.personajes, k))));
  $("nvPlaces").replaceChildren(...Object.entries(n.lugares).map(([k, p]) => el("div", { className: "card" }, field("Nombre", p.nombre, (v) => (p.nombre = v), { maxLength: 60 }), field("Decorado, en inglés", p.decorado, (v) => (p.decorado = v), { tag: "textarea", rows: 2, maxLength: 500 }), drop(n.lugares, k))));
  $("nvScenes").replaceChildren(...n.escenas.map((e, i) => el("div", { className: "card" }, el("b", { textContent: "Escena " + (i + 1) }), el("div", { className: "cols" }, choose("Lugar", e.lugar, Object.entries(n.lugares).map(([k, p]) => [k, p.nombre]), (v) => (e.lugar = v)), choose("Música", e.musica || "tension", Object.entries(MOODS), (v) => (e.musica = v))),
    el("div", { className: "row" }, ...Object.entries(n.personajes).map(([k, p]) => { const c = el("input", { type: "checkbox", checked: e.presentes.includes(k) }); c.onchange = () => { e.presentes = Object.keys(n.personajes).filter((x) => (x === k ? c.checked : e.presentes.includes(x))); novelDirty = true; }; return el("label", { className: "check" }, c, p.nombre); })),
    field("Texto", e.texto, (v) => (e.texto = v), { tag: "textarea", rows: 9, maxLength: 12000 }), drop(n.escenas, i))));
}
for (const [id, k] of [["nvTitle", "titulo"], ["nvHook", "gancho"], ["nvMoral", "moraleja"]]) $(id).oninput = () => { novel[k] = $(id).value; novelDirty = true; };
for (const [id, k] of [["nvLiteral", "literal"], ["nvPhases", "por_fases"]]) $(id).onchange = () => { if ($(id).checked) novel[k] = true; else delete novel[k]; novelDirty = true; };
$("nvCancel").onclick = () => job(async () => { if (!confirm("El estudio dejará de esperar y no recogerá el resultado. El cuaderno se detiene en la web de Kaggle. ¿Continuar?")) return; novelState(await nv("cancel", { id: novel.id })); });
$("nvAddCast").onclick = () => { const k = key(novel.personajes, "personaje"); novel.personajes[k] = { nombre: "Personaje " + "ABCDEFGHIJKL"[Object.keys(novel.personajes).length], voz: "f_natural", referencia: "" }; novelDirty = true; novelForm(); };
$("nvAddPlace").onclick = () => { novel.lugares[key(novel.lugares, "lugar")] = { nombre: "Lugar", decorado: "" }; novelDirty = true; novelForm(); };
$("nvAddScene").onclick = () => { novel.escenas.push({ lugar: Object.keys(novel.lugares)[0], presentes: Object.keys(novel.personajes).slice(0, 2), musica: "tension", texto: "" }); novelDirty = true; novelForm(); };
async function saveNovel() { const r = await nv("save", { novel }); novel.id = r.id; novelDirty = false; novelState(r); return r; }
const started = async (r) => { await openNovel(r.id); note("Novela creada: " + r.planos_total + " planos."); };
$("novelSave").onclick = () => job(async () => { const r = await saveNovel(); note(`Novela guardada: ${r.planos_total} planos, ${clockText(r.segundos)}.`); });
$("novelBack").onclick = () => job(async () => { if (novelDirty && !confirm("Hay cambios sin guardar. ¿Salir y perderlos?")) return; novel = null; $("novelHome").hidden = false; $("novelEdit").hidden = true; await novels(); });
$("novelWrite").onclick = () => job(async () => { note("Tu IA está escribiendo la novela. En un equipo sin GPU puede tardar mucho…"); await started(await nv("write", { idea: $("novelIdea").value, minutes: Number($("novelMinutes").value) })); });
$("novelImport").onclick = () => job(async () => { await started(await nv("import", { text: $("novelText").value })); $("novelText").value = ""; });
$("novelGuide").onclick = () => job(async () => { const idea = $("novelIdea").value.trim(); await navigator.clipboard.writeText((await nv()).guide + `\n\nIdea: ${idea || "elige tú una injusticia familiar cotidiana"}\nDuración aproximada: ${$("novelMinutes").value} minutos.`); note("Copiado. Pégalo en tu IA y trae aquí su respuesta."); });
$("novelBlank").onclick = () => job(async () => started(await nv("save", { novel: { titulo: "Novela sin título", gancho: "Escribe aquí el conflicto", personajes: { ana: { nombre: "Ana", voz: "f_natural", referencia: "a 35-year-old Latina woman, long dark hair, red blouse" }, luis: { nombre: "Luis", voz: "m_calida", referencia: "a 40-year-old Latino man, short black hair, grey suit" } }, lugares: { sala: { nombre: "Sala", decorado: "a bright modern living room with a beige sofa and large windows" } }, escenas: [{ lugar: "sala", presentes: ["ana", "luis"], musica: "tension", texto: "ANA (tensa): ¿Desde cuándo lo sabías?\nLUIS (triste): Desde el primer día." }] } })));
function novelState(r) {
  const h = r.hechos; $("nvUserBox").hidden = r.kaggle; $("nvLength").textContent = `${r.planos_total} planos, ${clockText(r.segundos)}.`;
  $("nvStages").replaceChildren(...Object.entries(STAGES).map(([k, [name, where]]) => { const t = r.trabajos[k] || {}, [a, b] = h[k], on = t.estado === "en curso", full = a === b && b;
    return el("li", { className: t.estado === "error" ? "bad" : on ? "now" : "" }, el("div", { className: "row" }, el("b", { textContent: name }), el("span", { className: "dim", textContent: `${a} de ${b}` }), el("span", { className: "gap" }), el("button", { textContent: on ? "En marcha" : full ? "Hecho" : a ? "Continuar" : "Generar", disabled: on || full, onclick: () => job(async () => { if (novelDirty) await saveNovel(); novelState(await nv("produce", { id: r.id, stage: k, user: $("nvUser").value.trim() || null })); note(name + ": en marcha. Puedes seguir trabajando."); }) })), el("p", { className: "dim", textContent: t.error || (on ? t.paso : where) })); }));
  $("nvCancel").hidden = !Object.values(r.trabajos).some((t) => t.estado === "en curso" && t.cuaderno); $("nvPhaseBox").hidden = !r.fases;
  $("nvPhaseList").replaceChildren(...Object.entries(r.fases || {}).map(([k, s]) => el("div", { className: "row" }, el("b", { textContent: PHASES[k] }), el("span", { className: "dim", textContent: { aprobada: "Aprobado", cambiada: "Ha cambiado: revísalo otra vez", pendiente: "Pendiente" }[s] }), el("span", { className: "gap" }),
    el("button", { textContent: s === "aprobada" ? "Retirar" : "Aprobar", onclick: () => job(async () => { if (novelDirty) await saveNovel(); novelState(await nv("approve", { id: r.id, phase: k, ok: s !== "aprobada" })); }) }))));
  const sig = JSON.stringify([r.planos, r.retratos, r.trabajos.retratos?.hora]); if (novelState.sig === sig) return; novelState.sig = sig;
  const pic = (x) => { const i = el("img", { alt: "", loading: "lazy" }); (async () => { const k = r.id + x; if (!novelPics.has(k)) novelPics.set(k, local(`/api/vs/novels/${r.id}/image/${x}`).then((y) => y.blob()).then(URL.createObjectURL)); i.src = await novelPics.get(k); })().catch(console.warn); return i; };
  $("nvFaces").replaceChildren(...Object.entries(r.retratos).filter(([, ok]) => ok).map(([k]) => { novelPics.delete(r.id + "ref_" + k); return el("figure", {}, pic("ref_" + k), el("figcaption", {}, novel.personajes[k]?.nombre || k, el("button", { textContent: "Otro rostro", onclick: () => job(async () => { novel.personajes[k].semilla = (novel.personajes[k].semilla || 11) + 1; await saveNovel(); novelState(await nv("produce", { id: r.id, stage: "retratos", user: $("nvUser").value.trim() || null })); note("Nuevo retrato en marcha en Kaggle."); }) }))); }));
  $("nvShots").replaceChildren(...r.planos.map((p) => el("div", { className: "take" }, el("p", {}, el("b", { textContent: `${p.num} ` }), p.habla ? `${novel.personajes[p.habla]?.nombre || ""}: ${p.dialogo}` : { general: "Plano general", negro: "Fondo negro", reaccion: "Reacción", detalle: "Detalle", accion: "Acción" }[p.tipo] + (p.texto ? ": " + p.texto : ""), el("span", { className: "dim", textContent: ` ${p.segundos.toFixed(1)} s${p.etapa === "labios" ? ", con labios" : p.etapa === "video" ? ", en vídeo" : ""}${p.local ? ", reservado a este equipo" : ""}` })),
    ...(p.tomas.length ? [el("div", { className: "takes" }, ...p.tomas.map((t, i) => el("button", { className: (t === p.toma ? "on" : "") + (p.avisos?.[t] ? " warn" : ""), title: "Usar la toma " + (i + 1) + (p.avisos?.[t] ? ". Revisar: " + p.avisos[t].join("; ") : ""), ariaPressed: String(t === p.toma), onclick: () => job(async () => novelState(await nv("take", { id: r.id, shot: p.id, take: t }))) }, pic(t)))),
      ...(p.avisos?.[p.toma] ? [el("p", { className: "check", textContent: "Revisar: " + p.avisos[p.toma].join("; ") + "." })] : []),
      el("div", { className: "row" }, ...[["Otras imágenes", "claves"], ...(["video", "labios"].includes(p.etapa) ? [["Repetir actuación", "video"]] : [])].map(([t, stage]) => el("button", { textContent: t, onclick: () => job(async () => { novelState(await nv("produce", { id: r.id, stage, user: $("nvUser").value.trim() || null, shots: [p.id] })); note("Plano en marcha en Kaggle."); }) })))] : []))));
}
async function watchNovel() { const me = ++novelRun; while (novel && me === novelRun && side === "novel" && token) { if (!document.hidden && !mode) try { const r = await nv(novel.id + "/state"); if (me === novelRun && novel) novelState(r); } catch (e) { console.warn(e); } await sleep(8000); } }
const toEditor = (kind) => job(async () => {
  if (novelDirty) await saveNovel(); if (shots.length && !confirm("Se abrirá en lugar del montaje actual, que queda guardado en este navegador. ¿Continuar?")) return;
  note("Montando la novela…"); const o = await nv(novel.id + "/" + kind), blank = new Map();
  for (const [i, s] of o.shots.entries()) if (s.m < 0) { const c = await card(s, i + 1); blank.set(i, c.thumb); s.m = o.media.push(c.data) - 1; }
  const p = await unpack(o, o.name); for (const [i, thumb] of blank) Object.assign(p.shots[i].m, { card: true, thumb });
  if (dirty) { const m = mode; mode = ""; await autosave(); mode = m; } pid = crypto.randomUUID(); past = []; future = []; load(p); touch(); mode = ""; busy(false); go("edit"); $("fit").click(); note(`Novela montada: ${p.shots.length} planos.` + (p.shots.some((s) => !s.m.video) ? " Los que aún no tienen vídeo se ven como imagen fija o cartón." : ""));
});
$("nvOpen").onclick = () => toEditor("project"); $("nvShort").onclick = () => toEditor("short");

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
async function audioCues(from, until) { // [data, inicio en el tramo, salto, duración, dB, fondo]
  const out = [], add = (data, at, dur, gain, duck) => { const a = Math.max(at, from), b = Math.min(at + dur, until); if (b - a > 0.001) out.push({ data, start: a - from, skip: a - at, duration: b - a, gain, duck, fade: duck ? 0.4 : 0.004 }); };
  shots.forEach((s, i) => s.voice && add(s.voice, start(i) + s.offset, Math.min(s.duration - s.offset, s.voiceDuration || 300), 0, false));
  for (const x of items) if (x.data) add(x.data, x.start, x.duration, x.gain, x.track === "music");
  for (let i = 0; i < shots.length; i++) if (shots[i].m.video && shots[i].volume > -60 && start(i) < until && start(i) + shots[i].duration > from) { const d = await clipAudio(shots[i]); if (d) add(d, start(i), shots[i].duration, shots[i].volume, false); }
  return out;
}
const cuts = new Map();
async function clipAudio(s) { // el tramo usado del sonido original, ya a su velocidad
  const a = await soundOf(s.m); if (!a || s.trim >= a.duration) return null; const key = [s.m.id, s.trim, s.duration, s.rate].join(); if (cuts.has(key)) return cuts.get(key);
  const ac = new OfflineAudioContext(2, Math.ceil(s.duration * 48000), 48000), src = ac.createBufferSource(); src.buffer = a; src.playbackRate.value = s.rate; src.connect(ac.destination); src.start(0, s.trim);
  const b = await ac.startRendering(), d = await dataURL((await webVoices()).wav([b.getChannelData(0), b.getChannelData(1)], 48000)); if (cuts.size > 40) cuts.clear(); cuts.set(key, d); return d;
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
  const [a, b] = range(), from = start(a), until = start(b), fps = Number($("fps").value), frames = Math.max(1, Math.round((until - from) * fps)), p = Number($("res").value), long = (p * 16) / 9, v = $("aspect").value === "v", w = v ? p : long, h = v ? long : p, keep = [selected, time], format = $("format").value, engine = !!token;
  if (!engine && format === "png") return note("La secuencia PNG necesita el motor en tu equipo. Elige MP4 o WebM.", true);
  mode = "export"; abortExport = false; lastExport = { status: "en curso" }; busy(true); let id; const readers = new Map();
  try {
    note("Preparando el audio…"); await fonts; const env = await envelopes(fps), cues = await audioCues(from, until), t0 = performance.now();
    const x = await import("./lib/exportar.js"), paint = async (n) => { // un único camino para el motor y para el navegador
      const at = from + n / fps, i = clamp(locate(at), a, b - 1), s = shots[i], t = at - start(i);
      for (const [e, sec, , m] of videosAt(s, t + 0.5 / fps, at)) {
        if (!readers.has(m)) readers.set(m, await x.reader(new Blob([bytes(m.data)])).catch(() => null));
        const r = readers.get(m); if (r) m.frame = await r.at(sec); else await seek(e, sec);
      } time = at; draw(s, t, env.get(s.voice)?.[Math.round((t - s.offset) * fps)] || 0, at);
    }, progress = (n) => { $("progress").value = n / frames; if (n % 12 === 0) { updateClock(); const eta = ((performance.now() - t0) / (n + 1)) * (frames - n) / 1000; note(`Fotograma ${n + 1} de ${frames}` + (n > 24 ? `, quedan ${clock(eta)}` : "")); } };
    let r;
    if (engine) {
      ({ id } = await (await local("/api/vs/export/start", { width: w, height: h, fps, frames, format, audio: cues, lufs: $("loud").checked ? -16 : undefined })).json());
      resize(w, h); let sent = Promise.resolve();
      for (let n = 0; n < frames; n++) {
        if (abortExport) { await sent; throw Error("Exportación cancelada."); }
        await paint(n); const px = ctx.getImageData(0, 0, w, h).data; await sent; sent = local(`/api/vs/export/${id}/frame/${n}`, px, true); sent.catch(() => {}); progress(n);
      }
      await sent; note("Codificando y verificando…"); const f = await (await local(`/api/vs/export/${id}/finish`, {})).json(); id = null; r = f.report; link(await (await local(f.url)).blob(), f.name);
    } else {
      const audio = cues.length ? x.level(await x.mix(cues, frames / fps, decode), $("loud").checked ? -16 : null) : null; resize(w, h);
      const f = await x.encode({ canvas: screenCanvas, width: w, height: h, fps, frames, format, audio, paint, progress, aborted: () => abortExport }); r = f.report; link(f.blob, slug() + "." + format);
    }
    lastExport = { status: "terminada", ...r }; note(`Exportado y verificado: ${r.frames} fotogramas, ${r.width}×${r.height}, ${r.fps} fps.` + (r.audio === "opus" && format === "mp4" ? " El audio va en Opus: este navegador no incluye AAC." : ""));
  } catch (e) { if (id) local(`/api/vs/export/${id}/cancel`, {}).catch(() => {}); lastExport = { status: "fallida", error: e.message || String(e) }; fail(e); } finally { for (const [m, r] of readers) { delete m.frame; r?.close(); } mode = ""; preview(); busy(false); select(...keep); }
}
async function run(record) {
  if (mode || !shots.length) return;
  const [ra, rb] = record ? range() : [0, shots.length], from = record ? start(ra) : time >= length() - 0.02 ? 0 : time, until = start(rb), keep = [selected, time];
  mode = record ? "record" : "play"; abortExport = false; busy(true); let stream, ac; const playing = new Set();
  try {
    ac = new AudioContext(); await ac.resume(); const env = await envelopes(24), out = record ? ac.createMediaStreamDestination() : ac.destination, sources = [];
    for (const c of await audioCues(from, until)) { const src = ac.createBufferSource(), g = ac.createGain(); src.buffer = await decode(c.data); g.gain.value = 10 ** (c.gain / 20); src.connect(g).connect(out); sources.push([src, c, g]); if (abortExport) return; }
    let rec, done; const chunks = [];
    if (record) {
      stream = screenCanvas.captureStream(24); stream.addTrack(out.stream.getAudioTracks()[0]);
      const mimeType = ["video/webm;codecs=vp8,opus", "video/mp4"].find((x) => MediaRecorder.isTypeSupported(x)); if (!mimeType) throw Error("Este navegador no dispone de grabación compatible.");
      rec = new MediaRecorder(stream, { mimeType, videoBitsPerSecond: 6e6 }); rec.ondataavailable = (e) => e.data.size && chunks.push(e.data); done = new Promise((ok) => (rec.onstop = ok)); rec.onerror = () => (abortExport = true); rec.start(1000);
    }
    for (const c of sources.filter(([, c]) => c.duck)) for (const [, v] of sources) if (!v.duck) { const g = c[2].gain, x = 10 ** (c[1].gain / 20), a = Math.max(0, v.start - 0.25); g.setTargetAtTime(x * 0.355, ac.currentTime + 0.05 + a, 0.08); g.setTargetAtTime(x, ac.currentTime + 0.05 + v.start + v.duration + 0.15, 0.12); } // la música baja bajo los diálogos, también al escuchar
    note(record ? "Grabando en tiempo real. Mantén la pestaña visible." : "Reproduciendo"); const base = ac.currentTime + 0.05; let last = -1;
    for (const [src, c] of sources) src.start(base + c.start, c.skip, c.duration);
    while (!abortExport) {
      time = Math.min(until, from + Math.max(0, ac.currentTime - base)); if (time >= until) break;
      const i = locate(time), s = shots[i], t = time - start(i);
      const now = videosAt(s, t, time); // arranca los vídeos que entran y detiene los que salen
      for (const v of playing) if (last !== i || !now.some((x) => x[0] === v)) { v.pause(); playing.delete(v); }
      for (const [v, at, speed] of now) if (!playing.has(v)) { playing.add(v); v.onseeked = null; v.currentTime = at; v.playbackRate = speed; if (at < v.duration - 0.01) await v.play().catch(() => {}); } last = i;
      draw(s, t, env.get(s.voice)?.[Math.round((t - s.offset) * 24)] || 0); updateClock(); follow(); $("progress").value = (time - from) / (until - from); await new Promise(requestAnimationFrame);
    }
    if (rec) { rec.stop(); await done; if (!abortExport && chunks.length) link(new Blob(chunks, { type: rec.mimeType }), slug() + (rec.mimeType.includes("mp4") ? ".mp4" : ".webm")); }
    note(abortExport ? "Detenido." : record ? "Grabación terminada. Puede haber perdido fotogramas." : "Fin de la reproducción.");
  } catch (e) { fail(e); } finally { for (const v of playing) v.pause(); stream?.getTracks().forEach((t) => t.stop()); if (ac) await ac.close(); const at = time; mode = ""; busy(false); record ? select(...keep) : select(locate(at), at); }
}
const follow = () => { const l = $("lanes"), x = time * zoom; if (x < l.scrollLeft || x > l.scrollLeft + l.clientWidth - 40) l.scrollLeft = x - 60; };
$("play").onclick = () => (mode === "play" ? (abortExport = true) : run(false));
$("cancel").onclick = () => (abortExport = true);
$("export").onclick = () => { if (!shots.length) return note("Añade un plano antes de exportar."); if (token || window.VideoEncoder) return exportExact(); note("Este navegador no permite exportar fotograma a fotograma. Se graba en tiempo real a 720p."); run(true); };
const exportHint = () => ($("exportMode").textContent = token ? "Exportación fotograma a fotograma con FFmpeg. El archivo se verifica antes de entregarlo." : window.VideoEncoder ? "Exportación fotograma a fotograma en este navegador, sin instalar nada. El archivo se verifica antes de entregarlo." : "Este navegador solo puede grabar en tiempo real a 720p. Con Chrome o Edge la exportación es exacta.");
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
  shots: shots.map((s, i) => ({ shot: i + 1, ...Object.fromEntries(["scene", "name", "line", "action"].filter((k) => s[k]).map((k) => [k, s[k]])), start: +start(i).toFixed(2), duration: s.duration, transition: s.transition, camera: s.camera, media: s.m.card ? "cartón sin imagen" : s.m.video ? "vídeo" : "imagen", voice: !!s.voice })), ...(lastExport ? { export: lastExport } : {}),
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
  split_shot: ({ shot, at }) => { const i = shotAt(shot), s = shots[i]; if (at < 0.25 || s.duration - at < 0.25) throw Error("El corte debe quedar a más de 0,25 s de los bordes del plano."); if (s.voice && s.offset + s.voiceDuration > at) throw Error("La voz cruza ese corte."); return () => { picked = null; select(i, start(i) + at); $("split").click(); return { shots: shots.length, first: i + 1, second: i + 2 }; }; },
  add_render: async ({ job_id, name }) => { const m = await rendered(job_id); return () => { edit(() => { shots.push({ ...make(m), name: (name || "").slice(0, 32) }); refresh(shots.length - 1); }); return { shot: shots.length, duration: +shots.at(-1).duration.toFixed(2) }; }; },
  show: ({ shot }) => { const i = shotAt(shot); return () => { picked = null; select(i); return { shot: i + 1 }; }; },
  play: ({ shot }) => { const i = shot === undefined ? 0 : shotAt(shot); if (!shots.length) throw Error("No hay planos."); return () => { select(i); run(false); return { playing: true, from: +start(i).toFixed(2) }; }; },
  export: (a) => {
    if (!shots.length) throw Error("No hay planos."); const set = { format: a.format, res: a.resolution, fps: a.fps, aspect: a.aspect };
    for (const k in set) if (set[k] !== undefined && ![...$(k).options].some((o) => o.value === String(set[k]))) throw Error(`«${set[k]}» no es válido: ${[...$(k).options].map((o) => o.value).join(", ")}.`);
    return () => { for (const k in set) if (set[k] !== undefined) $(k).value = String(set[k]); $("scope").value = "all"; exportExact(); return { started: true, seconds: +length().toFixed(2) }; };
  },
  undo: () => { if (!past.length) throw Error("No hay nada que deshacer."); return () => { travel(past, future); return { shots: shots.length }; }; },
};
async function act({ action, args }) {
  if (!Object.hasOwn(ACTIONS, action)) throw Error("Acción desconocida.");
  for (let i = 0; mode; i++) { if (i > 300) throw Error("El editor está ocupado."); await new Promise((r) => setTimeout(r, 200)); }
  let apply; mode = "loading"; busy(true); try { apply = await ACTIONS[action](args); } finally { mode = ""; busy(false); }
  return apply();
}
/* Agentes en directo: cada orden aparece con su autor antes de ejecutarse, se puede frenar, y deja la imagen del resultado */
let listening = "", paused = false;
const READS = ["state", "show", "play", "export"], frameShot = () => { const c = el("canvas", { width: 160, height: Math.round((160 * H) / W) }); c.getContext("2d").drawImage(screenCanvas, 0, 0, c.width, c.height); return c.toDataURL("image/jpeg", 0.7); };
function feed(c) {
  const state = el("span", { className: "dim", textContent: "Trabajando…" }), more = el("div", { className: "row live" }), box = el("article", { className: "step now" }, el("header", {}, el("b", { textContent: c.agent || "Agente" }), el("time", { textContent: new Date().toLocaleTimeString("es", { hour: "2-digit", minute: "2-digit", second: "2-digit" }) })), el("p", { textContent: DESC[c.action]?.(c.args) || c.action }), more, state);
  if ($("feed").querySelector(".dim:only-child")) $("feed").replaceChildren(); $("feed").prepend(box); while ($("feed").children.length > 80) $("feed").lastChild.remove();
  return {
    say: (t) => (state.textContent = t),
    ask: (until) => new Promise((ok, no) => {
      const end = (fn, v) => { clearInterval(z); more.replaceChildren(); fn(v); }, z = setInterval(() => { if (Date.now() > until) end(no, Error("La persona no ha respondido a tiempo. No se ha cambiado nada.")); else if (!listening) end(no, Error("La persona ha retirado el permiso.")); }, 200);
      state.textContent = "Espera tu respuesta"; more.replaceChildren(el("button", { className: "main", textContent: "Permitir", onclick: () => end(ok) }), el("button", { textContent: "Rechazar", onclick: () => end(no, Error("La persona ha rechazado este cambio.")) })); note((c.agent || "Un agente") + " quiere hacer un cambio. Míralo en el módulo IA.");
    }),
    done: (undoable) => {
      box.classList.remove("now"); state.textContent = "Hecho"; if (c.action !== "state") box.insertBefore(el("img", { src: frameShot(), alt: "Resultado" }), more);
      if (undoable) { const n = past.length, mine = past.at(-1), b = el("button", { textContent: "Deshacer", onclick: () => { if (mode) return; if (past.length !== n || past.at(-1) !== mine) return note("Hay cambios posteriores. Deshazlos antes, en orden."); travel(past, future); b.remove(); state.textContent = "Deshecho"; } }); more.replaceChildren(b); }
    },
    fail: (e) => { box.classList.remove("now"); box.classList.add("bad"); state.textContent = e.message || String(e); },
  };
}
function presence(name) { // señala en la línea de tiempo dónde acaba de trabajar el agente
  if (!shots.length) return; const p = $("presence"); p.textContent = name; p.style.left = start(selected) * zoom + "px"; p.style.width = shots[selected].duration * zoom + "px"; p.hidden = false; clearTimeout(presence.z); presence.z = setTimeout(() => (p.hidden = true), 5000); const l = $("lanes"), x = start(selected) * zoom; if (x < l.scrollLeft || x > l.scrollLeft + l.clientWidth - 60) l.scrollLeft = Math.max(0, x - 80);
}
async function obey(c) {
  const card = feed(c), until = Date.now() + 100000, me = listening, reads = READS.includes(c.action);
  try {
    while (paused && c.action !== "state") { card.say("En pausa"); if (Date.now() > until) throw Error("La persona ha pausado a los agentes. Vuelve a intentarlo más tarde."); if (listening !== me) throw Error("La persona ha retirado el permiso."); await sleep(200); }
    if (!reads && $("aiMode").value === "ask") await card.ask(until);
    if (listening !== me) throw Error("La persona ha retirado el permiso.");
    card.say("Trabajando…"); const keep = shots[selected], at = time, n = past.length, top = past.at(-1), data = await act(c), changed = past.length !== n || past.at(-1) !== top;
    if (!reads) { presence(c.agent || "Agente"); note((c.agent || "Un agente") + " ha cambiado el montaje. Puedes deshacerlo."); }
    card.done(!reads && changed && c.action !== "undo"); if (!reads && !$("aiFollow").checked && shots.includes(keep)) select(shots.indexOf(keep), at); return { data };
  } catch (e) { card.fail(e); return { error: e.message || String(e) }; }
}
async function listen() {
  const me = (listening = Array.from(crypto.getRandomValues(new Uint8Array(12)), (x) => x.toString(16).padStart(2, "0")).join("")); $("aiLive").hidden = false;
  while (listening === me) {
    try {
      const c = await (await local("/api/vs/canal/next", { editor: me })).json();
      if (listening !== me) break;
      if (c.replaced) { hush(); note("Otra pestaña del estudio recibe ahora las órdenes de las IA."); break; }
      if (c.id) await local("/api/vs/canal/result", { editor: me, id: c.id, ...(await obey(c)) });
    } catch { await sleep(3000); }
  }
}
function hush() { const me = listening; listening = ""; $("aiAllow").checked = false; $("aiLive").hidden = true; if (me && token) local("/api/vs/canal/close", { editor: me }).catch(() => {}); }
$("aiAllow").onchange = () => ($("aiAllow").checked ? (listen(), note("Las IA conectadas ya pueden editar este montaje.")) : (hush(), note("Permiso retirado.")));
$("aiPause").onclick = () => { paused = !paused; $("aiPause").textContent = paused ? "Reanudar agentes" : "Pausar agentes"; $("aiPause").classList.toggle("main", paused); note(paused ? "Agentes en pausa: sus órdenes esperan." : "Agentes reanudados."); };
/* Vídeos que produce el motor, los pida un agente o tú */
async function rendered(id) {
  const j = (await (await local("/api/vs/jobs")).json()).jobs.find((x) => x.id === id); if (!j) throw Error("No existe esa producción: " + id); if (!j.video) throw Error(j.status === "error" ? "Esa producción falló: " + j.error : "Esa producción aún no ha terminado.");
  return media(await dataURL((await (await local(j.video)).blob()).slice(0, undefined, "video/mp4")));
}
let watching = false;
async function jobs() {
  if (watching) return; watching = true;
  try { while (token && side === "ai") {
    if (!document.hidden && mode !== "export") {
      const { jobs: list } = await (await local("/api/vs/jobs")).json(), key = JSON.stringify(list);
      if (list.length && jobs.key !== key) { jobs.key = key; $("jobs").replaceChildren(...list.map((j) => el("article", { className: "step" + (j.status === "running" ? " now" : j.status === "error" ? " bad" : "") }, el("header", {}, el("b", { textContent: j.name }), el("time", { textContent: { queued: "En cola", running: "Produciendo", done: "Terminado", error: "Falló" }[j.status] || j.status })), el("p", { className: "dim", textContent: j.error || j.step }), ...(j.video ? [el("div", { className: "row" }, el("button", { textContent: "Añadir al montaje", onclick: () => job(async () => { const m = await rendered(j.id); mode = ""; busy(false); edit(() => { shots.push(make(m)); refresh(shots.length - 1); }); note("Vídeo añadido al montaje."); }) }))] : [])))); }
    } await sleep(3000);
  } } catch (e) { console.warn(e); } finally { watching = false; }
}

const DESC = { script: (a) => "Crear planos desde un guion:\n" + a.text, add_shot: (a) => "Añadir plano: " + (a.name ? a.name + ": " : "") + (a.line || a.action || ""), update_shot: ({ shot, ...a }) => `Cambiar plano ${shot}: ` + Object.entries(a).map(([k, v]) => (LABEL[k] || k) + " → " + v).join(", "),
  move_shot: (a) => `Mover plano ${a.shot} a la posición ${a.to}`, remove_shot: (a) => "Quitar plano " + a.shot, add_title: (a) => `Título «${a.text}» en ${a.start} s`, grade: ({ shot, ...g }) => (shot ? "Color del plano " + shot : "Color de todos los planos") + ": " + Object.entries(g).map(([k, v]) => GRADES[k][0] + " " + v).join(", "),
  voice: (a) => "Generar la voz del plano " + a.shot, split_shot: (a) => `Dividir el plano ${a.shot} a los ${a.at} s`, add_render: () => "Añadir un vídeo producido por el motor", show: (a) => "Enseñarte el plano " + a.shot, play: () => "Reproducir el montaje", export: () => "Exportar el montaje", undo: () => "Deshacer el último cambio", state: () => "Leer el montaje" };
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
$("voiceToken").hidden = $("engineForm").hidden = !isLocal;
{ let t; try { t = localStorage.getItem("vs-tema"); } catch {} setTheme(t || "dark"); }
const fonts = document.fonts.load("600 34px Archivo").catch(() => {}); fonts.then(() => { if (!mode) select(selected, time); });
preview(); go("edit"); refresh(); exportHint(); useWebVoices().catch(() => ($("voiceEngine").textContent = "Este navegador no puede cargar las voces neuronales."));
if (!location.hash.startsWith("#token=") && !new URLSearchParams(location.search).has("nuevo")) recents().then(async (l) => { if (l[0] && !shots.length && !mode && !dirty) await job(async () => { await openStored(l[0].id); note("Recuperado tu último proyecto: " + $("projectName").value + "."); }); }).catch(() => {}); else recents().catch(() => {});
{ const m = location.hash.match(/^#token=([\w-]+)$/); if (isLocal && m) { history.replaceState(null, "", location.pathname); $("engineToken").value = m[1]; job(() => connect(m[1])); } }
