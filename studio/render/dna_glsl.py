"""ADN B a lo largo de una polilínea animada (uniformes): dos esqueletos azúcar-fosfato con surco mayor y menor y
pares de bases apilados. Unidades: nm. Parámetros medidos o comprobados en PDB 1KX5 (studio/molecular/chromatin.py).

  {"prim": "dna_path", "slot": k, "n": N, "chunk": 8, "mat": <esqueleto>, "base_mat": <bases>}
La geometría llega por fotograma: uDNAP<k>[N] (x, y, z, fase de la hebra I), uDNAU<k>[N] (vector u del marco
transportado, válido = 1 si el tramo i→i+1 existe) y uDNAC<k>[N/chunk] (esfera envolvente de cada trozo).
"""
from __future__ import annotations

import math

import numpy as np

from ..molecular import chromatin as C

T_BACK = 0.30            # radio del tubo del esqueleto (nm)
BUMP = 0.22              # relieve de los grupos fosfato (fracción de T_BACK)
LOD_NEAR, LOD_SPAN = 16.0, 22.0   # nm: a partir de LOD_NEAR de la cámara se simplifica, del todo a LOD_NEAR + LOD_SPAN
R_BASE = 0.58            # radio de los C1' (extremos de cada par de bases)
SIN_G = math.sin(math.atan((1 / C.OMEGA) / C.R_P))     # inclinación de la hélice en el cilindro desenrollado

COMMON = ("#define HAS_DNA 1\nfloat gShadowPass=0.0;   // 1 durante los rayos de sombra: ADN sin microrrelieve (sin moteado)\n"
          "float dnaWrap(float x){ return x-6.2831853*floor((x+3.1415927)/6.2831853); }\n")

DNA_TPL = r"""
uniform vec4 uDNAP{K}[{N}]; uniform vec4 uDNAU{K}[{N}]; uniform vec4 uDNAC{K}[{NC}];
// hélice de un tramo i→i+1 del eje: esqueletos (con relieve de fosfatos) y los pares de bases más cercanos
vec2 dnaSeg{K}(vec3 p, int i){
  vec4 A=uDNAP{K}[i]; vec4 B=uDNAP{K}[i+1]; vec3 ab=B.xyz-A.xyz; float L=length(ab); vec3 t=ab/L;
  // el tramo se extiende un 30 % por cada lado: las hélices de tramos vecinos se solapan y el lado exterior de una
  // curva no muestra grietas (la fase y el marco son continuos en el vértice)
  float s=clamp(dot(p-A.xyz,t),-0.3*L,1.3*L); vec3 q=p-(A.xyz+t*s); float r=length(q);
  float h=s/L; vec3 u=mix(uDNAU{K}[i].xyz,uDNAU{K}[i+1].xyz,h); u=normalize(u-t*dot(u,t)); vec3 v=cross(t,u);
  float th=atan(dot(q,v),dot(q,u)); float ph=mix(A.w,B.w,h);
  float wI=dnaWrap(th-ph), wJ=dnaWrap(th-ph-{GROOVE}); float eI=wI*{RP}*{SING}, eJ=wJ*{RP}*{SING};
  float wn=abs(eI)<abs(eJ)?wI:wJ+0.5*{TW};
  // LOD continuo por distancia a la cámara: lejos, el relieve de fosfatos se alisa y los pares de bases se funden en
  // una columna maciza (detalles menores que un píxel → sin centelleo); cerca, geometría completa
  float lod=max(clamp((length(p-uCamClear.xyz)-{LOD0})/{LOD1},0.0,1.0), gShadowPass);
  float tb={TB}*(1.0+{BUMP}*(1.0-lod)*cos(6.2831853*(ph+wn)/{TW}));      // un fosfato por nucleótido
  vec2 res=vec2(sqrt((r-{RP})*(r-{RP})+min(eI*eI,eJ*eJ))-tb, {MB});
  float n0=floor(ph/{TW}+0.5);                     // par más cercano y sus dos vecinos
  for(int m=-1;m<=1;m++){ float phn=(n0+float(m))*{TW}; float sn=s+(phn-ph)/{OM};
    vec3 o=A.xyz+t*sn; vec3 e1=o+{RC}*(cos(phn)*u+sin(phn)*v); vec3 e2=o+{RC}*(cos(phn+{GROOVE})*u+sin(phn+{GROOVE})*v);
    vec3 ex=normalize(e2-e1); vec3 ey=cross(t,ex); vec3 w=p-0.5*(e1+e2);
    float dbp=sdBox(vec3(dot(w,ex),dot(w,ey),dot(w,t)), vec3(0.5*length(e2-e1)+0.04,0.24,mix(0.11,0.19,lod)), 0.06);
    if(dbp<res.x) res=vec2(dbp,{MBASE}); }
  return res; }
// distancia al eje de un tramo (barata)
float dnaAx{K}(vec3 p, int i){ vec4 A=uDNAP{K}[i]; vec3 ab=uDNAP{K}[i+1].xyz-A.xyz;
  float s=clamp(dot(p-A.xyz,ab)/dot(ab,ab),0.0,1.0); return length(p-A.xyz-ab*s); }
vec2 sdDNA{K}(vec3 p){
  // unión de la hélice de todos los tramos cuyo cilindro envolvente contiene p (continua: sin costuras)
  float best=1e5; float mat={MB};
  for(int c=0;c<{NC};c++){
    vec4 cb=uDNAC{K}[c]; float dc=length(p-cb.xyz)-cb.w;
    if(dc>0.4){ best=min(best,dc); continue; }
    for(int j=0;j<{CH};j++){ int i=c*{CH}+j; if(i>={N}-1) break; if(uDNAU{K}[i].w<0.5) continue;
      float da=dnaAx{K}(p,i)-{ROUT}; if(da>0.3){ best=min(best,da); continue; }
      // unión suave entre tramos (k = 0,1 nm): sin pliegues en las juntas → normales continuas, sin líneas oscuras
      vec2 r=dnaSeg{K}(p,i); if(r.x<best) mat=r.y; float hk=clamp(0.5+0.5*(best-r.x)/0.1,0.0,1.0);
      best=mix(best,r.x,hk)-0.1*hk*(1.0-hk); } }
  return vec2(best*0.85, mat); }
"""


def _f(x):
    return f"{float(x):.6f}"


def emit(gen, node, mat_of):
    k = int(node.get("slot", 0)); n = int(node.get("n", 256)); ch = int(node.get("chunk", 8))
    if not (0 <= k < 4 and 8 <= n <= 1024 and 2 <= ch <= 32):
        raise ValueError("dna_path: slot ∈ [0,4), n ∈ [8,1024], chunk ∈ [2,32]")
    if k in gen.dna_slots:
        raise ValueError(f"dna_path: ranura {k} repetida")
    nc = -(-n // ch)
    src = (DNA_TPL.replace("{K}", str(k)).replace("{N}", str(n)).replace("{NC}", str(nc)).replace("{CH}", str(ch))
           .replace("{MB}", mat_of(node.get("mat", "mol_orange"))).replace("{MBASE}", mat_of(node.get("base_mat", "mol_lipid")))
           .replace("{BUMP}", _f(BUMP)).replace("{LOD0}", _f(LOD_NEAR)).replace("{LOD1}", _f(LOD_SPAN)).replace("{ROUT}", _f(C.R_P + T_BACK * (1 + BUMP))).replace("{RP}", _f(C.R_P)).replace("{SING}", _f(SIN_G))
           .replace("{GROOVE}", _f(C.GROOVE)).replace("{TB}", _f(T_BACK)).replace("{TW}", _f(C.TWIST)).replace("{OM}", _f(C.OMEGA))
           .replace("{RC}", _f(R_BASE)))
    gen.dna_slots[k] = {"n": n, "chunk": ch}
    gen.crowd = True          # declara uCamClear (posición de la cámara): la usa el LOD
    gen.dna.append(src)
    return f"sdDNA{k}(p)"


def arrays(P, U, n, chunk):
    """Rellena a n puntos y calcula las esferas envolventes por trozo → (P, U, C) float32."""
    m = len(P)
    if m > n:
        raise ValueError(f"dna_path: {m} puntos > n = {n}")
    Pp = np.zeros((n, 4), np.float32); Uu = np.zeros((n, 4), np.float32); Pp[:m] = P; Uu[:m] = U
    if m < n:
        Pp[m:, :3] = 1e4
    nc = -(-n // chunk); Cc = np.zeros((nc, 4), np.float32)
    for c in range(nc):
        seg = Pp[c * chunk: min(n, c * chunk + chunk + 1), :3]
        ok = seg[:, 0] < 1e3
        if not ok.any():
            Cc[c] = [1e4, 1e4, 1e4, 0.0]; continue
        q = seg[ok]; ctr = q.mean(0); Cc[c, :3] = ctr; Cc[c, 3] = float(np.max(np.linalg.norm(q - ctr, axis=1))) + C.R_P + T_BACK * (1 + BUMP) + 0.4
    return Pp, Uu, Cc
