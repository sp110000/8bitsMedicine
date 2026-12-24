"""BySP Studios · backend CINEMATIC: trazado de esferas SDF con sombreado físicamente basado (ModernGL/GLSL).

Diferencias con los looks de paleta de cine3d (que se conservan intactos):
  · materiales de data/materials/bio_pbr.json (albedo lineal, rugosidad, F0, subsuperficie, transmisión);
  · especular GGX + Smith + Fresnel de Schlick; difuso con conservación de energía;
  · subsuperficie: envoltura + transmisión por espesor (muestreo del SDF hacia el interior) con radio físico;
  · sombras suaves por SDF, oclusión ambiental, cielo hemisférico, relleno y contraluz;
  · medio participativo opcional (citosol, líquido amniótico) con dispersión hacia delante;
  · una capa de translucidez (membranas) como en cine3d;
  · salidas AOV: color HDR lineal, profundidad, material, oclusión, normal → microscopía y composición.
Escena = mismo árbol de nodos de cine3d + nodos V11 (studio/render/scenegen.py). Animación por uniformes
(sólidos rígidos, segmentos, instancias): el shader se compila una sola vez por escena.
"""
from __future__ import annotations

import math
import time

import numpy as np

from ..cine3d.looks import INDEX, NAMES
from ..cine3d.renderer import MULTI_INNER, SEE_THROUGH, VERT, context  # noqa: F401  (contexto GL compartido)
from . import materials as MAT
from .scenegen import MAX_RIG, MAX_SEG, compile_v11

FRAG = r"""#version 330
in vec2 uv;
layout(location=0) out vec4 oCol;
layout(location=1) out vec4 oAux;
layout(location=2) out vec4 oNrm;
uniform vec2 uRes; uniform vec3 uEye; uniform vec3 uTarget; uniform float uFov; uniform float uRoll; uniform vec3 uUp;
uniform vec2 uJit;
uniform vec3 uSun; uniform vec3 uSunCol; uniform vec3 uFill; uniform vec3 uFillCol; uniform vec3 uRim; uniform vec3 uRimCol;
uniform vec3 uSkyTop; uniform vec3 uSkyBot; uniform vec3 uBg;
uniform vec3 uFogCol; uniform float uFogDen; uniform float uFogG;
uniform float uEps; uniform float uFar; uniform float uFeat; uniform float uBump; uniform float uBumpF; uniform float uShadowK; uniform float uShadowFar; uniform float uShadowT; uniform float uNrmE; uniform float uShadowB; uniform float uShadowStep; uniform float uAOOn; uniform float uShOn; uniform float uOmega;
uniform vec4 uCut; uniform float uCutOn;
uniform float uPre; uniform float uCone; uniform float uUsePre; uniform vec2 uPreRes; uniform sampler2D uPreTex;
uniform vec3 uAlb[NMAT]; uniform vec4 uPBR[NMAT]; uniform vec3 uSSSC[NMAT]; uniform float uSSSR[NMAT]; uniform float uEmit[NMAT];
uniform float uTrans[NMAT];
float gShadowRay=0.0;   // 1 durante los rayos de sombra (geometría que no proyecta sombra: fibrillas finas y translúcidas)
SCENE
vec2 map(vec3 p, bool inclT){ vec2 r=mapS(p,inclT);
  if(uCutOn>0.5){ float c=dot(p,uCut.xyz)-uCut.w; if(c>r.x) r=vec2(c,r.y); } return r; }
vec3 nrm(vec3 p, bool inclT, float e){ vec2 k=vec2(1.0,-1.0)*e;
  return normalize(k.xyy*map(p+k.xyy,inclT).x+k.yyx*map(p+k.yyx,inclT).x+k.yxy*map(p+k.yxy,inclT).x+k.xxx*map(p+k.xxx,inclT).x); }
float gSteps=0.0;   // instrumentación: evaluaciones del SDF por píxel (AOV aux.w)
float gShE=1.0;     // visibilidad del sol en el último punto sombreado (luz de entrada a la célula volumétrica)
float gCheap=0.0;   // 1: sombreado sin sombra ni AO (fondo visto a través de un medio casi opaco)
vec2 march(vec3 ro, vec3 rd, bool inclT, float tmin){ float t=tmin; float m=-1.0;
  // trazado de esferas con sobre-relajación (Keinert et al. 2014): paso ω·d; si las esferas consecutivas no se solapan,
  // se retrocede y se sigue con ω = 1. uOmega = 1 → trazado clásico idéntico al anterior.
  float om=uOmega; float pr=0.0; float st=0.0;
  for(int i=0;i<STEPS;i++){ vec2 h=map(ro+rd*t,inclT); gSteps+=1.0; float r=abs(h.x);
    bool fail=om>1.0 && (r+pr)<st;
    if(fail){ st-=om*st; om=1.0; }
    else { if(r<uEps*t){ m=h.y; break; } st=h.x*0.9*om; }
    pr=r; t+=st; if(t>uFar) break; }
  return vec2(t,m); }
float softsh(vec3 ro, vec3 rd, float tmin, float tmax){ float res=1.0; float t=tmin; float ph=1e10; gShadowRay=1.0;
#ifdef HAS_DNA
  gShadowPass=1.0;
#endif
  for(int i=0;i<48;i++){ float h=map(ro+rd*t,uShadowT>0.5).x; if(h<1e-4 && t>uShadowB){ res=0.0; break; } float y=h*h/(2.0*ph); float d=sqrt(max(h*h-y*y,0.0));
    if(t>uShadowB) res=min(res, uShadowStep>0.0 ? uShadowK*h/t : uShadowK*d/max(1e-4,t-y)); ph=max(h,1e-4); t+=clamp(h,0.02*uFeat,uShadowStep>0.0?uShadowStep*uFeat+0.25*t:2.0*uFeat); if(res<0.003||t>tmax) break; }
#ifdef HAS_DNA
  gShadowPass=0.0;
#endif
  gShadowRay=0.0; res=clamp(res,0.0,1.0); return res*res*(3.0-2.0*res); }
float ao(vec3 p, vec3 n, float s){ float o=0.0; float w=1.0; for(int i=1;i<=5;i++){ float h=s*float(i); o+=w*(h-map(p+n*h,true).x); w*=0.7; }
  return clamp(1.0-o*0.6/s,0.25,1.0); }
float thick(vec3 p, vec3 n, float r){ float th=0.0; for(int i=1;i<=4;i++){ float h=r*float(i)*0.6; th+=max(-map(p-n*h,true).x,0.0); }
  return th/(r*1.2); }
float D_GGX(float NdH, float a){ float a2=a*a; float d=NdH*NdH*(a2-1.0)+1.0; return a2/(3.14159*d*d); }
float G_SmithS(float NdV, float NdL, float a){ float k=(a+1.0)*(a+1.0)/8.0; return NdV/(NdV*(1.0-k)+k)*NdL/(NdL*(1.0-k)+k); }
vec3 bumpN(vec3 p, vec3 n){ if(uBump<=0.0) return n; float e=0.3/uBumpF; vec3 q=p*uBumpF;
  float b0=fbm3(q); vec3 g=vec3(fbm3(q+vec3(e*uBumpF,0,0))-b0, fbm3(q+vec3(0,e*uBumpF,0))-b0, fbm3(q+vec3(0,0,e*uBumpF))-b0)/e;
  return normalize(n-uBump*(g-n*dot(g,n))); }
vec3 sky(vec3 d){ return mix(uSkyBot, uSkyTop, clamp(d.y*0.5+0.5,0.0,1.0)); }
vec3 shade(vec3 p, vec3 n, vec3 rd, int m, float t, out float aoOut){
  vec3 V=-rd; vec3 alb=uAlb[m]; float rough=max(uPBR[m].x,0.05); float a=rough*rough; vec3 F0=vec3(uPBR[m].y);
  float sss=uPBR[m].z; float s=uFeat*0.06+uEps*t*4.0;
  float oc=(uAOOn>0.5 && gCheap<0.5) ? ao(p,n,s*2.0) : 1.0; aoOut=oc;
  float NdV=max(dot(n,V),1e-3);
  vec3 col=vec3(0.0);
  // luz clave (sol/área lejana) con sombra suave
  vec3 L=normalize(uSun); float NdL=dot(n,L); vec3 H=normalize(L+V);
  vec3 ps=p+n*s; for(int i=0;i<2;i++){ float h0=map(ps,uShadowT>0.5).x; if(h0<s*0.5) ps+=n*(s*0.5-h0); }   // origen fuera de relieves vecinos
  float sh= uShOn<0.5 ? 1.0 : gCheap>0.5 ? 0.7 : (NdL>-0.4 ? softsh(ps, L, s*1.5, uShadowFar>0.0?uShadowFar:uFeat*60.0) : 0.0);
  gShE=sh;
  vec3 F=F0+(1.0-F0)*pow(1.0-max(dot(H,V),0.0),5.0);
  float w=sss*0.6; float dif=max((NdL+w)/(1.0+w),0.0)*(1.0-sss*0.35);
  vec3 spec= NdL>0.0 ? D_GGX(max(dot(n,H),0.0),a)*G_SmithS(NdV,NdL,a)*F/(4.0*NdV*max(NdL,1e-3)) : vec3(0.0);
  col+=(alb*(1.0-F)*dif/3.14159 + spec*max(NdL,0.0))*uSunCol*sh;
  // transmisión subsuperficial por espesor (luz que atraviesa zonas finas)
  if(sss>0.0){ float r=uSSSR[m]; float th=thick(p,n,r); vec3 tr=exp(-th*(1.0/max(uSSSC[m],vec3(0.02))));
    float back=pow(clamp(dot(V,-L)*0.5+0.5,0.0,1.0),2.0);
    col+=alb*uSSSC[m]*tr*uSunCol*sss*(0.25+0.75*back)*0.35*(0.35+0.65*sh); }
  // relleno y contraluz (sin sombra), cielo hemisférico, reflejo ambiental
  float fl=max(dot(n,normalize(uFill)),0.0); col+=alb*uFillCol*fl/3.14159*(0.6+0.4*oc);
  float rimF=pow(1.0-NdV,3.0); col+=uRimCol*rimF*max(dot(n,normalize(uRim))*0.5+0.5,0.0)*(0.3+0.7*oc)*(1.0-rough*0.5);
  vec3 amb=mix(uSkyBot,uSkyTop,n.y*0.5+0.5); col+=alb*amb*oc*(1.0-F0.x);
  vec3 Fa=F0+(max(vec3(1.0-rough),F0)-F0)*pow(1.0-NdV,5.0); col+=sky(reflect(rd,n))*Fa*oc*0.6;
  col+=alb*uEmit[m];
  return col; }
#ifdef HAS_CELLVOL
float cvHash(vec2 q){ return fract(sin(dot(q,vec2(12.9898,78.233)))*43758.5453); }
vec4 cellVolume(vec3 ro, vec3 rd, float t0, float tmax, float shE){
  // interior de la célula protagonista: medio participativo (núcleo, nucléolos, glucógeno, gotas lipídicas, mitocondrias)
  float t=t0+0.02; float tex=tmax;
  for(int i=0;i<48;i++){ float d=CV_BASE(ro+rd*t); if(d>0.0){ tex=t; break; } t+=max(-d,0.08); if(t>=tmax){ tex=tmax; break; } }
  tex=min(tex,tmax); float L=max(tex-t0,0.0); float dt=L/float(CV_N);
  vec3 Ls=normalize(uSun); float c=dot(rd,Ls);
  float ph=(1.0-0.36)/pow(1.0+0.36-1.2*c,1.5)/12.566+0.5*(1.0-0.04)/pow(1.0+0.04+0.4*c,1.5)/12.566;   // HG g=0,6 + lóbulo trasero
  vec3 amb=mix(uSkyBot,uSkyTop,0.6)+uFillCol*0.3;
  vec3 acc=vec3(0.0); float T=1.0; float jit=fract(52.9829189*fract(dot(gl_FragCoord.xy+vec2(5.588238,5.588238)*floor(mod(uTime*24.0,64.0)),vec2(0.06711056,0.00583715))));   // ruido de gradiente entrelazado
  for(int i=0;i<CV_N;i++){ vec3 p=ro+rd*(t0+dt*(float(i)+jit));
    float db=CV_BASE(p); if(db>0.0) continue;
    vec4 md=CV_MED(p); float s=md.x;
    float d2=max(-CV_BASE(p+Ls*(-db+0.4)),0.0);
    float tl=exp(-CV_LS*(-db+d2+0.4));                        // luz que llega por dentro de la célula (σ medio)
    { vec3 oc=p-uSeg[CV_NUC].xyz; float nr=uSeg[CV_NUC].w; float bq=dot(oc,Ls); float hq=bq*bq-dot(oc,oc)+nr*nr;
      if(hq>0.0){ float sq=sqrt(hq); tl*=exp(-CV_SN*max(-bq+sq-max(-bq-sq,0.0),0.0)); } }   // sombra del núcleo (analítica)
    vec3 Li=uSunCol*mix(1.0,shE,CV_SHX)*tl*ph*CV_GAIN+amb*CV_AMB;   // CV_SHX: parte de la sombra externa (tomada en la entrada) que llega al interior
    float a=1.0-exp(-s*dt);
    acc+=T*md.yzw*Li*a; T*=1.0-a; if(T<0.02) break; }
  return vec4(acc,T); }
#endif
#ifdef HAS_GEL
uniform vec4 uGel; uniform vec3 uGelCol;   // x σ base (µm⁻¹) · y contraste · z escala espacial (µm⁻¹) · w techo (y de la MB)
vec3 gelMedium(vec3 col, vec3 ro, vec3 rd, float t){
  // gel intersticial hidratado (ácido hialurónico/proteoglicanos): medio participativo HETEROGÉNEO bajo la membrana
  // basal; deriva lenta. Densidad óptica REALZADA (el gel real es casi transparente): convención declarada.
  float tm=min(t,GEL_MAX); float dt=tm/float(GEL_N);
  float jit=fract(52.9829189*fract(dot(gl_FragCoord.xy+vec2(5.588238)*floor(mod(uTime*24.0,64.0)),vec2(0.06711056,0.00583715))));
  vec3 Ls=normalize(uSun); float c=dot(rd,Ls); float g=uFogG; float hg=(1.0-g*g)/pow(1.0+g*g-2.0*g*c,1.5)/12.566;
  vec3 Lin=uGelCol*(mix(uSkyBot,uSkyTop,0.5)+uSunCol*hg*2.0);
  float T=1.0; vec3 acc=vec3(0.0);
  for(int i=0;i<GEL_N;i++){ vec3 p=ro+rd*(dt*(float(i)+jit));
    float mk=smoothstep(uGel.w+0.6,uGel.w-1.2,p.y);
    vec3 q=p*uGel.z+vec3(0.0,uTime*0.015,uTime*0.01);
    float n=vnoise(q)*0.62+vnoise(q*2.63+7.1)*0.38;
    float sg=uGel.x*mk*max(0.0,1.0+uGel.y*(n-0.5)*2.4);
    float a=1.0-exp(-sg*dt); acc+=T*Lin*a; T*=1.0-a; }
  float rest=max(t-tm,0.0); float tr=exp(-rest*uGel.x*0.6);           // más allá: gel medio uniforme
  return (col*tr+Lin*(1.0-tr))*T+acc; }
#endif
vec3 medium(vec3 col, vec3 rd, float t){
  if(uFogDen<=0.0) return col; float tr=exp(-t*uFogDen);
  float g=uFogG; float c=dot(rd,normalize(uSun)); float hg=(1.0-g*g)/pow(1.0+g*g-2.0*g*c,1.5)/12.566;
  vec3 ins=uFogCol*(mix(uSkyBot,uSkyTop,0.5)+uSunCol*hg*2.0);
  return col*tr+ins*(1.0-tr); }
void main(){
  vec2 q=((uv*uRes+uJit)-0.5*uRes)/(0.5*uRes.y);
  vec3 fw=normalize(uTarget-uEye); vec3 r0=normalize(cross(fw,normalize(uUp))); vec3 u0=cross(r0,fw);
  vec3 rt=cos(uRoll)*r0+sin(uRoll)*u0; vec3 u2=cos(uRoll)*u0-sin(uRoll)*r0;
  vec3 rd=normalize(q.x*rt+q.y*u2+fw/tan(radians(uFov)*0.5));
  if(uPre>0.5){                // prepaso «cone marching»: el cono de un píxel grueso; t = cota inferior del primer impacto
    float tc=uEps*10.0; for(int i=0;i<STEPS;i++){ float d=map(uEye+rd*tc,true).x; if(d<uCone*tc) break;
      tc+=(d-uCone*tc)*0.9; if(tc>uFar) break; }
    oCol=vec4(tc,0.0,0.0,0.0); oAux=vec4(0.0); oNrm=vec4(0.0); return; }
  float tmin=uEps*10.0;
  if(uUsePre>0.5){ ivec2 b=ivec2(floor(uv*uPreRes)); float mn=1e9;
    for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++) mn=min(mn, texelFetch(uPreTex, clamp(b+ivec2(i,j), ivec2(0), ivec2(uPreRes)-1), 0).r);
    tmin=max(tmin, mn*0.97); }
  vec2 h=march(uEye,rd,true,tmin); float t=h.x; vec3 col; float mat=-1.0; vec3 N=vec3(0.0); float oc=1.0; float hit=0.0;
  if(h.y<0.0){ col=uBg; t=uFar;
#ifdef HAS_GEL
    col=gelMedium(col,uEye,rd,GEL_MAX);
#endif
  }
  else {
    t+=map(uEye+rd*t,true).x; t+=map(uEye+rd*t,true).x;                       // refinado del impacto: sin bandas por convergencia
    int m=int(h.y+0.5); vec3 p=uEye+rd*t; vec3 n=nrm(p,true,max(max(uEps*t,uFeat*0.002),uNrmE)); n=bumpN(p,n);
    col=shade(p,n,rd,m,t,oc); mat=h.y; N=n; hit=1.0; float shP=gShE;
    float tr=uTrans[m];
    if(tr>0.0){ bool done=false; vec2 h2=vec2(0.0,-1.0); vec3 b=uBg; float o2;
#ifdef HAS_CELLVOL
      if(m==CV_MAT && CV_BASE(p)>0.03){ done=true; }      // microvellosidad (fuera del cuerpo): membrana opaca y fina
      else if(m==CV_MAT){ vec4 v=cellVolume(uEye,rd,t,t+60.0,shP);
        // lo que hay DETRÁS de la célula solo se traza si se ve (transmitancia > 2 %); con poca transmitancia se sombrea
        // sin sombra ni AO (aporta < 35 % del color): mismo aspecto, mucho menos coste en los píxeles del núcleo
        if(v.a>CV_TMIN){ h2=march(uEye,rd,false,t);
          if(h2.y>=0.0){ int m2=int(h2.y+0.5); vec3 p2=uEye+rd*h2.x; vec3 n2=bumpN(p2,nrm(p2,false,max(max(uEps*h2.x,uFeat*0.002),uNrmE)));
            gCheap=v.a<CV_CHEAP?1.0:0.0; b=medium(shade(p2,n2,rd,m2,h2.x,o2),rd,h2.x-t); gCheap=0.0; } }
        float fr=pow(1.0-max(dot(n,-rd),0.0),CV_FRP); float memb=clamp(CV_MEMB+(1.0-CV_MEMB)*fr,0.0,1.0);   // membrana: brillo húmedo + borde
        col=col*memb+(v.rgb+b*v.a)*(1.0-memb); done=true;
        if(v.a>0.7 && h2.y>=0.0){ t=h2.x; mat=h2.y; } }
#endif
      if(!done){ h2=march(uEye,rd,false,t);
        if(h2.y>=0.0){ int m2=int(h2.y+0.5); vec3 p2=uEye+rd*h2.x; vec3 n2=bumpN(p2,nrm(p2,false,max(max(uEps*h2.x,uFeat*0.002),uNrmE)));
          b=medium(shade(p2,n2,rd,m2,h2.x,o2),rd,h2.x-t); } }
      if(!done){
      float fr=pow(1.0-max(dot(n,-rd),0.0),2.0); float al=clamp((1.0-tr)+tr*fr*1.1,0.0,1.0);
      col=mix(b*mix(vec3(1.0),uAlb[m]*1.6,0.3), col, al);
      if(al<0.5 && h2.y>=0.0){ t=h2.x; mat=h2.y; } } }
#ifdef HAS_GEL
    col=gelMedium(col,uEye,rd,t);
#else
    col=medium(col,rd,t);
#endif
  }
  oCol=vec4(col,hit); oAux=vec4(t,mat,oc,gSteps); oNrm=vec4(N,0.0);
}
"""

ENV_DEFAULT = {
    "sun": [-0.45, 0.75, 0.5], "sun_rgb": [3.2, 3.0, 2.8], "fill": [0.7, -0.1, 0.6], "fill_rgb": [0.35, 0.42, 0.55],
    "rim": [0.2, 0.3, -1.0], "rim_rgb": [0.55, 0.6, 0.75], "sky_top": [0.10, 0.12, 0.16], "sky_bot": [0.03, 0.025, 0.03],
    "bg": [0.012, 0.016, 0.03], "fog_rgb": [0.06, 0.08, 0.12], "fog_density": 0.0, "fog_g": 0.55,
    "bump": 0.0, "bump_freq": 1.0, "shadow_k": 10.0, "shadow_far": 0.0, "eps": 0.0004, "shadow_translucent": 1.0,
    "shadow_bias": 0.0,     # la penumbra se acumula desde esta distancia (unidades de mundo; las oclusiones duras cuentan
                            # siempre): sin bandas de autosombra en superficies de vóxel
    "shadow_step": 0.0,     # > 0: paso máximo de la sombra = shadow_step·feature + 0,25·t (denso cerca, sin bandas)
    "normal_eps": 0.0,      # suelo del épsilon de la normal (unidades de mundo): ≈ ½ vóxel en activos PDB → sin facetas
    "ao": 1.0, "shadows": 1.0,   # 0 = desactivados (solo para ablaciones de rendimiento; nunca en un máster)
    "omega": 1.0,           # sobre-relajación del trazado (1 = clásico; 1,2–1,6 menos pasos, con retroceso seguro)
}


_LABEL_CACHE = {}


def _label_soft(name, G, half):
    """Indicadores por etiqueta (etiquetas 4·half … 4·half+3) suavizados con una gaussiana de 0,8 vóxel → uint8 [z,y,x,4].
    El argmax de su interpolación trilineal da fronteras de material suaves y sin etiquetas intermedias espurias."""
    key = (name, half, G.shape)
    if key not in _LABEL_CACHE:
        from scipy.ndimage import gaussian_filter
        lab = np.rint(G[..., 1]).astype(np.int16); out = np.zeros(G.shape[:3] + (4,), np.uint8)
        for j in range(4):
            ind = (lab == 4 * half + j).astype(np.float32)
            if ind.any():
                out[..., j] = np.clip(gaussian_filter(ind, 0.8) * 255.0 + 0.5, 0, 255).astype(np.uint8)
        _LABEL_CACHE[key] = np.ascontiguousarray(out)
    return _LABEL_CACHE[key]


class PBRRenderer:
    """Compila una escena una vez y la dibuja por fotograma. `feature` = tamaño característico de la escena en
    unidades de mundo (escala de los épsilon, AO y sombras); `meters_per_unit` = escala física (radio SSS en metros)."""

    def __init__(self, scene_root, w=540, h=960, ss=2, steps=160, feature=1.0, meters_per_unit=None, env=None,
                 trans_override=None, far=None, prepass=0, material_override=None):
        self.w, self.h, self.ss = int(w), int(h), int(ss)
        self.env = dict(ENV_DEFAULT, **(env or {}))
        self.see = dict(SEE_THROUGH, **(trans_override or {}))
        for n, m in MAT.library().items():
            if m.get("transmission", 0) > 0 and n not in self.see:
                self.see[n] = float(m["transmission"])
        def _cells(n):                                             # la célula volumétrica es translúcida por definición
            if isinstance(n, dict):
                if n.get("prim") == "organic_cell":
                    yield n.get("mat", "pgc_peach")
                for c in n.get("children", []):
                    yield from _cells(c)
        for m in _cells(scene_root):
            if m not in (trans_override or {}):
                self.see[m] = max(self.see.get(m, 0.0), 0.7)
        self.see = {k: v for k, v in self.see.items() if v > 0}       # 0 = opaco (anulación declarada en el plano)
        t0 = time.time()
        code, g = compile_v11(scene_root, sorted(self.see), organico=True)
        self.groups, self.gen = g.groups, g
        src = FRAG.replace("SCENE", code).replace("NMAT", str(len(NAMES))).replace("STEPS", str(int(steps)))
        if g.cellvol:                                    # célula protagonista con interior volumétrico
            from ..cine3d.looks import INDEX as _IX
            cv = dict({"n": 26, "gain": 4.0, "memb": 0.28, "amb": 1.0, "ls": 0.12, "frp": 3.0, "tmin": 0.02, "cheap": 0.35, "shx": 1.0}, **(self.env.get("cell_vol") or {}))
            k = g.cellvol["k"]
            src = src.replace("#version 330\n", "#version 330\n#define HAS_CELLVOL 1\n"
                              f"#define CV_MAT {_IX[g.cellvol['mat']]}\n#define CV_BASE ocBase{k}\n#define CV_MED ocMed{k}\n"
                              f"#define CV_N {int(cv['n'])}\n#define CV_GAIN {float(cv['gain']):.4f}\n#define CV_MEMB {float(cv['memb']):.4f}\n"
                              f"#define CV_AMB {float(cv['amb']):.4f}\n#define CV_LS {float(cv['ls']):.4f}\n#define CV_FRP {float(cv['frp']):.4f}\n"
                              f"#define CV_NUC {int(g.cellvol['nuc'])}\n#define CV_SN {float(g.cellvol['sn']):.4f}\n#define CV_TMIN {float(cv['tmin']):.4f}\n#define CV_CHEAP {float(cv['cheap']):.4f}\n#define CV_SHX {float(cv['shx']):.4f}\n", 1)
        gel = self.env.get("gel")
        if gel:                                          # gel intersticial heterogéneo (sustituye a la niebla uniforme)
            gel = dict({"density": 0.01, "contrast": 0.9, "scale": 0.16, "ceil": 0.0, "rgb": self.env["fog_rgb"], "n": 10,
                        "max": 60.0}, **gel)
            if not (0 <= float(gel["density"]) <= 0.5 and 0 <= float(gel["contrast"]) <= 2 and 2 <= int(gel["n"]) <= 32):
                raise ValueError("gel fuera de rango")
            src = src.replace("#version 330\n", f"#version 330\n#define HAS_GEL 1\n#define GEL_N {int(gel['n'])}\n"
                              f"#define GEL_MAX {float(gel['max']):.3f}\n", 1)
        ctx = context(); self.ctx = ctx
        self.prog = ctx.program(vertex_shader=VERT, fragment_shader=src)
        self.compile_s = time.time() - t0
        vbo = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
        self.vao = ctx.vertex_array(self.prog, [(vbo, "2f", "in_pos")])
        self.W, self.H = self.w * self.ss, self.h * self.ss
        self.tex = [ctx.texture((self.W, self.H), 4, dtype="f4") for _ in range(3)]
        self.fbo = ctx.framebuffer(color_attachments=self.tex)
        self.feature = float(feature); self.far = float(far or feature * 400.0)
        self._set("uRes", (float(self.W), float(self.H)))
        U = MAT.uniforms(meters_per_unit, feature)
        for name, ov in (material_override or {}).items():        # ajuste por plano (declarado en el manifiesto)
            if name not in NAMES:
                raise ValueError(f"material_override: '{name}' no existe")
            i = NAMES.index(name); r, f0, sss, tr = U["uPBR"][i]
            r = float(ov.get("roughness", r)); f0 = 0.08 * float(ov["specular"]) if "specular" in ov else f0
            sss = float(ov.get("sss", sss))
            if not (0.0 <= r <= 1.0 and 0.0 <= f0 <= 0.08 and 0.0 <= sss <= 1.0):
                raise ValueError("material_override fuera de rango")
            U["uPBR"][i] = (r, f0, sss, tr)
            for key, uni in (("albedo", "uAlb"), ("sss_color", "uSSSC")):   # «#rrggbb» sRGB → lineal (paleta del plano)
                if key in ov:
                    h = str(ov[key]).lstrip("#")
                    if len(h) != 6:
                        raise ValueError(f"material_override.{key}: se espera #rrggbb")
                    c = [int(h[j:j + 2], 16) / 255.0 for j in (0, 2, 4)]
                    U[uni][i] = tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)
        for k, v in U.items():
            self._set(k, v)
        self._set("uTrans", [float(self.see.get(n, 0.0)) for n in NAMES])
        if gel:
            self._set("uGel", (float(gel["density"]), float(gel["contrast"]), float(gel["scale"]), float(gel["ceil"])))
            self._set("uGelCol", tuple(float(x) for x in gel["rgb"]))
        self._tex_units = []
        k = 0
        if g.volumes:
            from ..cine3d.volumes import load
            for i, (name, lo, hi) in enumerate(g.volumes):
                D, _ = load(name); n = D.shape[0]
                t3 = ctx.texture3d((n, n, n), 1, np.ascontiguousarray(D, np.float32).tobytes(), dtype="f4")
                t3.filter = (0x2601, 0x2601); t3.repeat_x = t3.repeat_y = t3.repeat_z = False
                self._tex_units.append((t3, k)); self._set(f"uVol{i}", k); k += 1
        if g.mvols:
            from ..molecular.surface import load as mload
            for i, (name, lo, hi) in enumerate(g.mvols):
                G, _, _ = mload(name); nz, ny, nx, _c = G.shape
                t3 = ctx.texture3d((nx, ny, nz), 2, np.ascontiguousarray(G, np.float32).tobytes(), dtype="f4")
                t3.filter = (0x2601, 0x2601); t3.repeat_x = t3.repeat_y = t3.repeat_z = False
                self._tex_units.append((t3, k)); self._set(f"uMV{i}", k); k += 1
                nl = g.mv_labels.get(name, 0)
                if nl > 1:                      # indicadores suavizados por etiqueta (RGBA8 lineal): bordes de material limpios
                    for half, sfx in ((0, "a"), (1, "b")):
                        if half and nl <= 4:
                            break
                        L = _label_soft(name, G, half)
                        tl = ctx.texture3d((nx, ny, nz), 4, L.tobytes(), dtype="f1")
                        tl.filter = (0x2601, 0x2601); tl.repeat_x = tl.repeat_y = tl.repeat_z = False
                        self._tex_units.append((tl, k)); self._set(f"uML{i}{sfx}", k); k += 1
        for uname, (src, preset) in g.tex3d:         # cachés de geometría horneadas (periódicas: repetición activada)
            if src != "ecm":
                raise ValueError(f"textura horneada '{src}' desconocida")
            from . import ecm_bake
            G, _meta = ecm_bake.load(**ecm_bake.PRESETS[preset]); nz, ny, nx, _c = G.shape
            t3 = ctx.texture3d((nx, ny, nz), 2, np.ascontiguousarray(G, np.float16).tobytes(), dtype="f2")
            t3.filter = (0x2601, 0x2601); t3.repeat_x = t3.repeat_y = t3.repeat_z = True
            self._tex_units.append((t3, k)); self._set(uname, k); k += 1
        self.inst = np.zeros((4, 160, 4), np.float32); self.inst[3, :, 3] = 1.0
        self.rig = np.tile(np.eye(4, dtype=np.float32), (MAX_RIG, 1, 1)); self.rigv = np.zeros(MAX_RIG, np.float32)
        self.seg = np.zeros((2 * MAX_SEG, 4), np.float32)
        self.cut = None
        self.pre_div = int(prepass or 0)          # 0 = sin prepaso; k = prepaso a 1/k de la resolución interna
        if self.pre_div:
            self.Wc, self.Hc = -(-self.W // self.pre_div), -(-self.H // self.pre_div)
            self.pre_tex = ctx.texture((self.Wc, self.Hc), 4, dtype="f4"); self.pre_tex.filter = (0x2600, 0x2600)
            self.pre_fbo = ctx.framebuffer(color_attachments=[self.pre_tex]); self.pre_unit = k
            self._set("uPreTex", k)
        else:                                     # sampler 2D siempre ligado a una textura 2D (si no, en llvmpipe la unidad 0
            self.pre_tex = ctx.texture((1, 1), 4, dtype="f4"); self.pre_unit = k     # puede tener una 3D → negro)
            self._set("uPreTex", k)

    # -------------------------------------------------------------------------------------------- estado
    def _set(self, name, v):
        if name in self.prog:
            self.prog[name].value = v

    def set_rigid(self, slot, M_local_to_world=None, visible=True):
        """Pose de un sólido rígido (matriz 4×4 local→mundo); el shader recibe la inversa."""
        if M_local_to_world is not None:
            self.rig[slot] = np.linalg.inv(np.asarray(M_local_to_world, np.float64)).astype(np.float32)
        self.rigv[slot] = 1.0 if visible else 0.0

    def set_array(self, name, arr):
        """Uniforme vec4[] declarado por una primitiva (p. ej. uDNAP0): se recorta o rellena a su longitud."""
        if name not in self.prog:
            return
        a = np.ascontiguousarray(np.asarray(arr, np.float32).reshape(-1, 4))
        n = max(1, getattr(self.prog[name], "array_length", len(a)) or len(a))
        if len(a) < n:
            a = np.concatenate([a, np.full((n - len(a), 4), 1e4, np.float32)])
        self.prog[name].write(a[:n].tobytes())

    def set_seg(self, slot, a, ra, b, rb):
        self.seg[2 * slot] = [*a, ra]; self.seg[2 * slot + 1] = [*b, rb]

    def set_instances(self, group, items):
        g = self.groups[group]; s0, mx = g["start"], g["max"]
        self.inst[3, s0:s0 + mx, 3] = 1.0
        for j, it in enumerate(items[:mx]):
            i = s0 + j
            self.inst[0, i] = [*it["pos"], it.get("r", 1.0)]
            self.inst[1, i] = [*it.get("dir", (1, 0, 0)), it.get("phase", j * 1.7)]
            self.inst[2, i] = [it.get("mot", 0.3), it.get("div", 0.0), it.get("apo", 0.0), it.get("state", 0.0)]
            self.inst[3, i] = [g["kind"], it.get("mat", g["mat"]), it.get("mat2", g["mat2"]), 0.0]

    # -------------------------------------------------------------------------------------------- dibujo
    def render(self, t, eye, target, fov=35.0, roll=0.0, up=(0, 1, 0), cut=None, jitter=(0.0, 0.0), env=None, readback=True):
        E = dict(self.env, **(env or {}))
        self._set("uTime", float(t)); self._set("uEye", tuple(map(float, eye))); self._set("uTarget", tuple(map(float, target)))
        self._set("uFov", float(fov)); self._set("uRoll", float(roll)); self._set("uUp", tuple(map(float, up)))
        self._set("uJit", tuple(map(float, jitter)))
        self._set("uSun", tuple(E["sun"])); self._set("uSunCol", tuple(E["sun_rgb"])); self._set("uFill", tuple(E["fill"]))
        self._set("uFillCol", tuple(E["fill_rgb"])); self._set("uRim", tuple(E["rim"])); self._set("uRimCol", tuple(E["rim_rgb"]))
        self._set("uSkyTop", tuple(E["sky_top"])); self._set("uSkyBot", tuple(E["sky_bot"])); self._set("uBg", tuple(E["bg"]))
        self._set("uFogCol", tuple(E["fog_rgb"])); self._set("uFogDen", float(E["fog_density"])); self._set("uFogG", float(E["fog_g"]))
        self._set("uBump", float(E["bump"])); self._set("uBumpF", float(E["bump_freq"])); self._set("uShadowK", float(E["shadow_k"])); self._set("uShadowFar", float(E["shadow_far"])); self._set("uShadowT", float(E["shadow_translucent"])); self._set("uNrmE", float(E["normal_eps"])); self._set("uShadowB", float(E["shadow_bias"])); self._set("uShadowStep", float(E["shadow_step"])); self._set("uAOOn", float(E["ao"])); self._set("uShOn", float(E["shadows"])); self._set("uOmega", float(E["omega"]))
        self._set("uEps", float(E["eps"])); self._set("uFar", self.far); self._set("uFeat", self.feature)
        self._set("uCamClear", (*map(float, eye), float((env or {}).get("cam_clear", self.env.get("cam_clear", 4.5 * self.feature)))))
        if cut is not None:
            self._set("uCut", tuple(map(float, cut[:4]))); self._set("uCutOn", 1.0)
        else:
            self._set("uCutOn", 0.0)
        for k, nm in enumerate(("uI0", "uI1", "uI2", "uI3")):
            if nm in self.prog:
                n = max(1, getattr(self.prog[nm], "array_length", 160) or 160)
                self.prog[nm].write(self.inst[k][:n].tobytes())
        n_of = lambda nm, dflt: max(1, getattr(self.prog[nm], "array_length", dflt) or dflt)  # el compilador recorta arrays
        if "uRig" in self.prog:
            self.prog["uRig"].write(np.ascontiguousarray(self.rig.transpose(0, 2, 1))[:n_of("uRig", MAX_RIG)].tobytes())  # GLSL: columnas
        if "uRigV" in self.prog:
            self.prog["uRigV"].write(self.rigv[:n_of("uRigV", MAX_RIG)].tobytes())
        if "uSeg" in self.prog:
            self.prog["uSeg"].write(self.seg[:n_of("uSeg", 2 * MAX_SEG)].tobytes())
        for t3, unit in self._tex_units:
            t3.use(location=unit)
        if self.pre_div:
            self._set("uPre", 1.0); self._set("uUsePre", 0.0); self._set("uRes", (float(self.Wc), float(self.Hc)))
            self._set("uJit", (0.0, 0.0))
            self._set("uCone", 2.0 * math.tan(math.radians(float(fov)) * 0.5) / self.Hc * 1.0)
            self.pre_fbo.use(); self.ctx.viewport = (0, 0, self.Wc, self.Hc); self.vao.render(mode=0x0005)  # viewport explícito: si no, depende del estado GL previo (1.er fotograma ≠ resto)
            self._set("uPre", 0.0); self._set("uUsePre", 1.0); self._set("uRes", (float(self.W), float(self.H)))
            self._set("uPreRes", (float(self.Wc), float(self.Hc))); self._set("uJit", tuple(map(float, jitter)))
            self.pre_tex.use(location=self.pre_unit)
        else:
            self._set("uPre", 0.0); self._set("uUsePre", 0.0); self.pre_tex.use(location=self.pre_unit)
        self.ctx.viewport = (0, 0, self.W, self.H); self.fbo.use(); self.vao.render(mode=0x0005)
        if not readback:          # posproducción en GPU (post_gpu): los AOV se quedan en la GPU
            return {"focus": float(np.linalg.norm(np.subtract(eye, target))), "fov": float(fov)}
        rd = lambda i: np.frombuffer(self.fbo.read(components=4, dtype="f4", attachment=i), np.float32).reshape(self.H, self.W, 4)[::-1]
        c, a, n = (np.nan_to_num(rd(i), nan=0.0, posinf=0.0, neginf=0.0) for i in range(3))
        self.nan_px = int(np.isnan(rd(0)[..., 0]).sum())
        self.last_steps = float(a[..., 3].mean())
        return {"rgb": c[..., :3], "hit": c[..., 3], "depth": a[..., 0], "mat": a[..., 1], "ao": a[..., 2], "normal": n[..., :3],
                "focus": float(np.linalg.norm(np.subtract(eye, target))), "fov": float(fov)}


def look_at(eye, target, up=(0, 1, 0)):
    """Matriz local→mundo con -z hacia el objetivo (convención de cámara) — útil para sólidos orientados."""
    f = np.subtract(target, eye); f = f / np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = r, u, -f, eye
    return M


def fov_from_lens(focal_mm, sensor_mm=24.0):
    """Campo de visión vertical (grados) a partir de una lente física (sensor = lado vertical del cuadro)."""
    return math.degrees(2 * math.atan(sensor_mm / (2 * focal_mm)))
