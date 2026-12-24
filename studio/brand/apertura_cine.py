"""BySP Studios · apertura académica cinematográfica (plantilla permanente).

Sombreador dedicado (GLSL, OpenGL por software o GPU) que reutiliza la geometría del motor cine3d:
  · universo biológico de la asignatura (embriología: tejido de células apiñadas, células libres, embrión CS16 del
    motor dentro de un saco translúcido);
  · título serif tridimensional extruido desde un campo de distancias de la tipografía corporativa (Cormorant
    Garamond), biselado y con material metálico dorado;
  · luces puntuales cálidas con dispersión volumétrica analítica, relleno azul marino, transluminación (SSS) de los
    tejidos, oclusión ambiental;
  · posproducción en HDR: profundidad de campo por profundidad, floración, motas en suspensión con paralaje real,
    mapeo tonal ACES, gradación, viñeta y grano.
La jerarquía académica (asignatura · capítulo · episodio) es un parámetro; cada asignatura puede declarar su universo
(UNIVERSOS) sin tocar el lenguaje tipográfico. El embrión es una referencia artística de la escena: no se rotula.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


ASSETS = Path(__file__).resolve().parent / "assets"
SERIF = ASSETS / "CormorantGaramond-SemiBold.ttf"

# rectángulo de composición del texto en el plano z=0 (unidades de escena)
TX_LO, TX_HI = (-13.0, -14.0), (13.0, 5.0)
TX_PX = 64.0  # píxeles de textura por unidad

UNIVERSOS = {
    "embriologia": {"tejido": [0.40, 0.09, 0.10], "celula": [0.40, 0.13, 0.30], "embrion": [0.42, 0.13, 0.11],
                    "acento": [1.0, 0.62, 0.26], "frio": [0.16, 0.28, 0.70], "embrion_visible": 1.0},
}


# ------------------------------------------------------------------ texto → campo de distancias (3 canales)
def _sdf(mask, px):
    m = (mask > 127).astype(np.uint8)
    din = cv2.distanceTransform(m, cv2.DIST_L2, 5); dout = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)
    return cv2.GaussianBlur(((dout - din) / px).astype(np.float32), (0, 0), 1.6)


def text_field(j):
    """Composición tipográfica (jerarquía académica) → textura RGB float: título, capítulo, episodio (SDF en unidades)."""
    Wt = int((TX_HI[0] - TX_LO[0]) * TX_PX); Ht = int((TX_HI[1] - TX_LO[1]) * TX_PX)
    def Y(y): return (TX_HI[1] - y) * TX_PX
    def X(x): return (x - TX_LO[0]) * TX_PX
    def font(h): return ImageFont.truetype(str(SERIF), int(h * TX_PX))
    def layer(): im = Image.new("L", (Wt, Ht), 0); return im, ImageDraw.Draw(im)
    def centered(d, s, f, y, track=0.0):
        widths = [f.getlength(c, features=["lnum"]) for c in s]; tw = sum(widths) + track * TX_PX * (len(s) - 1)
        x = X(0) - tw / 2; bb = f.getbbox("H"); yy = Y(y) - (bb[1] + bb[3]) / 2
        for c, w in zip(s, widths): d.text((x, yy), c, font=f, fill=255, features=["lnum"]); x += w + track * TX_PX
        return tw / TX_PX
    t, dt = layer(); s = j["asignatura"]
    f = font(5.6)
    while f.getlength(s) / TX_PX > 23.5: f = font(f.size / TX_PX * 0.97)
    centered(dt, s, f, 0.0)
    c, dc = layer(); cap = f"CAPÍTULO {int(j['capitulo']['n']):02d}"
    w = centered(dc, cap, font(1.05), -3.6, 0.42)
    for sg in (-1, 1):  # filetes a ambos lados
        x0 = sg * (w / 2 + 0.7); x1 = sg * (w / 2 + 3.1); y = Y(-3.6)
        dc.rectangle([X(min(x0, x1)), y - 0.045 * TX_PX, X(max(x0, x1)), y + 0.045 * TX_PX], fill=255)
    f2 = font(2.05); s2 = j["capitulo"]["titulo"]
    while f2.getlength(s2) / TX_PX > 22: f2 = font(f2.size / TX_PX * 0.97)
    centered(dc, s2, f2, -5.75)
    e, de = layer(); ep = f"EPISODIO {int(j['episodio']['n']):02d}"
    w = centered(de, ep, font(1.05), -8.85, 0.42); y0, y1 = Y(-8.85) - 0.95 * TX_PX, Y(-8.85) + 0.95 * TX_PX
    x0, x1 = X(-w / 2 - 1.2), X(w / 2 + 1.2); lw = 0.07 * TX_PX
    de.rectangle([x0, y0, x1, y1], fill=255); de.rectangle([x0 + lw, y0 + lw, x1 - lw, y1 - lw], fill=0)
    centered(de, ep, font(1.05), -8.85, 0.42)
    centered(de, j["episodio"]["titulo"], font(3.3), -11.9)
    tex = np.stack([_sdf(np.asarray(a), TX_PX) for a in (t, c, e)], -1)
    return np.clip(tex, -2.0, 4.0)[::-1].copy()  # origen GL abajo


# ------------------------------------------------------------------ sombreador
FRAG = r"""#version 330
in vec2 uv; out vec4 frag;
uniform vec2 uRes; uniform vec3 uEye; uniform vec3 uTgt; uniform float uFov;
uniform vec3 uKeyP; uniform float uKeyI; uniform vec3 uSwP; uniform float uSwI; uniform float uRevC; uniform float uRevE;
uniform float uTitleI; uniform sampler2D uTxt; uniform vec2 uTxLo; uniform vec2 uTxHi;
uniform vec3 uEmbC; uniform float uEmbS; uniform float uEmbOn;
uniform vec3 cTej; uniform vec3 cCel; uniform vec3 cEmb; uniform vec3 cAcc; uniform vec3 cCold;
EMBRYO
float smin(float a, float b, float k){ float h=clamp(0.5+0.5*(b-a)/k,0.0,1.0); return mix(b,a,h)-k*h*(1.0-h); }
vec3 hash33(vec3 p){ p=fract(p*vec3(0.1031,0.1030,0.0973)); p+=dot(p,p.yxz+33.33); return fract((p.xxy+p.yxx)*p.zyx); }
// ---------- tejido: lecho de células apiñadas
float tissue(vec3 p){
  float base=-18.5+1.8*(vnoise(vec3(p.xz*0.045,1.7))-0.5)*2.0+0.03*max(p.z,0.0);
  if(p.y-base>5.5) return p.y-base-4.5;
  vec2 g=floor(p.xz/3.6); float d=p.y-base+0.8;
  for(int i=-1;i<=1;i++) for(int k=-1;k<=1;k++){ vec2 c=g+vec2(i,k); vec3 h=hash33(vec3(c,3.1));
    vec2 cc=(c+0.25+0.5*h.xy)*3.6; float r=1.6+1.0*h.z;
    vec3 q=p-vec3(cc.x, base+0.4*r, cc.y);
    d=smin(d, length(q*vec3(1.0,1.25,1.0))/1.12-r, 0.9); }
  d+=(fbm3(p*1.3)-0.5)*0.35+(vnoise(p*4.5)-0.5)*0.08;
  return d; }
// ---------- células libres (mórulas / CGP esquemáticas): repetición de dominio con exclusión del corredor de cámara
float cells(vec3 p, out float id){
  float S=13.0; vec3 c=floor(p/S); vec3 h=hash33(c+0.37); id=h.x;
  vec3 b=abs(p-(c+0.5)*S)-0.5*S; float cellb=-max(b.x,max(b.y,b.z))+0.3; // distancia al borde de la celda
  if(h.x>0.42) return max(cellb,0.6);
  vec3 cc=(c+0.5)*S+(h-0.5)*5.0+vec3(sin(uTime*0.3+h.y*6.0),cos(uTime*0.25+h.z*6.0),0.0)*0.5;
  if(cc.z>-14.0 && length((cc.xy-vec2(0.0,-1.0))/vec2(13.0,17.0))<1.0) return max(cellb,0.6);
  if(cc.y<-14.0) return max(cellb,0.6);
  float r=1.1+1.6*h.y; vec3 q=p-cc;
  float d=length(q)-r;
  if(d<0.6*r){ d-= r*0.09*(vnoise(q/r*3.2+h*9.0)); d+=(vnoise(q/r*9.0)-0.5)*0.03*r; }
  return min(d, max(cellb,0.2)); }
// ---------- texto 3D extruido
float slab(float d2, float z, float hz, float bev){ vec2 w=vec2(d2+bev, abs(z)-hz+bev); return min(max(w.x,w.y),0.0)+length(max(w,0.0))-bev; }
float text(vec3 p, out float which){
  which=0.0; vec2 lo=uTxLo, hi=uTxHi; vec2 e=max(max(lo-p.xy, p.xy-hi),0.0);
  float bz=abs(p.z)-0.6; if(length(e)>0.0 || bz>0.0) return max(length(e),bz)+0.3;
  vec3 s=texture(uTxt,(p.xy-lo)/(hi-lo)).rgb;
  float d=slab(s.r, p.z, 0.45, 0.2);
  if(uRevC>0.01){ float dc=slab(s.g+(1.0-uRevC)*0.5, p.z-(1.0-uRevC)*0.6, 0.09, 0.04); if(dc<d){ d=dc; which=1.0; } }
  if(uRevE>0.01){ float de=slab(s.b+(1.0-uRevE)*0.5, p.z-(1.0-uRevE)*0.6, 0.09, 0.04); if(de<d){ d=de; which=2.0; } }
  return d; }
float embryo(vec3 p){
  if(uEmbOn<0.5) return 1e5; vec3 q=p-uEmbC; float L=length(q); if(L>7.5) return L-6.8;
  float a=-0.35; q=vec3(cos(a)*q.x-sin(a)*q.z, q.y, sin(a)*q.x+cos(a)*q.z);
  return mapS(q/uEmbS+vec3(3.0,2.5,0.0), true).x*uEmbS*0.9; }
vec2 map(vec3 p){
  float id; vec2 r=vec2(tissue(p),1.0);
  float c=cells(p,id); if(c<r.x) r=vec2(c,2.0);
  float w; float t=text(p,w); if(t<r.x) r=vec2(t,3.0+w*0.1);
  float e=embryo(p); if(e<r.x) r=vec2(e,4.0);
  return r; }
vec3 nrm(vec3 p, float e){ vec2 k=vec2(1.0,-1.0)*e;
  return normalize(k.xyy*map(p+k.xyy).x+k.yyx*map(p+k.yyx).x+k.yxy*map(p+k.yxy).x+k.xxx*map(p+k.xxx).x); }
float ao(vec3 p, vec3 n){ float o=0.0, w=1.0; for(int i=1;i<=4;i++){ float h=0.35*float(i); o+=w*(h-map(p+n*h).x); w*=0.55; } return clamp(1.0-o*0.6,0.0,1.0); }
vec3 env(vec3 r){ vec3 c=mix(vec3(0.002,0.005,0.018), vec3(0.008,0.018,0.06), clamp(r.y*0.5+0.5,0.0,1.0));
  c+=cAcc*1.4*smoothstep(0.035,0.0,abs(r.y-0.32))+vec3(1.0,0.9,0.75)*0.9*smoothstep(0.02,0.0,abs(r.y+0.12))*smoothstep(0.9,0.2,abs(r.x));
  c+=cCold*0.35*smoothstep(0.05,0.0,abs(r.x+0.55));
  c+=cAcc*pow(max(dot(r,normalize(uKeyP-uTgt)),0.0),6.0)*0.9; c+=cAcc*0.25*pow(1.0-abs(r.y),8.0); return c; }
vec3 plight(vec3 p, vec3 n, vec3 rd, vec3 lp, vec3 lc, float spec, float rough, out vec3 sp){
  vec3 l=lp-p; float d2=dot(l,l); l*=inversesqrt(d2); float at=1.0/(1.0+d2*0.012);
  float df=clamp((dot(n,l)+0.35)/1.35,0.0,1.0); vec3 hv=normalize(l-rd);
  sp=lc*at*pow(max(dot(n,hv),0.0),rough)*spec; return lc*at*df; }
float trans(vec3 p, vec3 l, float k){ float d=-map(p-l*0.9).x; return exp(-max(d,0.0)*k); }
vec3 shade(vec3 p, vec3 n, vec3 rd, float m, float t){
  vec3 K=cAcc*uKeyI*18.0, Sw=vec3(1.0,0.82,0.6)*uSwI*30.0, E=cAcc*vec3(1.0,0.8,0.7)*1.6*uEmbOn;
  vec3 Ep=uEmbC+vec3(0.0,-1.0,-2.5);
  if(m<2.5||m>3.5){ float k=m>3.5?2.2:0.9; vec3 g=vec3(vnoise(p*k),vnoise(p*k+19.1),vnoise(p*k+37.7))-0.5;
    vec3 g2=vec3(vnoise(p*k*3.3+5.0),vnoise(p*k*3.3+11.0),vnoise(p*k*3.3+23.0))-0.5; n=normalize(n+g*0.35+g2*0.15); }
  float fres=pow(1.0-max(dot(n,-rd),0.0),3.0); vec3 col; vec3 s1,s2,s3;
  if(m>2.5 && m<3.5){ // oro
    vec3 F0=vec3(0.92,0.62,0.30); if(m>3.05) F0=vec3(0.95,0.74,0.48);
    vec3 r=reflect(rd,n); vec3 F=F0+(1.0-F0)*fres;
    vec3 dk=plight(p,n,rd,uKeyP,K,1.0,140.0,s1); vec3 ds=plight(p,n,rd,uSwP,Sw,1.0,220.0,s2); vec3 s4; plight(p,n,rd,uSwP,Sw,0.25,18.0,s4); s2+=s4;
    col=F*(env(r)*(0.5+uTitleI*2.2)+s1*3.0+s2*4.0)+F0*(dk+ds)*0.18;
    col*=0.25+0.75*ao(p,n); col*=0.75+0.25*smoothstep(-0.2,0.6,n.z);
  } else {
    vec3 alb= m<1.5? cTej : (m<2.5? cCel : cEmb);
    vec3 dk=plight(p,n,rd,uKeyP,K,0.35,40.0,s1); vec3 ds=plight(p,n,rd,uSwP,Sw,0.3,40.0,s2); vec3 de=plight(p,n,rd,Ep,E,0.3,40.0,s3);
    float a=ao(p,n);
    col=alb*(dk+ds+de+vec3(0.025,0.035,0.08))*a + (s1+s2+s3)*0.6;
    float tk=trans(p,normalize(uKeyP-p),1.6); float te=trans(p,normalize(Ep-p),1.6);
    float atk=1.0/(1.0+dot(uKeyP-p,uKeyP-p)*0.012), ate=1.0/(1.0+dot(Ep-p,Ep-p)*0.012);
    vec3 sss=vec3(1.0,0.36,0.14)*(K*atk*tk+E*ate*te)*(m>3.5?0.28:0.4);
    col+=alb*sss*(m<1.5?0.8:1.4)+sss*(m<1.5?0.05:0.12);
    col+=cCold*fres*(m<1.5?0.35:0.9)*(0.4+0.6*a);
    if(m>3.5) col+=vec3(1.0,0.5,0.4)*fres*0.18;
  }
  return col; }
vec2 march(vec3 ro, vec3 rd){ float t=0.05; float m=-1.0;
  for(int i=0;i<280;i++){ vec2 h=map(ro+rd*t); if(abs(h.x)<min(0.0012*t,0.08)){ m=h.y; break; } t+= h.x>0.0 ? max(h.x*0.8,0.0006*t) : h.x*0.9; if(t>320.0) break; }
  return vec2(t,m); }
float scat(vec3 o, vec3 rd, float t, vec3 c){ vec3 oc=c-o; float b=dot(oc,rd); float h=max(length(oc-rd*b),0.25);
  return (atan((t-b)/h)-atan(-b/h))/h; }
vec2 ellip(vec3 ro, vec3 rd, vec3 c, vec3 r){ vec3 oc=(ro-c)/r, d=rd/r; float A=dot(d,d), B=dot(oc,d), C=dot(oc,oc)-1.0;
  float D=B*B-A*C; if(D<0.0) return vec2(-1.0); D=sqrt(D); return vec2((-B-D)/A,(-B+D)/A); }
void main(){
  vec2 q=(uv*uRes-0.5*uRes)/(0.5*uRes.y);
  vec3 fw=normalize(uTgt-uEye); vec3 rt=normalize(cross(fw,vec3(0.0,1.0,0.0))); vec3 up=cross(rt,fw);
  vec3 rd=normalize(q.x*rt+q.y*up+fw/tan(radians(uFov)*0.5));
  vec2 h=march(uEye,rd); float t=h.x; vec3 col;
  if(h.y<0.0){ col=env(rd)*0.6; t=320.0; }
  else { vec3 p=uEye+rd*t; col=shade(p,nrm(p,(h.y>2.5&&h.y<3.5?0.035:0.0012*t)+0.002),rd,h.y,t); }
  // saco amniótico translúcido (analítico): borde de Fresnel y vasos dorados finos
  if(uEmbOn>0.5){ vec3 R=vec3(8.2,7.6,7.0); vec2 s=ellip(uEye,rd,uEmbC,R);
    for(int k=0;k<2;k++){ float ts=k==0?s.x:s.y; if(ts>0.0 && ts<t){ vec3 ps=uEye+rd*ts; vec3 ns=normalize((ps-uEmbC)/(R*R));
      float f=pow(1.0-abs(dot(ns,rd)),2.2); float v=1.0-smoothstep(0.0,0.035,abs(fbm3(ps*0.55)-0.5));
      col=col*(k==0?0.86:0.93)+cCold*f*0.5+cAcc*(f*0.25+v*0.22)*(k==0?1.0:0.5)*(0.4+0.6*uEmbOn); } } }
  // niebla y dispersión volumétrica (luces puntuales, integral analítica)
  float fo=1.0-exp(-t*0.006); col=mix(col, vec3(0.003,0.008,0.03), fo);
  col+=cAcc*uKeyI*scat(uEye,rd,t,uKeyP)*0.13 + vec3(1.0,0.8,0.6)*uSwI*scat(uEye,rd,t,uSwP)*0.07
      + cAcc*uEmbOn*scat(uEye,rd,t,uEmbC)*0.05;
  frag=vec4(col, t);
}
"""


def _ease(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def _ramp(t, a, b):
    return _ease((t - a) / (b - a))


def _catmull(keys, t):
    ts = [k[0] for k in keys]; i = max(0, min(len(keys) - 2, int(np.searchsorted(ts, t, "right")) - 1))
    t0, t1 = ts[i], ts[i + 1]; u = _ease((t - t0) / (t1 - t0)) if t1 > t0 else 0.0
    P = [np.array(keys[max(0, min(len(keys) - 1, j))][1], float) for j in (i - 1, i, i + 1, i + 2)]
    return 0.5 * ((2 * P[1]) + (-P[0] + P[2]) * u + (2 * P[0] - 5 * P[1] + 4 * P[2] - P[3]) * u ** 2 + (-P[0] + 3 * P[1] - 3 * P[2] + P[3]) * u ** 3)


# guion de cámara y luz (s): viaje entre células → la luz barre el título → retroceso → capítulo y episodio → embrión
EYE = [(0.0, (7, -8, 120)), (3.2, (-2, -4, 58)), (5.2, (-7.5, 0.6, 13)), (7.0, (2.5, 0.4, 15)), (9.6, (0, -2, 64)),
       (11.2, (0, -1.5, 62)), (13.0, (0.5, 10.5, 26))]
TGT = [(0.0, (3, -10, 60)), (3.2, (-4, -2, 18)), (5.2, (-6, 0.2, 0)), (7.0, (3, 0.2, 0)), (9.6, (0, -2.5, 0)),
       (11.2, (0, -2.0, 0)), (13.0, (0.5, 12.0, -12))]
DUR = 13.0


def state(t):
    eye = _catmull(EYE, t); tgt = _catmull(TGT, t)
    sx = -15 + 30 * _ramp(t, 3.8, 7.6) - 15 * _ramp(t, 7.6, 9.8)  # barrido de izquierda a derecha y vuelta al centro
    sz = 5.5 + 5.0 * _ramp(t, 7.6, 9.8)
    return dict(eye=eye, tgt=tgt, fov=38.0, sw=(sx, 1.6 + 1.4 * _ramp(t, 7.6, 9.8), sz), swi=0.12 + 1.0 * _ramp(t, 3.6, 4.6) * (1 - 0.25 * _ramp(t, 8.5, 10.5)),
                key=(0.0, -2.0, -2.6), keyi=0.25 + 0.95 * _ramp(t, 6.8, 9.4), title=0.15 + 0.85 * _ramp(t, 5.0, 9.0),
                revc=_ramp(t, 8.4, 9.6), reve=_ramp(t, 9.3, 10.6))


class Apertura:
    def __init__(self, jerarquia, universo="embriologia", W=1080, H=1920):
        from studio.cine3d.renderer import context, VERT
        from studio.cine3d.sdf import compile_scene_ex
        from studio.cine3d.library import compose
        self.W, self.H = W, H; U = UNIVERSOS[universo]
        emb = compose({"entities": [{"id": "e", "type": "embryo_cs16", "params": {"version": "1.2"}}]})[0]
        code = compile_scene_ex(emb, [])[0]
        ctx = context(); self.ctx = ctx
        self.prog = ctx.program(vertex_shader=VERT, fragment_shader=FRAG.replace("EMBRYO", code))
        vbo = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
        self.vao = ctx.vertex_array(self.prog, [(vbo, "2f", "in_pos")])
        self.fbo = ctx.framebuffer(color_attachments=[ctx.texture((W, H), 4, dtype="f4")])
        tx = text_field(jerarquia); self.tex = ctx.texture((tx.shape[1], tx.shape[0]), 3, tx.tobytes(), dtype="f4")
        self.tex.filter = (0x2601, 0x2601)
        P = self.prog
        def put(k, v):
            if k in P: P[k].value = v
        self.put = put
        put("uRes", (float(W), float(H))); put("uTxLo", TX_LO); put("uTxHi", TX_HI); put("uTxt", 0)
        put("uEmbC", (0.0, 11.8, -11.0)); put("uEmbS", 0.36); put("uEmbOn", float(U["embrion_visible"]))
        for k, n in (("cTej", "tejido"), ("cCel", "celula"), ("cEmb", "embrion"), ("cAcc", "acento"), ("cCold", "frio")):
            put(k, tuple(U[n]))
        rng = np.random.default_rng(11)  # motas en suspensión (paralaje real: posiciones 3D fijas)
        self.dust = rng.uniform([-40, -24, -40], [40, 30, 130], (900, 3)); self.dust_b = rng.uniform(0.2, 1.0, 900)

    def raw(self, t):
        s = state(t); put = self.put
        put("uEye", tuple(map(float, s["eye"]))); put("uTgt", tuple(map(float, s["tgt"]))); put("uFov", s["fov"])
        put("uTime", float(t)); put("uKeyP", s["key"]); put("uKeyI", s["keyi"]); put("uSwP", tuple(map(float, s["sw"])))
        put("uSwI", s["swi"]); put("uRevC", s["revc"]); put("uRevE", s["reve"]); put("uTitleI", s["title"])
        self.tex.use(0); self.fbo.use(); self.vao.render(mode=0x0005)
        a = np.frombuffer(self.fbo.read(components=4, dtype="f4"), np.float32).reshape(self.H, self.W, 4)[::-1]
        return a[..., :3].copy(), a[..., 3].copy(), s

    def _project(self, P, s):
        eye, tgt = s["eye"], s["tgt"]; fw = (tgt - eye) / np.linalg.norm(tgt - eye)
        rt = np.cross(fw, [0, 1, 0]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw)
        d = P - eye; z = d @ fw; f = 1 / math.tan(math.radians(s["fov"]) / 2)
        x = (d @ rt) / z * f; y = (d @ up) / z * f
        return self.W / 2 + x * self.H / 2, self.H / 2 - y * self.H / 2, z

    def frame(self, t):
        rgb, dep, s = self.raw(t); W, H = self.W, self.H
        # motas: puntos 3D proyectados, tamaño según desenfoque
        focus = float(np.linalg.norm(s["tgt"] - s["eye"]))
        px, py, z = self._project(self.dust, s); ok = (z > 1) & (px > -20) & (px < W + 20) & (py > -20) & (py < H + 20)
        acc = np.zeros((H, W), np.float32)
        for x, y, zz, b in zip(px[ok], py[ok], z[ok], self.dust_b[ok]):
            if 0 <= int(y) < H and 0 <= int(x) < W and dep[int(y), int(x)] < zz: continue  # ocluida
            coc = min(30.0, 1.2 + abs(zz - focus) / zz * 22.0); r = int(coc * 2.5) + 2
            x0, x1, y0, y1 = max(0, int(x) - r), min(W, int(x) + r + 1), max(0, int(y) - r), min(H, int(y) + r + 1)
            if x0 >= x1 or y0 >= y1: continue
            yy, xx = np.mgrid[y0:y1, x0:x1]; g = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * coc * coc))
            acc[y0:y1, x0:x1] += g * b * 0.9 / (coc ** 1.2) * (1 - math.exp(-zz / 25))
        rgb += acc[..., None] * np.array([1.0, 0.7, 0.4], np.float32)
        # profundidad de campo (círculo de confusión por píxel → mezcla de versiones desenfocadas)
        coc = np.clip(np.abs(dep - focus) / np.maximum(dep, 1e-3) * 1.6, 0, 1)
        sig = [0, W / 400, W / 150, W / 60]; lv = [rgb] + [cv2.GaussianBlur(rgb, (0, 0), sg) for sg in sig[1:]]
        x = coc * 3; i0 = np.clip(np.floor(x).astype(int), 0, 2); f = (x - i0)[..., None]
        out = np.zeros_like(rgb)
        for k in range(3):
            m = (i0 == k)[..., None]; out += m * (lv[k] * (1 - f) + lv[k + 1] * f)
        rgb = out
        # floración
        hi = np.clip(rgb - 1.5, 0, None)
        rgb = rgb + cv2.GaussianBlur(hi, (0, 0), W / 90) * 0.35 + cv2.GaussianBlur(hi, (0, 0), W / 25) * 0.25
        # ACES + gradación + viñeta + grano
        a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14; x = rgb * 0.72
        col = np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)
        col = col + (1 - col) * np.array([0.004, 0.012, 0.040]) * (1 - col.mean(-1, keepdims=True))
        yy, xx = np.mgrid[0:H, 0:W]; r = np.hypot((xx / W - 0.5), (yy / H - 0.5) * H / W * 0.6) * 2
        col *= (1 - 0.6 * np.clip(r - 0.4, 0, 1) ** 1.4)[..., None]
        col = col ** (1 / 1.05)
        g = np.random.default_rng(int(t * 1000)).normal(0, 1, (H, W)).astype(np.float32)
        col = col * 255 + g[..., None] * 2.0
        return np.clip(col + 0.5, 0, 255).astype(np.uint8)
