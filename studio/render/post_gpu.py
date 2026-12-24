"""Posproducción en GPU: la MISMA cadena que studio/render/post.py (profundidad de campo por niveles, floración,
exposición/saturación, ACES, contraste, gain/lift, sRGB, viñeta, grano) más el reescalado Lanczos-3 del render
interno a la salida, sin sacar de la GPU los AOV en coma flotante. Solo se lee el RGB8 final (y, si el plano tiene
rótulos, la profundidad/material para el control de oclusión).

Equivalencia con la CPU (medida en tests/test_v11_post_gpu.py y docs/v11/OPTIMIZACION_INDUSTRIAL.md):
- DOF: mismos niveles, pesos y gaussianas (radio = 4σ, como OpenCV; borde reflejado 101).
- Grano: misma distribución (normal, σ = grain, por píxel, semilla por fotograma) con un generador hash en GPU: no es
  bit a bit el de numpy, es estadísticamente equivalente.
- Sin equivalente en GPU (→ el plano usa la ruta CPU): `grade.outline` (perfil convencional) y supermuestreo ss > 1.
"""
from __future__ import annotations

import math

import numpy as np

from .post import COC_MAX, GRADE_DEFAULT

VERT = "#version 330\nin vec2 in_pos; void main(){ gl_Position = vec4(in_pos,0.0,1.0); }"

_COMMON = r"""#version 330
int refl(int i, int n){ if(i<0) i=-i; if(i>=n) i=2*n-2-i; return clamp(i,0,n-1); }
"""

COC = _COMMON + r"""
uniform sampler2D uAux; uniform float uFocusMM, uF, uA, uK, uScale, uMax; out vec4 o;
void main(){ ivec2 p=ivec2(gl_FragCoord.xy); float d=texelFetch(uAux,p,0).r;
  float S2=max(d*uScale*1000.0,1e-6); float c=uA*abs(S2-uFocusMM)/S2*uF/(uFocusMM-uF)*uK;
  o=vec4(clamp(c,0.0,uMax),0.0,0.0,1.0); }
"""

# desenfoque de un nivel: pasada horizontal (num = rgb·w, den = w; plain = rgb) con MRT
BLUR_H = _COMMON + r"""
uniform sampler2D uRgb; uniform sampler2D uCoc; uniform float uSig, uR; uniform int uRad, uWeighted;
layout(location=0) out vec4 oNum; layout(location=1) out vec4 oPlain;
void main(){ ivec2 p=ivec2(gl_FragCoord.xy); ivec2 n=textureSize(uRgb,0); vec4 a=vec4(0.0); vec3 b=vec3(0.0); float ws=0.0;
  for(int k=-uRad;k<=uRad;k++){ float g=exp(-0.5*float(k*k)/(uSig*uSig)); ws+=g; ivec2 q=ivec2(refl(p.x+k,n.x),p.y);
    vec3 c=texelFetch(uRgb,q,0).rgb; float w=1.0;
    if(uWeighted==1) w=clamp((texelFetch(uCoc,q,0).r-0.3*uR)/max(0.4*uR,1e-3),0.0,1.0);
    a+=g*vec4(c*w,w); b+=g*c; }
  oNum=a/ws; oPlain=vec4(b/ws,1.0); }
"""
BLUR_V = _COMMON + r"""
uniform sampler2D uNum; uniform sampler2D uPlain; uniform float uSig; uniform int uRad; out vec4 o;
void main(){ ivec2 p=ivec2(gl_FragCoord.xy); ivec2 n=textureSize(uNum,0); vec4 a=vec4(0.0); vec3 b=vec3(0.0); float ws=0.0;
  for(int k=-uRad;k<=uRad;k++){ float g=exp(-0.5*float(k*k)/(uSig*uSig)); ws+=g; ivec2 q=ivec2(p.x,refl(p.y+k,n.y));
    a+=g*texelFetch(uNum,q,0); b+=g*texelFetch(uPlain,q,0).rgb; }
  a/=ws; b/=ws; o=vec4(a.w>0.02 ? a.rgb/max(a.w,1e-6) : b, 1.0); }
"""
COMPOSE = _COMMON + r"""
uniform sampler2D uRgb, uCoc, uL1, uL2, uL3, uL4; uniform vec4 uLev; uniform int uDof; out vec4 o;
void main(){ ivec2 p=ivec2(gl_FragCoord.xy); vec3 c0=texelFetch(uRgb,p,0).rgb; if(uDof==0){ o=vec4(c0,1.0); return; }
  float c=texelFetch(uCoc,p,0).r; float L[5]=float[5](0.0,uLev.x,uLev.y,uLev.z,uLev.w);
  float idx=4.0; for(int i=0;i<4;i++){ if(c<=L[i+1]){ idx=float(i)+(c-L[i])/max(L[i+1]-L[i],1e-9); break; } }
  idx=clamp(idx,0.0,4.0); int i0=int(floor(idx)); float f=idx-float(i0); int i1=min(i0+1,4);
  vec3 s[5]=vec3[5](c0,texelFetch(uL1,p,0).rgb,texelFetch(uL2,p,0).rgb,texelFetch(uL3,p,0).rgb,texelFetch(uL4,p,0).rgb);
  o=vec4(s[i0]*(1.0-f)+s[i1]*f,1.0); }
"""
BLOOM_H = _COMMON + r"""
uniform sampler2D uSrc; uniform float uSig, uThr; uniform int uRad; out vec4 o;
void main(){ ivec2 p=ivec2(gl_FragCoord.xy); ivec2 n=textureSize(uSrc,0); vec3 a=vec3(0.0); float ws=0.0;
  for(int k=-uRad;k<=uRad;k++){ float g=exp(-0.5*float(k*k)/(uSig*uSig)); ws+=g;
    a+=g*max(texelFetch(uSrc,ivec2(refl(p.x+k,n.x),p.y),0).rgb-uThr,0.0); }
  o=vec4(a/ws,1.0); }
"""
BLOOM_V = _COMMON + r"""
uniform sampler2D uSrc; uniform float uSig; uniform int uRad; out vec4 o;
void main(){ ivec2 p=ivec2(gl_FragCoord.xy); ivec2 n=textureSize(uSrc,0); vec3 a=vec3(0.0); float ws=0.0;
  for(int k=-uRad;k<=uRad;k++){ float g=exp(-0.5*float(k*k)/(uSig*uSig)); ws+=g; a+=g*texelFetch(uSrc,ivec2(p.x,refl(p.y+k,n.y)),0).rgb; }
  o=vec4(a/ws,1.0); }
"""
GRADE = _COMMON + r"""
uniform sampler2D uSrc, uBloom; uniform float uBloomK, uExp, uSat, uCon, uVig, uGrain, uSeed; uniform vec3 uGain, uLift;
uniform int uHasBloom; out vec4 o;
float h1(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233))+uSeed*0.618)*43758.5453); }
vec3 aces(vec3 x){ return clamp((x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14),0.0,1.0); }
void main(){ ivec2 p=ivec2(gl_FragCoord.xy); ivec2 n=textureSize(uSrc,0); vec3 x=texelFetch(uSrc,p,0).rgb;
  if(uHasBloom==1) x+=texelFetch(uBloom,p,0).rgb*uBloomK;
  x*=uExp; float l=(x.r+x.g+x.b)/3.0; x=vec3(l)+(x-vec3(l))*uSat; vec3 c=aces(max(x,0.0));
  if(uCon!=1.0) c=clamp(0.5+(c-0.5)*uCon,0.0,1.0);
  c=c*uGain+uLift*(1.0-c); c=clamp(c,0.0,1.0);
  c=mix(12.92*c, 1.055*pow(c,vec3(1.0/2.4))-0.055, step(vec3(0.0031308),c));
  float W=float(n.x), H=float(n.y); float yy=H-1.0-float(p.y);            // fila de imagen (arriba = 0), como numpy
  if(uVig>0.0){ float r=length(vec2((float(p.x)+0.5)/W-0.5, ((yy+0.5)/H-0.5)*H/W*0.6))*2.0;
    c*=1.0-uVig*pow(clamp(r-0.45,0.0,1.0),1.6); }
  vec3 v=c*255.0;
  if(uGrain>0.0){ float u1=max(h1(vec2(float(p.x),yy)),1e-7), u2=h1(vec2(float(p.x)+0.371,yy+0.113));
    v+=sqrt(-2.0*log(u1))*cos(6.2831853*u2)*uGrain; }
  o=vec4(clamp(floor(v+0.5),0.0,255.0)/255.0,1.0); }
"""
# Lanczos-3 separable (convención de PIL: centro = (x+0,5)·escala, soporte 3·max(escala,1))
LANCZOS = _COMMON + r"""
uniform sampler2D uSrc; uniform int uAxis; uniform float uScale; out vec4 o;
float sinc(float x){ if(abs(x)<1e-6) return 1.0; x*=3.14159265; return sin(x)/x; }
float lz(float x){ return abs(x)<3.0 ? sinc(x)*sinc(x/3.0) : 0.0; }
void main(){ ivec2 p=ivec2(gl_FragCoord.xy); ivec2 n=textureSize(uSrc,0); int N = uAxis==0 ? n.x : n.y;
  int xo = uAxis==0 ? p.x : p.y; float fs=max(uScale,1.0); float sup=3.0*fs; float ctr=(float(xo)+0.5)*uScale;
  int x0=max(int(floor(ctr-sup+0.5)),0); int x1=min(int(floor(ctr+sup+0.5)),N);
  vec3 a=vec3(0.0); float ws=0.0;
  for(int i=x0;i<x1;i++){ float w=lz((float(i)-ctr+0.5)/fs); ws+=w; ivec2 q = uAxis==0 ? ivec2(i,p.y) : ivec2(p.x,i); a+=w*texelFetch(uSrc,q,0).rgb; }
  vec3 r=a/ws; r=clamp(floor(r*255.0+0.5),0.0,255.0)/255.0; o=vec4(r,1.0); }
"""

# rótulos (RGBA sin premultiplicar, como Image.alpha_composite) + conversión a YUV 4:2:0 BT.601 de rango limitado
# (la misma matriz que usa ffmpeg/swscale por defecto al pasar de rgb24 a yuv420p en la ruta clásica)
COMP_LAB = _COMMON + r"""
uniform sampler2D uSrc, uLab; uniform int uHasLab; out vec4 o;
void main(){ ivec2 p=ivec2(gl_FragCoord.xy); vec3 c=texelFetch(uSrc,p,0).rgb;
  if(uHasLab==1){ vec4 l=texelFetch(uLab,p,0); c=l.rgb*l.a+c*(1.0-l.a); }
  o=vec4(clamp(floor(c*255.0+0.5),0.0,255.0)/255.0,1.0); }
"""
YP = _COMMON + r"""
uniform sampler2D uSrc; out vec4 o;
void main(){ vec3 c=texelFetch(uSrc,ivec2(gl_FragCoord.xy),0).rgb*255.0;
  float y=16.0+(65.481*c.r+128.553*c.g+24.966*c.b)/255.0; o=vec4(floor(y+0.5)/255.0,0.0,0.0,1.0); }
"""
UVP = _COMMON + r"""
uniform sampler2D uSrc; out vec4 o;
void main(){ ivec2 q=ivec2(gl_FragCoord.xy)*2; vec3 c=vec3(0.0);
  for(int j=0;j<2;j++) for(int i=0;i<2;i++) c+=texelFetch(uSrc,q+ivec2(i,j),0).rgb; c*=255.0/4.0;
  float u=128.0+(-37.797*c.r-74.203*c.g+112.0*c.b)/255.0, v=128.0+(112.0*c.r-93.786*c.g-18.214*c.b)/255.0;
  o=vec4(floor(u+0.5)/255.0, floor(v+0.5)/255.0, 0.0, 1.0); }
"""


def _rad(sig):
    k = int(round(sig * 8 + 1)) | 1                      # tamaño de núcleo de OpenCV para CV_32F (4σ a cada lado)
    return (k - 1) // 2


class GPUPost:
    def __init__(self, R, out_w, out_h):
        self.rot = None
        self.R, self.ctx = R, R.ctx; c = self.ctx; W, H = R.W, R.H; self.W, self.H, self.OW, self.OH = W, H, out_w, out_h
        vbo = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
        P = lambda fs: (lambda p: (p, c.vertex_array(p, [(vbo, "2f", "in_pos")])))(c.program(vertex_shader=VERT, fragment_shader=fs))  # noqa: E731
        self.p = {k: P(v) for k, v in dict(coc=COC, bh=BLUR_H, bv=BLUR_V, comp=COMPOSE, gh=BLOOM_H, gv=BLOOM_V, grade=GRADE, lz=LANCZOS,
                                                     clab=COMP_LAB, y=YP, uv=UVP).items()}
        T = lambda w, h, comp=4, dt="f2": c.texture((w, h), comp, dtype=dt)  # noqa: E731
        self.coc = T(W, H, 1, "f4"); self.num = T(W, H); self.plain = T(W, H); self.lev = [T(W, H) for _ in range(4)]
        self.dofc = T(W, H, 4, "f4"); self.bt = T(W, H); self.bl = T(W, H); self.gr = T(W, H, 4, "f1")
        self.lzx = T(out_w, H); self.outt = T(out_w, out_h, 4, "f1")
        for t in [self.coc, self.num, self.plain, *self.lev, self.dofc, self.bt, self.bl, self.gr, self.lzx, self.outt]:
            t.filter = (0x2600, 0x2600)
        self.lab = T(out_w, out_h, 4, "f1"); self.cmp = T(out_w, out_h, 4, "f1"); self.held = T(out_w, out_h, 4, "f1")
        self.yt = T(out_w, out_h, 1, "f1"); self.uvt = T(out_w // 2, out_h // 2, 2, "f1")
        for t in (self.lab, self.cmp, self.yt, self.uvt):
            t.filter = (0x2600, 0x2600)
        F = c.framebuffer
        self.f = dict(coc=F([self.coc]), bh=F([self.num, self.plain]), lev=[F([t]) for t in self.lev], comp=F([self.dofc]),
                      gh=F([self.bt]), gv=F([self.bl]), gr=F([self.gr]), lzx=F([self.lzx]), out=F([self.outt]),
                      cmp=F([self.cmp]), y=F([self.yt]), uv=F([self.uvt]), held=F([self.held]))

    def _run(self, key, fbo, tex, **u):
        prog, vao = self.p[key]
        for i, (name, t) in enumerate(tex.items()):
            t.use(location=i)
            if name in prog:
                prog[name].value = i
        for k, v in u.items():
            if k in prog:
                prog[k].value = v
        fbo.use(); self.ctx.viewport = (0, 0, *fbo.size); vao.render(mode=0x0005)

    def _comp(self, top, label=None, items=None):
        if label is not None:
            self.lab.write(np.ascontiguousarray(label[::-1]).tobytes())
        self._run("clab", self.f["cmp"], {"uSrc": top, "uLab": self.lab}, uHasLab=int(label is not None))
        if items:
            if self.rot is None:
                from .rotulos_gpu import RotulosGPU
                self.rot = RotulosGPU(self.ctx, self.OW, self.OH)
            self.rot.dibujar(self.f["cmp"], items)

    def _yuv(self, top, label, items=None):
        self._comp(top, label, items)
        self._run("y", self.f["y"], {"uSrc": self.cmp}); self._run("uv", self.f["uv"], {"uSrc": self.cmp})
        OW, OH = self.OW, self.OH
        Y = np.frombuffer(self.f["y"].read(components=1, dtype="f1"), np.uint8).reshape(OH, OW)[::-1]
        UV = np.frombuffer(self.f["uv"].read(components=2, dtype="f1"), np.uint8).reshape(OH // 2, OW // 2, 2)[::-1]
        return Y.tobytes() + np.ascontiguousarray(UV[..., 0]).tobytes() + np.ascontiguousarray(UV[..., 1]).tobytes()

    def emitir(self, label=None, items=None):
        """Fotograma retenido (finish(yuv="retener")) + rótulos → YUV 4:2:0."""
        return self._yuv(self.held, label, items)

    def finish(self, aov, lens=None, grade=None, frame=0, yuv=False, label=None, items=None):
        """aov: lo que devuelve R.render(readback=False) (focus/fov). → RGB uint8 (OH, OW, 3), info."""
        g = dict(GRADE_DEFAULT, **(grade or {})); info = {}
        if g.get("outline"):
            raise ValueError("outline: usar la posproducción en CPU")
        rgb, aux = self.R.tex[0], self.R.tex[1]; src = rgb; dof = bool(lens and lens.get("fstop"))
        if dof:
            focus = float(lens.get("focus", aov["focus"]))
            scale = lens["subject_mm"] / 1000.0 / max(focus, 1e-9) if "subject_mm" in lens else lens["lens_scale_m"]
            f = float(lens["focal_mm"]); A = f / float(lens["fstop"]); S1 = max(focus * scale * 1000.0, f * 1.01)
            mx = float(self.W * float(lens.get("coc_max", COC_MAX)))
            self._run("coc", self.f["coc"], {"uAux": aux}, uFocusMM=S1, uF=f, uA=A, uScale=scale, uMax=mx,
                      uK=1.0 / float(lens.get("sensor_mm", 24.0)) * self.H)
            levels = [0.0, mx * 0.15, mx * 0.35, mx * 0.65, mx]
            for j, r in enumerate(levels[1:]):
                sg = max(r / 2.0, 0.5); rad = _rad(sg)
                self._run("bh", self.f["bh"], {"uRgb": rgb, "uCoc": self.coc}, uSig=sg, uR=r, uRad=rad, uWeighted=1)
                self._run("bv", self.f["lev"][j], {"uNum": self.num, "uPlain": self.plain}, uSig=sg, uRad=rad)
            self._run("comp", self.f["comp"], {"uRgb": rgb, "uCoc": self.coc, "uL1": self.lev[0], "uL2": self.lev[1],
                                               "uL3": self.lev[2], "uL4": self.lev[3]}, uLev=tuple(levels[1:]), uDof=1)
            src = self.dofc
        hb = g["bloom"] > 0
        if hb:
            sg = self.W / 80; rad = _rad(sg)
            self._run("gh", self.f["gh"], {"uSrc": src}, uSig=sg, uThr=float(g["bloom_threshold"]), uRad=rad)
            self._run("gv", self.f["gv"], {"uSrc": self.bt}, uSig=sg, uRad=rad)
        self._run("grade", self.f["gr"], {"uSrc": src, "uBloom": self.bl}, uHasBloom=int(hb), uBloomK=float(g["bloom"]),
                  uExp=float(g["exposure"]), uSat=float(g["saturation"]), uCon=float(g["contrast"]),
                  uGain=tuple(map(float, g["gain"])), uLift=tuple(map(float, g["lift"])), uVig=float(g["vignette"] or 0),
                  uGrain=float(g["grain"] or 0), uSeed=float(1000 + int(frame)))
        top = self.gr
        if (self.OW, self.OH) != (self.W, self.H):
            self._run("lz", self.f["lzx"], {"uSrc": self.gr}, uAxis=0, uScale=self.W / self.OW)
            self._run("lz", self.f["out"], {"uSrc": self.lzx}, uAxis=1, uScale=self.H / self.OH)
            top = self.outt
        if yuv == "retener":                           # se guarda el fotograma terminado; se emite después (emitir)
            src_fb = self.f["out"] if top is self.outt else self.f["gr"]
            self.ctx.copy_framebuffer(self.f["held"], src_fb); return None, info
        if yuv:                                        # rótulos + YUV 4:2:0 en GPU: se leen 1,5 bytes/píxel en vez de 3
            return self._yuv(top, label, items), info
        if items or label is not None:
            self._comp(top, label, items); top = self.cmp
        fb = {id(self.outt): self.f["out"], id(self.gr): self.f["gr"], id(self.cmp): self.f["cmp"]}[id(top)]
        img = np.frombuffer(fb.read(components=3, dtype="f1"), np.uint8).reshape(top.size[1], top.size[0], 3)[::-1]
        return np.ascontiguousarray(img), info
