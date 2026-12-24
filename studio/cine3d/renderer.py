"""Trazado de rayos SDF con ModernGL + pipeline de píxel heredado (8bitsMedicine).

GPU si existe (EGL); en CPU con Mesa llvmpipe. La salida del shader NO es color: es, por píxel,
(nivel de luz, material, profundidad, borde). El color sale de las rampas de paleta del «look» elegido:
así la imagen es píxel-arte nítido con una paleta controlada, no un render 3D genérico.
"""
from __future__ import annotations

import os
import math
import numpy as np
import cv2
from .looks import palette, LOOKS, NAMES, INDEX, BASE
from .sdf import compile_scene, compile_scene_ex, MAXI

_CTX = None
# materiales que se ven a través (translucidez real, 2 pasadas); el resto sólo tiene luz envolvente (SSS aprox.)
# Fase A.4 · multicapa opt-in: translucidez de las capas internas y material del interior de cada compartimento
MULTI_TRANS = {"pgc_peach": 0.7, "pgc_peach_nucleus": 0.55}
MULTI_INNER = {"pgc_peach": "c1_citoplasma", "pgc_peach_nucleus": "c1_nucleoplasma"}
SEE_THROUGH = {"amnion": 0.8, "pgc": 0.5, "endothelium": 0.55, "body_wall": 0.72, "pgc_peach": 0.5}  # body_wall: ventana anatómica (Fase A.1)


_GL_EXEC = None


def gl_thread(fn, *a, **k):
    """Ejecuta fn en el hilo GL único del proceso. Un contexto OpenGL/EGL es «actual» sólo en el hilo que lo creó;
    el servidor MCP atiende cada petición en un hilo distinto, así que todo el trabajo 3D pasa por aquí."""
    global _GL_EXEC
    import threading
    if _GL_EXEC is None:
        from concurrent.futures import ThreadPoolExecutor
        _GL_EXEC = ThreadPoolExecutor(max_workers=1, thread_name_prefix="gl")
        _GL_EXEC.submit(lambda: setattr(threading.current_thread(), "_bits_gl", True)).result()
    if getattr(threading.current_thread(), "_bits_gl", False):
        return fn(*a, **k)
    return _GL_EXEC.submit(fn, *a, **k).result()


def context():
    """Contexto OpenGL del hilo actual. Un contexto sólo es «actual» en el hilo que lo creó: si el notebook usa el
    motor desde el hilo principal y el servidor MCP desde el hilo GL, cada uno necesita el suyo (antes se compartía
    uno solo y el segundo hilo fallaba con «cannot create program»)."""
    import threading
    global _CTX
    if _CTX is None:
        _CTX = {}
    tid = threading.get_ident()
    if tid not in _CTX:
        import moderngl
        try:
            from studio.render.gpuinfo import preparar_egl_nvidia
            preparar_egl_nvidia()          # GPU NVIDIA en la nube: evita caer en llvmpipe si falta el JSON de glvnd
            dev = os.environ.get("BYSP_EGL_DEVICE")          # multi-GPU: un proceso por GPU (índice de dispositivo EGL)
            _CTX[tid] = (moderngl.create_standalone_context(backend="egl", device_index=int(dev)) if dev not in (None, "")
                         else moderngl.create_standalone_context(backend="egl"))
        except Exception:
            _CTX[tid] = moderngl.create_standalone_context()
    return _CTX[tid]


def gl_info():
    try:
        c = context(); return {"renderer": c.info["GL_RENDERER"], "version": c.info["GL_VERSION"],
                               "gpu": "llvmpipe" not in c.info["GL_RENDERER"].lower()}
    except Exception as e:
        return {"renderer": None, "error": str(e)[:200], "gpu": False}


VERT = """#version 330
in vec2 in_pos; out vec2 uv; void main(){ uv = in_pos*0.5+0.5; gl_Position = vec4(in_pos,0.0,1.0); }"""

FRAG = """#version 330
in vec2 uv; out vec4 frag;
uniform vec2 uRes; uniform vec3 uEye; uniform vec3 uTarget; uniform float uFov; uniform float uRoll; uniform vec3 uUp;
uniform vec3 uKey; uniform vec3 uFill; uniform float uKeyI; uniform float uFillI; uniform float uRimI;
uniform float uAmb; uniform float uFog; uniform float uShK; uniform float uFar; uniform float uDetail;
uniform vec4 uCut; uniform float uCutOn;
uniform float uTrans[NMAT]; uniform float uWrap[NMAT]; uniform float uEmit[NMAT];
SCENE
vec2 map(vec3 p, bool inclT){ vec2 r = mapS(p, inclT);
  if(uCutOn>0.5){ float c = dot(p,uCut.xyz)-uCut.w; if(c>r.x) r = vec2(c, r.y); } return r; }
vec3 nrm(vec3 p, bool inclT, float e){ vec2 k=vec2(1.0,-1.0)*e;
  return normalize(k.xyy*map(p+k.xyy,inclT).x + k.yyx*map(p+k.yyx,inclT).x + k.yxy*map(p+k.yxy,inclT).x + k.xxx*map(p+k.xxx,inclT).x); }
vec2 march(vec3 ro, vec3 rd, bool inclT, float tmin){ float t=tmin; float m=-1.0;
  for(int i=0;i<STEPS;i++){ vec3 p=ro+rd*t; vec2 h=map(p,inclT); if(abs(h.x)<0.0007*t){ m=h.y; break; }
    t+=h.x*0.9; if(t>uFar) break; } return vec2(t, m); }
float shadow(vec3 ro, vec3 rd){ float res=1.0; float t=0.05*length(ro-uEye)*0.02+0.02;
  for(int i=0;i<24;i++){ float h=map(ro+rd*t,false).x; res=min(res, uShK*h/t); t+=clamp(h,0.02,2.0); if(res<0.02||t>40.0) break; }
  return clamp(res,0.0,1.0); }
float ao(vec3 p, vec3 n, float s){ float o=0.0; float w=1.0; for(int i=1;i<=4;i++){ float h=s*float(i); o+=w*(h-map(p+n*h,false).x); w*=0.6; }
  return clamp(1.0-o*1.4/s,0.0,1.0); }
vec2 shade(vec3 p, vec3 n, vec3 rd, int m, float dist){
  float tr=uWrap[m]; vec3 k=normalize(uKey);
  float w=tr*0.7; float df=clamp((dot(n,k)+w)/(1.0+w),0.0,1.0);
  float sh= df>0.0 ? shadow(p+n*0.01*dist*0.05+n*0.02, k) : 0.0;
  float a=ao(p,n,0.01*dist+0.05);
  float fl=max(dot(n,normalize(uFill)),0.0)*uFillI;
  float fres=pow(1.0-max(dot(n,-rd),0.0),3.0);
  float rim=fres*uRimI*(0.4+0.6*max(dot(-rd,k)*-1.0+0.5,0.0));
  float sss=pow(clamp(dot(rd,k),0.0,1.0),3.0)*tr*0.45;
  float det=(fbm3(p*uDetail*1.7)-0.5)*0.10;
  float lev=(uAmb + df*sh*uKeyI*0.85 + fl + sss)*(0.55+0.45*a) + det + rim*0.35 + uEmit[m]*0.45;
  return vec2(lev, rim); }
void main(){
  vec2 q=(uv*uRes-0.5*uRes)/(0.5*uRes.y);
  vec3 fw=normalize(uTarget-uEye); vec3 r0=normalize(cross(fw,normalize(uUp))); vec3 u0=cross(r0,fw);
  vec3 rt=cos(uRoll)*r0+sin(uRoll)*u0; vec3 u2=cos(uRoll)*u0-sin(uRoll)*r0;
  float f=1.0/tan(radians(uFov)*0.5);
  vec3 rd=normalize(q.x*rt + q.y*u2 + f*fw);
  vec2 h=march(uEye, rd, true, 0.05);
  float lev; float mat; float rim=0.0; float t=h.x;
  if(h.y<0.0){ mat=float(BGID); lev=0.18+0.25*fbm3(rd*3.0+vec3(0.0,0.0,uTime*0.02)); t=uFar;
     lev+=pow(clamp(dot(rd,normalize(uKey)),0.0,1.0),6.0)*0.25; }
  else {
    int m=int(h.y+0.5); vec3 p=uEye+rd*h.x; vec3 n=nrm(p,true,0.0005*h.x+0.002);
    vec2 s=shade(p,n,rd,m,h.x); lev=s.x; rim=s.y; mat=h.y;
    float tr=uTrans[m];
    if(tr>0.0){ // translúcido: lo que hay detrás (sólo opacos)
      vec2 h2=march(uEye, rd, false, h.x);
      float fres=pow(1.0-max(dot(n,-rd),0.0),2.0);
      float alpha=clamp((1.0-tr)+tr*fres*1.2,0.0,1.0);
      float blev=0.18; float bmat=float(BGID);
      if(h2.y>=0.0){ int m2=int(h2.y+0.5); vec3 p2=uEye+rd*h2.x; vec3 n2=nrm(p2,false,0.0005*h2.x+0.002);
        blev=shade(p2,n2,rd,m2,h2.x).x; bmat=h2.y; }
      if(alpha>=0.5){ lev=mix(blev*0.85, lev, alpha); }
      else { mat=bmat; lev=mix(blev, lev, alpha)+0.05; rim*=0.5; t=h2.y>=0.0?h2.x:uFar; }
    }
    float fo=1.0-exp(-t*uFog);
    float bgl=0.18+0.25*fbm3(rd*3.0);
    lev=mix(lev, bgl, fo);
    if(fo>0.7) mat=float(BGID);
  }
  frag=vec4(lev, mat, t, rim);
}
"""


HIST_FN = """uniform float uHist[NMAT];
vec2 vor3(vec3 p){ vec3 i=floor(p), f=fract(p); float d1=8.0, d2=8.0;
  for(int z=-1;z<=1;z++) for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec3 g=vec3(x,y,z);
    vec3 o=vec3(hash13(i+g), hash13(i+g+17.3), hash13(i+g+41.9))*0.8+0.1; float d=length(g+o-f);
    if(d<d1){ d2=d1; d1=d; } else if(d<d2) d2=d; }
  return vec2(d1,d2); }
float hist(vec3 p, int m){ float s=uHist[m]; if(s<=0.0) return 0.0; vec2 v=vor3(p/s);
  float nuc=1.0-smoothstep(0.24,0.34,v.x+0.06*(vnoise(p/s*3.0)-0.5));
  float mem=1.0-smoothstep(0.0,0.07,v.y-v.x);
  return -0.17*nuc-0.05*mem+(vnoise(p/s*1.7)-0.5)*0.06; }
"""


def _organico(src):
    """EP00 v3 · look documental: textura histológica 3D (núcleos y límites celulares, Voronoi) por material,
    sólo donde la escena la declara (`render.hist`: material → separación celular en unidades de escena)."""
    a = "float det=(fbm3(p*uDetail*1.7)-0.5)*0.10;"; assert a in src
    src = src.replace(a, a + " det+=hist(p,m);")
    b = "vec2 map(vec3 p, bool inclT){"; assert b in src
    return src.replace(b, HIST_FN.replace("NMAT", str(len(NAMES))) + b, 1)


class Renderer3D:
    """Compila una escena (nodo raíz de datos) y la dibuja con cámaras/estado por fotograma."""

    def __init__(self, scene_root, w=540, h=960, look="atlas", ss=2, steps=110, layers=1, trans_override=None, inner=None,
                 focus=None, tau=0.3, ghost=0.25, dim=0.6, band=0.0, envelope=None, cut_ao=0.0, cut_l=1.0, lift=0.0, hist=None):
        """layers>1 (Fase A.4, opt-in): transparencia multicapa por pelado (membrana → envoltura nuclear → nucléolo),
        interiores con identidad propia (`inner`: material → material de su interior), corte por compartimento y
        revelación selectiva (`focus`: material destacado; el resto se atenúa). layers=1: comportamiento anterior."""
        self.w, self.h, self.ss, self.look = w, h, ss, look
        self.lut, self.levels, self.props = palette(look)
        nat = bool(LOOKS[look].get("naturalista"))  # lenguaje documental naturalista (una capa, sombreado físico)
        self.layers = 1 if nat else int(layers); multi = self.layers > 1
        self.see = dict(SEE_THROUGH, **(trans_override or {})) if (multi or trans_override) else SEE_THROUGH  # A.5: también 1 capa
        trans = sorted(self.see)
        org = bool(LOOKS[look].get("continuo") or LOOKS[look].get("naturalista"))  # EP00 v3: geometría orgánica + textura histológica sólo en el look documental
        code, self.groups, self.nodes, self.volumes = compile_scene_ex(scene_root, trans, multicapa=multi, organico=org)
        from .naturalista import NAT_FRAG
        src = (NAT_FRAG if nat else FRAG_MULTI if multi else FRAG).replace("PEELK", str(self.layers)).replace("SCENE", code) \
            .replace("NMAT", str(len(NAMES))).replace("BGID", str(INDEX["bg"])).replace("STEPS", str(int(steps)))
        if org and not nat: src = _organico(src)
        ctx = context()
        self.prog = ctx.program(vertex_shader=VERT, fragment_shader=src)
        vbo = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
        self.vao = ctx.vertex_array(self.prog, [(vbo, "2f", "in_pos")])
        W, H = w * ss, h * ss
        self.tex = ctx.texture((W, H), 4, dtype="f4")
        self.fbo = ctx.framebuffer(color_attachments=[self.tex])
        self.W, self.H = W, H
        L = LOOKS[look]
        self._set("uRes", (float(W), float(H)))
        self._set("uKey", tuple(L["key"])); self._set("uFill", tuple(L["fill"]))
        for k, u in (("key_i", "uKeyI"), ("fill_i", "uFillI"), ("rim_i", "uRimI"), ("ambient", "uAmb"), ("shadow_k", "uShK")):
            self._set(u, float(L[k]))
        self._set("uTrans", [float(self.see.get(n, 0.0)) for n in NAMES])
        if multi:
            inn = dict(MULTI_INNER, **(inner or {}))
            self._set("uInner", [float(INDEX[inn[n]]) if n in inn else -1.0 for n in NAMES])
            self._set("uFocus", INDEX[focus] if focus else -1)
            self._set("uTau", float(tau)); self._set("uGhost", float(ghost)); self._set("uDim", float(dim))
            self._set("uBand", float(band)); self._set("uEnvMat", INDEX[envelope] if envelope else -1)
            self._set("uCutAO", float(cut_ao)); self._set("uCutL", float(cut_l)); self._set("uLift", float(lift))
        self._set("uWrap", [float(BASE[n][1]) for n in NAMES])
        if org or nat: self._set("uHist", [float((hist or {}).get(n, 0.0)) for n in NAMES])
        if nat:
            from .naturalista import albedos
            self._set("uAlb", albedos(NAMES, self.lut, self.levels)); self._set("uSSS", [float(BASE[n][1]) for n in NAMES])
        self._set("uEmit", [float(BASE[n][2]) * L["emissive_boost"] for n in NAMES])
        self.fog_base = L["fog"]; self.contrast = L["contrast"]
        self.inst = np.zeros((4, MAXI, 4), np.float32); self.inst[3, :, 3] = 1.0  # todas ocultas
        self._vtex = []  # Fase A.2: texturas 3D de distancia (unidades de textura 0..3)
        if self.volumes:
            from .volumes import load
            for k, (name, lo, hi) in enumerate(self.volumes):
                D, _ = load(name); n = D.shape[0]
                t3 = ctx.texture3d((n, n, n), 1, np.ascontiguousarray(D).tobytes(), dtype="f4")
                t3.filter = (0x2601, 0x2601); t3.repeat_x = t3.repeat_y = t3.repeat_z = False  # GL_LINEAR
                self._vtex.append(t3); self._set(f"uVol{k}", k)
        self.vol_bytes = sum(t.width * t.height * t.depth * 4 for t in self._vtex)

    def _set(self, name, v):
        if name in self.prog:
            self.prog[name].value = v

    def set_instances(self, group, items):
        """items: lista de dicts {pos, r, dir, phase, mot, div, apo, state}; se ocultan las sobrantes."""
        g = self.groups.get(group)
        if g is None:
            raise KeyError(f"grupo de instancias '{group}' no existe en la escena")
        s0, mx = g["start"], g["max"]
        self.inst[3, s0:s0 + mx, 3] = 1.0
        for j, it in enumerate(items[:mx]):
            i = s0 + j
            self.inst[0, i] = [*it["pos"], it.get("r", 1.0)]
            self.inst[1, i] = [*it.get("dir", (1, 0, 0)), it.get("phase", j * 1.7)]
            self.inst[2, i] = [it.get("mot", 0.3), it.get("div", 0.0), it.get("apo", 0.0), it.get("state", 0.0)]
            self.inst[3, i] = [g["kind"], it.get("mat", g["mat"]), it.get("mat2", g["mat2"]), 0.0]

    def render(self, t, eye, target, fov=40.0, roll=0.0, cut=None, fog=None, far=400.0, detail=0.5, up=(0.0, 1.0, 0.0), key=None):
        self._set("uKey", tuple(map(float, key)) if key is not None else tuple(LOOKS[self.look]["key"]))
        self._set("uUp", tuple(map(float, up)))
        self._set("uTime", float(t)); self._set("uEye", tuple(map(float, eye))); self._set("uTarget", tuple(map(float, target)))
        self._set("uFov", float(fov)); self._set("uRoll", float(roll)); self._set("uFar", float(far))
        self._focus = float(np.linalg.norm(np.subtract(eye, target, dtype=np.float64)))
        self._set("uFog", float(self.fog_base if fog is None else fog))
        self._set("uDetail", float(detail) * float(LOOKS[self.look].get("detail_scale", 1.0)))  # A.5: textura por look
        if cut is not None:
            self._set("uCut", tuple(map(float, cut[:4]))); self._set("uCutOn", 1.0)
            self._set("uCutS", tuple(map(float, cut[4:8])) if len(cut) >= 8 else (0.0, 0.0, 0.0, 0.0))  # A.4: corte local
        else:
            self._set("uCutOn", 0.0)
        for k, nm in enumerate(("uI0", "uI1", "uI2", "uI3")):
            if nm in self.prog:
                n = max(1, getattr(self.prog[nm], "array_length", MAXI) or MAXI)  # el compilador GLSL puede recortar el array
                self.prog[nm].write(self.inst[k][:n].tobytes())
        for k, t3 in enumerate(self._vtex):
            t3.use(location=k)
        self.fbo.use(); self.vao.render(mode=0x0005)  # TRIANGLE_STRIP
        raw = np.frombuffer(self.fbo.read(components=4, dtype="f4"), np.float32).reshape(self.H, self.W, 4)[::-1]
        return self.pixelize(raw)

    # ------------------------------------------------------------------ píxel
    def pixelize(self, raw):
        """Buffers de alta resolución → rejilla final por cobertura → rampas de paleta + contornos."""
        if LOOKS[self.look].get("naturalista"):
            from .naturalista import post
            return post(raw, float(getattr(self, "_focus", 0.0) or 0.0), LOOKS[self.look])
        if LOOKS[self.look].get("continuo"):  # EP00 v3 · look documental: sin cuantización ni contornos
            return self._continuo(raw)
        k = self.ss; h, w = self.h, self.w
        lev, mat, dep, rim = raw[..., 0], np.rint(raw[..., 1]).astype(np.int16), raw[..., 2], raw[..., 3]
        mat = np.clip(mat, 0, len(NAMES) - 1)
        # contornos en alta resolución: discontinuidad de profundidad o de material (sólo el lado cercano)
        edge = np.zeros(mat.shape, bool)
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            m2 = np.roll(mat, (dy, dx), (0, 1)); d2 = np.roll(dep, (dy, dx), (0, 1))
            edge |= ((np.abs(d2 - dep) > 0.08 * dep) & (dep < d2)) | ((m2 != mat) & (dep <= d2))
        edge &= self.props[mat, 2] > 0
        Lk = LOOKS[self.look]; emode = Lk.get("edges", "todos")
        if emode != "todos":  # Fase A.5: contorno sólo de silueta (profundidad); los cambios de material, línea suave
            edge_d = np.zeros(mat.shape, bool)
            for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                d2 = np.roll(dep, (dy, dx), (0, 1)); edge_d |= (np.abs(d2 - dep) > 0.08 * dep) & (dep < d2)
            edge_d &= self.props[mat, 2] > 0
        # cobertura k×k
        def blocks(a):
            return a[:h * k, :w * k].reshape(h, k, w, k).transpose(0, 2, 1, 3).reshape(h, w, k * k)
        M, L, E, R = blocks(mat), blocks(lev), blocks(edge), blocks(rim)
        if emode != "todos": ED = blocks(edge_d).sum(-1) * 2 >= k * k - 1 if k > 1 else edge_d
        if k > 1:
            cnt = (M[..., :, None] == M[..., None, :]).sum(-1)
            best = np.take_along_axis(M, cnt.argmax(-1)[..., None], -1)[..., 0]
            same = M == best[..., None]
            lv = (L * same).sum(-1) / np.maximum(1, same.sum(-1))
            ed = E.sum(-1) * 2 >= k * k - 1
            rm = R.mean(-1)
        else:
            best, lv, ed, rm = M[..., 0], L[..., 0], E[..., 0], R[..., 0]
        lv = np.clip((lv - 0.45) * self.contrast + 0.45, 0, 1)
        n = self.levels[best].astype(np.float32)
        if LOOKS[self.look].get("dither"):  # Fase A.1: difusión ordenada 2×2 entre niveles (opcional por look)
            hh, ww = lv.shape; B = (np.array([[0, 2], [3, 1]], np.float32) + 0.5) / 4 - 0.5
            lv = lv + np.tile(B, (hh // 2 + 1, ww // 2 + 1))[:hh, :ww] / n * 0.9
        q = np.clip(np.floor(lv * n), 0, n - 1).astype(np.int16)
        q[(rm > 0.55) & ~ed] = np.minimum(q[(rm > 0.55) & ~ed] + 1, (n - 1)[(rm > 0.55) & ~ed].astype(np.int16))
        if emode == "todos":
            q[ed] = 0
        else:  # silueta: tono más oscuro (o color de contorno); límite entre materiales: un tono por debajo (sel-out)
            inner = ed & ~ED; q[inner] = np.maximum(q[inner] - 1, 0); q[ED] = 0
        if Lk.get("clean"):  # Fase A.5: limpieza de píxeles huérfanos (agrupaciones coherentes, menos centelleo)
            q = _clean_orphans(q, best)
        img = self.lut[best, q]
        if emode != "todos" and Lk.get("outline_rgb") is not None:
            img[ED & (best != INDEX["bg"])] = Lk["outline_rgb"]
        # halo de emisión cuantizado (sin difuminar bordes: se suma en pasos)
        em = self.props[best, 1] * (lv > 0.5)
        if em.max() > 0 and LOOKS[self.look].get("halo", True):  # A.5: atlas_pixel sin halo (sólo paleta)
            g = cv2.GaussianBlur(em.astype(np.float32), (0, 0), 5) * 0.9
            g = np.floor(g * 5 + 0.5) / 5
            img = np.clip(img.astype(np.int16) + (g[..., None] * np.array([90, 100, 70])).astype(np.int16), 0, 255).astype(np.uint8)
        dmin = blocks(dep).min(-1)
        if Lk.get("rim_glow"):  # Fase A.5: halo de contraluz en pasos cuantizados (no difumina el píxel del sujeto)
            gm = cv2.GaussianBlur(((rm > 0.5) & (best != INDEX["bg"])).astype(np.float32), (0, 0), 2.0) * Lk["rim_glow"]
            gm = np.floor(gm * 4 + 0.5) / 4
            img = np.clip(img.astype(np.int16) + (gm[..., None] * np.array([70, 60, 40])).astype(np.int16), 0, 255).astype(np.uint8)
        img = self._grade(img, best, dmin)
        if Lk.get("dof") and getattr(self, "_focus", 0) > 0:  # Fase A.5: desenfoque de planos lejanos en 2 pasos
            img = _dof_palette(img, dmin, self._focus, Lk["dof"], self.lut, self.levels, best)
        self.last = {"mat": best, "lev": lv, "edge": ed}
        return img

    def _continuo(self, raw):
        """EP00 v3 · sombreado continuo (documental): rampa del material interpolada sin escalones, antialiasing por
        promedio de submuestras, sin contornos; perspectiva aérea, profundidad de campo, floración y viñeta continuas."""
        Lk = LOOKS[self.look]; k = self.ss; h, w = self.h, self.w
        lev, dep, rim = raw[..., 0], raw[..., 2], raw[..., 3]
        mat = np.clip(np.rint(raw[..., 1]).astype(np.int16), 0, len(NAMES) - 1)
        lv = np.clip((lev - 0.45) * self.contrast + 0.45, 0, 1)
        n = self.levels[mat].astype(np.float32); x = lv * (n - 1)
        i0 = np.floor(x).astype(np.int16); i1 = np.minimum(i0 + 1, (n - 1).astype(np.int16)); f = (x - i0)[..., None]
        col = self.lut[mat, i0].astype(np.float32) * (1 - f) + self.lut[mat, i1].astype(np.float32) * f
        bg = mat == INDEX["bg"]
        col += (np.clip(rim, 0, 1) * Lk.get("rim_tint", 0.0))[..., None] * np.array([150, 170, 200], np.float32) * (~bg)[..., None]
        sat = Lk.get("saturation", 1.0)
        if sat != 1.0:
            g = col.mean(-1, keepdims=True); col = g + (col - g) * sat
        img = cv2.resize(col, (w, h), interpolation=cv2.INTER_AREA)
        dm = cv2.resize(dep, (w, h), interpolation=cv2.INTER_AREA)
        bgm = cv2.resize(bg.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA) > 0.5
        f0 = float(getattr(self, "_focus", 0.0) or 0.0)
        if f0 > 0 and Lk.get("depth_cue"):
            fz = np.clip((dm - f0 * 1.1) / (f0 * 1.8), 0, 1) * Lk["depth_cue"]; fz[bgm] = 0
            haze = self.lut[INDEX["bg"], 3].astype(np.float32); img = img * (1 - fz[..., None]) + haze * fz[..., None]
        if f0 > 0 and Lk.get("dof"):
            fz = np.clip(np.abs(dm - f0) / (f0 * 0.9) - 0.15, 0, 1) * Lk["dof"]
            bl = cv2.GaussianBlur(img, (0, 0), max(1.0, w / 300)); img = img * (1 - fz[..., None]) + bl * fz[..., None]
        if Lk.get("bloom"):
            hi = np.clip(img - 170, 0, None); img = img + cv2.GaussianBlur(hi, (0, 0), w / 60) * Lk["bloom"]
        if Lk.get("vignette"):
            yy, xx = np.mgrid[0:h, 0:w]; r = np.hypot((xx + 0.5) / w - 0.5, ((yy + 0.5) / h - 0.5) * (h / w) * 0.62) * 2
            img *= (1 - np.clip((r - 0.55) / 0.7, 0, 1) ** 1.6 * Lk["vignette"])[..., None]
        if Lk.get("grain"):  # grano fijo (no parpadea) para romper bandas de 8 bits
            if getattr(self, "_grain", None) is None or self._grain.shape != (h, w):
                self._grain = np.random.default_rng(7).normal(0, 1, (h, w)).astype(np.float32)
            img += self._grain[..., None] * Lk["grain"]
        self.last = {"mat": cv2.resize(mat.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST), "lev": lv, "edge": None}
        return np.clip(img + 0.5, 0, 255).astype(np.uint8)

    def _grade(self, img, best, dep):
        """Gradación del look (Cinematic Atlas): perspectiva aérea hacia el azul marino de la identidad
        (separa planos: el sujeto enfocado queda intacto, lo lejano se hunde en el fondo) y viñeta suave.
        Ambas cuantizadas en escalones fijos → conservan el píxel nítido y no parpadean entre fotogramas."""
        L = LOOKS[self.look]; dc, vg = L.get("depth_cue", 0.0), L.get("vignette", 0.0)
        if not dc and not vg:
            return img
        out = img.astype(np.float32)
        if dc and getattr(self, "_focus", 0) > 0:
            f0 = self._focus
            f = np.clip((dep - f0 * 1.15) / (f0 * 1.6), 0, 1)
            f = np.floor(f * 4 + 0.5) / 4 * dc
            f[best == INDEX["bg"]] = 0
            haze = self.lut[INDEX["bg"], 3].astype(np.float32)
            out = out * (1 - f[..., None]) + haze * f[..., None]
        if vg:
            h, w = best.shape
            if getattr(self, "_vig", None) is None or self._vig.shape != (h, w):
                y, x = np.mgrid[0:h, 0:w]
                r = np.hypot((x + 0.5) / w - 0.5, ((y + 0.5) / h - 0.5) * (h / w) * 0.62) * 2
                v = np.clip((r - 0.62) / 0.55, 0, 1)
                self._vig = 1 - np.floor(v * 3 + 0.5) / 3 * vg
            out *= self._vig[..., None]
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def _clean_orphans(q, best):
    """Un píxel cuyo tono difiere del de sus 4 vecinos del mismo material, que coinciden entre sí, toma ese tono."""
    q = q.copy(); nb = [(np.roll(q, sh, ax), np.roll(best, sh, ax)) for sh, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1))]
    same = np.ones(q.shape, bool); v0 = nb[0][0]
    for qq, bb in nb:
        same &= (bb == best) & (qq == v0)
    fix = same & (q != v0); fix[0, :] = fix[-1, :] = fix[:, 0] = fix[:, -1] = False
    q[fix] = v0[fix]
    return q


def _dof_palette(img, dep, focus, amount, lut, levels, best):
    """Desenfoque de profundidad cuantizado: 2 escalones según la distancia; el resultado se reajusta al color más
    próximo de la PALETA del look (no aparecen colores nuevos). El sujeto enfocado no se toca."""
    f = np.clip((dep - focus * 1.25) / (focus * 1.5), 0, 1); f = np.floor(f * 2 + 0.5) / 2 * amount * 2
    if f.max() <= 0: return img
    out = img.copy()
    pal = np.unique(np.concatenate([lut[i, :levels[i]] for i in range(len(levels))]).reshape(-1, 3), axis=0).astype(np.float32)
    for step, sig in ((0.5, 0.9), (1.0, 1.6)):
        m = np.isclose(f, step * amount * 2) & (f > 0)
        if not m.any(): continue
        bl = cv2.GaussianBlur(img.astype(np.float32), (0, 0), sig)[m]
        idx = ((bl[:, None, :] - pal[None]) ** 2).sum(-1).argmin(1)
        out[m] = pal[idx].astype(np.uint8)
    return out


def look_at_orbit(target, dist, yaw, pitch):
    """Posición de cámara en órbita alrededor de un objetivo (grados)."""
    y, p = math.radians(yaw), math.radians(pitch)
    return [target[0] + dist * math.cos(p) * math.sin(y), target[1] + dist * math.sin(p), target[2] + dist * math.cos(p) * math.cos(y)]


# Fase A.4 · variante multicapa (opt-in). FRAG queda intacto: las escenas existentes compilan exactamente igual.
FRAG_MULTI = FRAG.replace('    if(tr>0.0){ // translúcido: lo que hay detrás (sólo opacos)\n      vec2 h2=march(uEye, rd, false, h.x);\n      float fres=pow(1.0-max(dot(n,-rd),0.0),2.0);\n      float alpha=clamp((1.0-tr)+tr*fres*1.2,0.0,1.0);\n      float blev=0.18; float bmat=float(BGID);\n      if(h2.y>=0.0){ int m2=int(h2.y+0.5); vec3 p2=uEye+rd*h2.x; vec3 n2=nrm(p2,false,0.0005*h2.x+0.002);\n        blev=shade(p2,n2,rd,m2,h2.x).x; bmat=h2.y; }\n      if(alpha>=0.5){ lev=mix(blev*0.85, lev, alpha); }\n      else { mat=bmat; lev=mix(blev, lev, alpha)+0.05; rim*=0.5; t=h2.y>=0.0?h2.x:uFar; }\n    }', '    bool secc=false;\n    if(uCutOn>0.5 && abs(dot(p,uCut.xyz)-uCut.w)<0.002*h.x+1e-4 && uInner[m]>=0.0){ // corte: material del compartimento\n      int cm=m; for(int k=1;k<PEELK;k++){ gPeel=k; vec2 r=mapS(p,true); if(r.x<0.0) cm=int(r.y+0.5); else break; } gPeel=0;\n      mat=float(uInner[cm]>=0.0 ? int(uInner[cm]+0.5) : cm); secc=true;\n      if(uFocus>=0 && cm!=uFocus) lev*=uDim;\n    }\n    if(tr>0.0 && !secc){ // Fase A.4 · multicapa opt-in: pelado de hasta PEELK capas, delante → detrás\n      float a0=clamp((1.0-tr)+tr*pow(1.0-max(dot(n,-rd),0.0),2.0)*1.2,0.0,1.0);\n      float dlev=lev; int dm=m; float dt=h.x;\n      if(uFocus>=0){ if(m==uFocus) a0=1.0; else { a0*=uGhost; dlev=lev*uDim; } }\n      float T=1.0-a0; float levF=dlev; int pm=m; float plev=lev; float tcur=h.x;\n      for(int k=1;k<PEELK;k++){\n        if(a0>=0.999) break;\n        gPeel=k; vec2 hk=march(uEye, rd, true, tcur+0.002*tcur+0.001);\n        bool inside=false; vec3 pk=uEye+rd*hk.x;\n        if(hk.y>=0.0){ gPeel=k-1; inside = map(uEye+rd*(hk.x-0.004*hk.x-0.002),true).x < 0.0; gPeel=k; }\n        int cm; float clev; float ca; bool term=false;\n        if(hk.y<0.0 || !inside){            // el rayo sale de la capa anterior sin otra estructura: su interior\n          if(uInner[pm]<0.0) break;\n          cm=int(uInner[pm]+0.5); clev=plev*0.88+0.04; ca=1.0; term=true;\n        } else {\n          cm=int(hk.y+0.5); vec3 nk=nrm(pk,true,0.0005*hk.x+0.002); clev=shade(pk,nk,rd,cm,hk.x).x;\n          float trk=uTrans[cm];\n          ca = trk>0.0 ? clamp((1.0-trk)+trk*pow(1.0-max(dot(nk,-rd),0.0),3.5)*1.2,0.0,1.0) : 1.0;\n          if(trk<=0.0) term=true;\n        }\n        if(uFocus>=0){ if(cm==uFocus) ca=1.0; else { if(!term) ca*=uGhost; clev*=uDim; } }\n        if(T>=uTau || cm==uFocus){ dm=cm; dlev=mix(levF, clev, clamp(0.55+0.45*T,0.0,1.0)); if(!(term&&(hk.y<0.0||!inside))) dt=hk.x; }\n        levF=mix(levF, clev, 0.5); T*=1.0-ca; pm=cm; plev=clev; tcur=hk.x;\n        if(term) break;\n      }\n      gPeel=0; mat=float(dm); lev=dlev; t=dt;\n    }').replace("uniform float uTrans[NMAT]; uniform float uWrap[NMAT]; uniform float uEmit[NMAT];\nSCENE", "uniform float uTrans[NMAT]; uniform float uWrap[NMAT]; uniform float uEmit[NMAT];\nuniform float uInner[NMAT]; uniform int uFocus; uniform float uTau; uniform float uGhost; uniform float uDim;\nSCENE")
assert FRAG_MULTI != FRAG
_MAP0 = "if(uCutOn>0.5){ float c = dot(p,uCut.xyz)-uCut.w; if(c>r.x) r = vec2(c, r.y); } return r; }"
assert _MAP0 in FRAG_MULTI
# corte pedagógico local (sólo multicapa): uCutS = (centro, radio); radio <= 0 → corte global como antes
FRAG_MULTI = FRAG_MULTI.replace(_MAP0, "if(uCutOn>0.5 && (uCutS.w<=0.0 || length(p-uCutS.xyz)<uCutS.w)){ float c = dot(p,uCut.xyz)-uCut.w; "
                                "if(c>r.x) r = vec2(c, r.y); } return r; }").replace("uniform vec4 uCut;", "uniform vec4 uCut; uniform vec4 uCutS;")


# Fase A.5 · sombreado de la sección (opt-in; con los valores por defecto el resultado es el de A.4):
#   uBand  = semiancho de la banda de la envoltura nuclear visible en el corte (unidades del mundo; 0 = sin banda)
#   uEnvMat = material de esa banda; uCutAO = oscurecimiento junto a los límites entre compartimentos (profundidad);
#   uCutL  = distancia a la que el oscurecimiento desaparece; uLift = realce del material destacado en la revelación
_SECC0 = "      mat=float(uInner[cm]>=0.0 ? int(uInner[cm]+0.5) : cm); secc=true;\n"
assert _SECC0 in FRAG_MULTI
FRAG_MULTI = FRAG_MULTI.replace(
    "      int cm=m; for(int k=1;k<PEELK;k++){ gPeel=k; vec2 r=mapS(p,true); if(r.x<0.0) cm=int(r.y+0.5); else break; } gPeel=0;\n" + _SECC0,
    "      int cm=m; int kin=0; float dB=1e5; gPeel=0; dB=abs(mapS(p,true).x);\n"
    "      for(int k=1;k<PEELK;k++){ gPeel=k; vec2 r=mapS(p,true); dB=min(dB,abs(r.x)); if(r.x<0.0){ cm=int(r.y+0.5); kin=k; } else break; } gPeel=0;\n"
    "      mat=float(uInner[cm]>=0.0 ? int(uInner[cm]+0.5) : cm); secc=true;\n"
    "      if(uCutAO>0.0) lev*=mix(1.0-uCutAO, 1.0, smoothstep(0.0, uCutL, dB));\n"
    "      if(uBand>0.0 && uEnvMat>=0){ gPeel=1; float de=mapS(p,true).x; gPeel=0; if(PEELK>2 && abs(de)<uBand && uInner[cm]>=0.0 && cm!=m){ mat=float(uEnvMat); lev*=0.9; }\n"
    "        else if(PEELK>2 && abs(de)<uBand && kin==0){ mat=float(uEnvMat); lev*=0.9; } }\n")
FRAG_MULTI = FRAG_MULTI.replace("uniform float uInner[NMAT]; uniform int uFocus;",
                                "uniform float uInner[NMAT]; uniform float uBand; uniform int uEnvMat; uniform float uCutAO; uniform float uCutL; uniform float uLift; uniform int uFocus;")
_F0 = "      gPeel=0; mat=float(dm); lev=dlev; t=dt;\n"
assert _F0 in FRAG_MULTI
FRAG_MULTI = FRAG_MULTI.replace(_F0, "      gPeel=0; mat=float(dm); lev=dlev; t=dt; if(uFocus>=0 && dm==uFocus) lev+=uLift;\n")


SLICE = """#version 330
in vec2 uv; out vec4 frag;
uniform vec3 uLo; uniform vec3 uHi; uniform float uZ; uniform float uDetail;
uniform float uTrans[NMAT]; uniform float uWrap[NMAT]; uniform float uEmit[NMAT];
SCENE
void main(){ vec3 p=vec3(mix(uLo.x,uHi.x,uv.x), mix(uLo.y,uHi.y,uv.y), uZ); vec2 h=mapS(p,true); frag=vec4(h.x,h.y,0.0,1.0); }"""


def sample_volume(scene_root, lo, hi, n=128, t=0.0):
    """Evalúa la SDF compuesta en una rejilla n³ (por cortes, en GL). Devuelve (dist[z,y,x], mat[z,y,x])."""
    code, groups, _ = compile_scene(scene_root, sorted(SEE_THROUGH))
    src = SLICE.replace("SCENE", code).replace("NMAT", str(len(NAMES)))
    ctx = context(); prog = ctx.program(vertex_shader=VERT, fragment_shader=src)
    vbo = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
    vao = ctx.vertex_array(prog, [(vbo, "2f", "in_pos")])
    tex = ctx.texture((n, n), 4, dtype="f4"); fbo = ctx.framebuffer(color_attachments=[tex])
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    prog["uLo"].value = tuple(lo); prog["uHi"].value = tuple(hi)
    if "uTime" in prog: prog["uTime"].value = float(t)
    for nm in ("uI0", "uI1", "uI2", "uI3"):
        if nm in prog:
            z = np.zeros((MAXI, 4), np.float32)
            if nm == "uI3": z[:, 3] = 1.0
            prog[nm].write(z.tobytes())
    D = np.zeros((n, n, n), np.float32); M = np.zeros((n, n, n), np.int16)
    for k, z in enumerate(np.linspace(lo[2], hi[2], n)):
        prog["uZ"].value = float(z); fbo.use(); vao.render(mode=0x0005)
        a = np.frombuffer(fbo.read(components=4, dtype="f4"), np.float32).reshape(n, n, 4)
        D[k] = a[..., 0]; M[k] = np.round(a[..., 1]).astype(np.int16)
    for o in (fbo, tex, vao, vbo, prog): o.release()
    return D, M


def export_obj(scene_root, path, lo, hi, n=160):
    """SDF → malla OBJ por material (marching cubes). Para Blender, visores web o impresión 3D."""
    from skimage.measure import marching_cubes
    D, M = sample_volume(scene_root, lo, hi, n)
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); step = (hi - lo) / (n - 1)
    v, f, nn, _ = marching_cubes(D, 0.0, spacing=(step[2], step[1], step[0]))
    v = v[:, ::-1] + lo  # (z,y,x) → (x,y,z)
    idx = np.clip(np.round((v - lo) / step).astype(int), 0, n - 1)
    vm = M[idx[:, 2], idx[:, 1], idx[:, 0]]
    fm = vm[f[:, 0]]
    with open(path, "w") as fh:
        fh.write("# BySP Studios cine3d SDF export\n")
        for p in v: fh.write(f"v {p[0]:.4f} {p[1]:.4f} {p[2]:.4f}\n")
        for m in np.unique(fm):
            name = NAMES[m] if 0 <= m < len(NAMES) else "skin"
            fh.write(f"usemtl {name}\n")
            for a, b, c in f[fm == m]: fh.write(f"f {c+1} {b+1} {a+1}\n")
    return {"vertices": int(len(v)), "faces": int(len(f)), "materials": sorted({NAMES[m] for m in np.unique(fm) if 0 <= m < len(NAMES)})}
