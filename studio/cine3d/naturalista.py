"""BySP · lenguaje documental: iluminación naturalista (realismo médico contemporáneo).

Mismo motor, escenas, cámaras y mecanismos que el resto de cine3d: sólo cambia el sombreado del fragmento y la
posproducción. Se activa con un look que declare `naturalista: True` (p. ej. «naturalista»).
  · albedo por material (rampas del look, tono medio en espacio lineal) y textura histológica 3D opcional;
  · sol suave con sombras blandas, cielo hemisférico frío, rebote cálido, oclusión ambiental;
  · transluminación (SSS) estimada por espesor según la luz, Fresnel y brillo húmedo tenue;
  · translucidez de una capa para los materiales declarados translúcidos (amnios, endotelio…);
  · HDR → profundidad de campo, floración contenida, ACES, gradación neutra, viñeta y grano.
Sin cuantización, sin contornos, sin píxel.
"""
from __future__ import annotations

import cv2
import numpy as np

NAT_FRAG = r"""#version 330
in vec2 uv; out vec4 frag;
uniform vec2 uRes; uniform vec3 uEye; uniform vec3 uTarget; uniform float uFov; uniform float uRoll; uniform vec3 uUp;
uniform vec3 uKey; uniform float uFar; uniform float uDetail; uniform float uFog;
uniform vec4 uCut; uniform float uCutOn;
uniform float uTrans[NMAT]; uniform float uWrap[NMAT]; uniform float uEmit[NMAT];
uniform vec3 uAlb[NMAT]; uniform float uSSS[NMAT]; uniform float uHist[NMAT];
SCENE
vec2 map(vec3 p, bool inclT){ vec2 r = mapS(p, inclT);
  if(uCutOn>0.5){ float c = dot(p,uCut.xyz)-uCut.w; if(c>r.x) r = vec2(c, r.y); } return r; }
vec3 nrm(vec3 p, bool inclT, float e){ vec2 k=vec2(1.0,-1.0)*e;
  return normalize(k.xyy*map(p+k.xyy,inclT).x + k.yyx*map(p+k.yyx,inclT).x + k.yxy*map(p+k.yxy,inclT).x + k.xxx*map(p+k.xxx,inclT).x); }
vec2 march(vec3 ro, vec3 rd, bool inclT, float tmin){ float t=tmin; float m=-1.0;
  for(int i=0;i<STEPS;i++){ vec3 p=ro+rd*t; vec2 h=map(p,inclT); if(abs(h.x)<0.0006*t){ m=h.y; break; }
    t+=h.x*0.9; if(t>uFar) break; } return vec2(t, m); }
float softsh(vec3 ro, vec3 rd, float s){ float res=1.0; float t=0.02*s;
  for(int i=0;i<32;i++){ float h=map(ro+rd*t,true).x; res=min(res, 6.0*h/t); t+=clamp(h,0.01*s,0.25*s); if(res<0.01||t>12.0*s) break; }
  return clamp(res,0.0,1.0); }
float ao(vec3 p, vec3 n, float s){ float o=0.0; float w=1.0; for(int i=1;i<=5;i++){ float h=s*float(i); o+=w*(h-map(p+n*h,true).x); w*=0.65; }
  return clamp(1.0-o*1.1/s,0.0,1.0); }
vec2 vor3(vec3 p){ vec3 i=floor(p), f=fract(p); float d1=8.0, d2=8.0;
  for(int z=-1;z<=1;z++) for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec3 g=vec3(x,y,z);
    vec3 o=vec3(hash13(i+g), hash13(i+g+17.3), hash13(i+g+41.9))*0.8+0.1; float d=length(g+o-f);
    if(d<d1){ d2=d1; d1=d; } else if(d<d2) d2=d; }
  return vec2(d1,d2); }
float hist(vec3 p, int m){ float s=uHist[m]; if(s<=0.0) return 0.0; vec2 v=vor3(p/s);
  float nuc=1.0-smoothstep(0.22,0.32,v.x+0.06*(vnoise(p/s*3.0)-0.5)); float mem=1.0-smoothstep(0.0,0.08,v.y-v.x);
  return -0.45*nuc-0.14*mem+(vnoise(p/s*1.7)-0.5)*0.16; }
vec3 sky(vec3 rd){ return mix(vec3(0.010,0.013,0.020), vec3(0.030,0.040,0.060), clamp(rd.y*0.5+0.5,0.0,1.0)); }
vec3 shade(vec3 p, vec3 n, vec3 rd, int m, float dist){
  float s=0.01*dist+0.02; vec3 L=normalize(uKey);
  if(uSSS[m]>0.05){ float k=0.8/s; vec3 g=vec3(vnoise(p*k),vnoise(p*k+19.1),vnoise(p*k+37.7))-0.5;
    vec3 g2=vec3(vnoise(p*k*3.1+5.0),vnoise(p*k*3.1+11.0),vnoise(p*k*3.1+23.0))-0.5; n=normalize(n+g*0.28+g2*0.12); }
  vec3 alb=uAlb[m]*(1.0+hist(p,m))*(0.92+0.16*fbm3(p*uDetail*1.7));
  float w=uSSS[m]; float nl=dot(n,L);
  float dif=clamp((nl+w*0.6)/(1.0+w*0.6),0.0,1.0);
  float sh= nl>-0.3 ? softsh(p+n*s*0.6, L, s*4.0) : 0.0;
  float a=ao(p,n,s*1.6);
  vec3 sun=vec3(1.0,0.94,0.86)*2.6, skc=vec3(0.30,0.38,0.52), bnc=vec3(0.32,0.20,0.16);
  vec3 col=alb*(sun*dif*sh + skc*(0.55+0.45*n.y)*a*0.9 + bnc*(0.5-0.5*n.y)*a*0.5);
  // transluminación: espesor hacia la luz
  float th=max(-map(p-L*s*6.0,true).x,0.0)/(s*6.0); float tr=exp(-th*3.0)*w;
  col+=alb*vec3(1.0,0.45,0.32)*sun*tr*0.55*(0.4+0.6*sh);
  float fres=pow(1.0-max(dot(n,-rd),0.0),4.0);
  vec3 h=normalize(L-rd); col+=sun*pow(max(dot(n,h),0.0),48.0)*0.06*(0.3+w)*sh + skc*fres*0.25*a;
  col+=alb*uEmit[m]*0.6;
  return col; }
void main(){
  vec2 q=(uv*uRes-0.5*uRes)/(0.5*uRes.y);
  vec3 fw=normalize(uTarget-uEye); vec3 r0=normalize(cross(fw,normalize(uUp))); vec3 u0=cross(r0,fw);
  vec3 rt=cos(uRoll)*r0+sin(uRoll)*u0; vec3 u2=cos(uRoll)*u0-sin(uRoll)*r0;
  vec3 rd=normalize(q.x*rt + q.y*u2 + fw/tan(radians(uFov)*0.5));
  vec2 h=march(uEye, rd, true, 0.05); float t=h.x; vec3 col;
  if(h.y<0.0){ col=sky(rd); t=uFar; }
  else {
    int m=int(h.y+0.5); vec3 p=uEye+rd*t; vec3 n=nrm(p,true,0.0005*t+0.002); col=shade(p,n,rd,m,t);
    float tr=uTrans[m];
    if(tr>0.0){ vec2 h2=march(uEye, rd, false, t); vec3 b=sky(rd);
      if(h2.y>=0.0){ int m2=int(h2.y+0.5); vec3 p2=uEye+rd*h2.x; b=shade(p2,nrm(p2,false,0.0005*h2.x+0.002),rd,m2,h2.x); }
      float fr=pow(1.0-max(dot(n,-rd),0.0),2.0); float al=clamp((1.0-tr)+tr*fr*1.1,0.0,1.0);
      col=mix(b*mix(vec3(1.0),uAlb[m]*2.0,0.35), col, al); if(al<0.5 && h2.y>=0.0) t=h2.x; }
    col=mix(col, sky(rd), 1.0-exp(-t*uFog));
  }
  frag=vec4(col, t);
}
"""


def albedos(names, lut, levels):
    """Albedo lineal por material: tono a ~70 % de la rampa del look."""
    out = []
    for i in range(len(names)):
        n = int(levels[i]); c = lut[i, min(n - 1, int(round((n - 1) * 0.55)))].astype(np.float32) / 255.0
        g = c.mean(); c = g + (c - g) * 0.8
        out.append(tuple((c ** 2.2).tolist()))
    return out


def post(raw, focus, L, grain_seed=7):
    """HDR (rgb, profundidad) → sRGB 8 bits: profundidad de campo, floración, ACES, gradación, viñeta, grano."""
    rgb, dep = raw[..., :3].astype(np.float32), raw[..., 3]
    H, W = dep.shape
    if focus > 0 and L.get("dof"):  # desenfoque consciente de la profundidad: el fondo no se contamina con el sujeto
        coc = np.clip((dep - focus * 1.1) / np.maximum(dep, 1e-3) * L["dof"] * 1.6, 0, 1)
        w = (coc > 0.02).astype(np.float32)[..., None]; out = rgb.copy()
        for sg, lo in ((W / 400, 0.0), (W / 160, 0.33), (W / 70, 0.66)):
            b = cv2.GaussianBlur(rgb * w, (0, 0), sg) / np.maximum(cv2.GaussianBlur(w, (0, 0), sg).reshape(w.shape), 1e-4)
            k = np.clip((coc - lo) / 0.34, 0, 1)[..., None] * w; out = out * (1 - k) + b * k
        rgb = out
    hi = np.clip(rgb - 1.6, 0, None); rgb = rgb + cv2.GaussianBlur(hi, (0, 0), W / 70) * L.get("bloom", 0.15)
    x = rgb * L.get("exposure", 1.0); a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    col = np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1) ** (1 / 2.2)
    yy, xx = np.mgrid[0:H, 0:W]; r = np.hypot(xx / W - 0.5, (yy / H - 0.5) * H / W * 0.6) * 2
    col *= (1 - L.get("vignette", 0.25) * np.clip(r - 0.5, 0, 1) ** 1.5)[..., None]
    g = np.random.default_rng(grain_seed).normal(0, 1, (H, W)).astype(np.float32)
    return np.clip(col * 255 + g[..., None] * L.get("grain", 1.6) + 0.5, 0, 255).astype(np.uint8)
