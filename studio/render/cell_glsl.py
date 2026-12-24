"""CÉLULA ORGÁNICA v2: superficie con microestructura y translucidez VOLUMÉTRICA (núcleo y orgánulos vistos a través
del citoplasma). Pensada para la célula protagonista de un plano; las demás usan materiales de superficie.

Fundamento (docs/v11/ESTANDAR_VISUAL_BYSP.md § 3). Ningún rasgo es decorativo:
  · forma irregular con seudópodos durante la migración (CGP humana, ME: Fujimoto 1977) → lobulación de baja
    frecuencia que fluye lentamente + segmentos animados del mundo (soma, seudópodo, lamela);
  · prolongaciones/filopodios ricos en actina (ratón: Gomperts 1994; Anderson 2000) → conos finos animados;
  · ampollas y microvellosidades (≈ 100 nm × 150–600 nm; CGP de pollo, MEB 1978; por homología, declarado) →
    ampollas como esferas que brotan; microvellosidades como cilindros normales a la membrana con nivel de detalle
    (desaparecen cuando el píxel es mayor que su diámetro: nunca centellean);
  · núcleo grande y redondo con nucléolos prominentes; citoplasma rico en glucógeno; gotas lipídicas; mitocondrias
    (ME humana) → medio participativo interior con densidades y albedos propios.
Óptica: a escala µm el contraste de índice es pequeño (Δn ≈ 0,01–0,04); el contraste se REALZA por convención
(declarado). Color: convención BySP de la CGP (melocotón).

Primitiva:
  {"prim": "organic_cell", "segs": [s…], "k": 2.6, "filo": [s…], "blebs": [s…], "nuc": s, "mat": "pgc_peach",
   "lobe": 0.55, "mv": {"spacing": 0.45, "density": 0.5, "r": 0.05, "len": [0.15, 0.6]}}
  segs/filo/blebs/nuc = ranuras de segmentos (uSeg) que el mundo anima. nuc: a = centro, ra = radio del núcleo.
"""
from __future__ import annotations

from .tissue_glsl import _f, _rng, TissueError

BODY_TPL = r"""
float ocBase{K}(vec3 p){      // cuerpo sin microestructura (interior volumétrico y normales aproximadas)
  float d=1e5;
{SEGS}
{FILO}
{BLEB}
  d+=({LOBE})*(vnoise(p*0.30+vec3(0.0,uTime*0.04,uTime*0.03))-0.5)+({LOBE})*0.45*(vnoise(p*0.71-vec3(uTime*0.05,0.0,0.0))-0.5);
  return d; }
float ocMV{K}(vec3 p, float d){  // microvellosidades: cilindros normales a la membrana, densidad y largo por hash
  if(gShadowRay>0.5 || d>{MVL}+0.25 || d<-0.3) return d;            // ≈ 100 nm: no proyectan sombra apreciable
  float fp=length(p-uEye)*2.0*tan(radians(uFov)*0.5)/uRes.y;          // huella del píxel
  float lod=smoothstep({MVR}*2.6,{MVR}*1.3,fp); if(lod<=0.0) return d;
  vec3 n; { vec2 e=vec2(0.08,0.0); n=normalize(vec3(ocBase{K}(p+e.xyy)-ocBase{K}(p-e.xyy), ocBase{K}(p+e.yxy)-ocBase{K}(p-e.yxy), ocBase{K}(p+e.yyx)-ocBase{K}(p-e.yyx))+1e-6); }
  float patch=smoothstep(0.25,0.75,vnoise(p*0.35+{SEED}));          // parches: la densidad varía por regiones
  vec3 g=p/{MVS}-0.5; vec3 i0=floor(g); float dm=1e5; float hgt=max(d,0.0);
  for(int j=0;j<8;j++){ vec3 id=i0+vec3(float(j&1),float((j>>1)&1),float((j>>2)&1));
    vec3 h=tisH3(id,{SEED}); if(h.x>{MVD}*(0.35+0.9*patch)) continue;
    vec3 c=(id+0.5+(h-0.5)*0.9)*{MVS}; vec3 v=p-c;
    vec3 bd=normalize(tisH3(id,{SEED}+7.0)-0.5); bd=normalize(bd-n*dot(bd,n)+1e-4);
    v-=bd*hgt*hgt*(0.5+h.z);                                          // curvatura: la punta se inclina (flexible)
    float L=mix({MVL0},{MVL},h.y)*lod; float pr=length(v-n*dot(v,n));
    float rr={MVR}*(1.0-0.35*clamp(hgt/max(L,1e-3),0.0,1.0));          // ahusada hacia la punta
    dm=min(dm, length(vec2(max(pr,0.0), max(d-(L-rr),0.0)))-rr); }
  return tisSmin(d, dm*0.75, 0.04); }
float ocBody{K}(vec3 p){ float d=ocBase{K}(p); return ocMV{K}(p,d); }
vec4 ocMed{K}(vec3 p){        // medio interior: (σ_t µm⁻¹, albedo rgb)
  vec3 nc=uSeg[{NUC}].xyz; float nr=uSeg[{NUC}].w; vec3 l=p-nc;
  float dn=length(l*vec3(1.0,1.12,0.95))-nr;
  vec3 h1=tisH3(vec3(3.0,1.0,7.0),{SEED}), h2=tisH3(vec3(5.0,2.0,1.0),{SEED});
  vec3 o1=(h1-0.5)*nr*0.55, o2=(h2-0.5)*nr*0.6;
  float dno=min(length(l-o1)-nr*0.24, length(l-o2)-nr*0.18);           // nucléolos prominentes
  if(dno<0.0) return vec4({SIG_NO}, {ALB_NO});
  if(dn<0.0){ float ch=vnoise(p*2.3)*0.6+vnoise(p*5.1)*0.4;           // cromatina: textura fina
    float rim=smoothstep(-0.35,0.0,dn);                                // envoltura nuclear (más densa)
    return vec4({SIG_N}*(0.75+0.5*ch)+{SIG_N}*1.6*rim, {ALB_N}); }
  // citoplasma: glucógeno (grano fino), gotas lipídicas, mitocondrias
  float s={SIG_C}*(0.7+0.6*vnoise(p*6.0));
  vec3 al={ALB_C};
  vec3 g=p/2.4; vec3 i0=floor(g);
  for(int j=0;j<8;j++){ vec3 id=floor(g-0.5)+vec3(float(j&1),float((j>>1)&1),float((j>>2)&1));
    vec3 h=tisH3(id,{SEED}+19.0); vec3 c=(id+0.5+(h-0.5)*0.6)*2.4;
    if(h.x<0.16){ float r=mix(0.3,0.5,h.y); float w=smoothstep(r,r*0.35,length(p-c));                 // gota lipídica (borde suave:
      s=mix(s,{SIG_L},w); al=mix(al,{ALB_L},w); }                                                       //  sin ruido de muestreo)
    else if(h.x<0.62){ vec3 ax=normalize(tisH3(id,{SEED}+23.0)-0.5); vec3 v=p-c; float u=clamp(dot(v,ax),-0.55,0.55);
      float r=0.2+0.06*h.z; float w=smoothstep(r,r*0.3,length(v-ax*u));                                 // mitocondria
      s=mix(s,{SIG_M},w); al=mix(al,{ALB_M},w); } }
  return vec4(s, al); }
"""


MEDIUM = {   # σ_t (µm⁻¹) y albedo lineal por compartimento; contraste REALZADO respecto al real (Δn ≈ 0,01–0,04), declarado
    "cyto": [0.05, 0.88, 0.62, 0.46], "nuc": [0.9, 0.52, 0.27, 0.25], "nucleolus": [3.0, 0.38, 0.14, 0.12],
    "lipid": [1.5, 1.0, 0.95, 0.80], "mito": [1.1, 0.66, 0.32, 0.25]}
_MK = {"cyto": ("{SIG_C}", "{ALB_C}"), "nuc": ("{SIG_N}", "{ALB_N}"), "nucleolus": ("{SIG_NO}", "{ALB_NO}"),
       "lipid": ("{SIG_L}", "{ALB_L}"), "mito": ("{SIG_M}", "{ALB_M}")}


def _medium(ov):
    out = {}
    for k, (ks, ka) in _MK.items():
        v = [float(x) for x in ov.get(k, MEDIUM[k])]
        if len(v) != 4 or not (0.0 <= v[0] <= 10.0) or not all(0.0 <= x <= 1.0 for x in v[1:]):
            raise TissueError(f"organic_cell: medium.{k} fuera de rango")
        out[ks] = _f(v[0]); out[ka] = f"vec3({_f(v[1])},{_f(v[2])},{_f(v[3])})"
    return out


def emit(gen, node, p, mat_of, trans):
    """→ llamada GLSL. Una sola célula volumétrica por escena (la protagonista)."""
    if gen.cellfns:
        raise TissueError("organic_cell: una sola célula volumétrica por escena")
    k = 0
    segs = [int(s) for s in node.get("segs", [])]
    if not segs:
        raise TissueError("organic_cell: faltan segmentos del cuerpo")
    filo = [int(s) for s in node.get("filo", [])][:6]; blebs = [int(s) for s in node.get("blebs", [])][:6]
    nuc = int(node["nuc"])
    for s in segs + filo + blebs + [nuc]:
        gen._slot(s, 24, "seg"); gen.seg.add(s)
    kk = _f(_rng("k", node.get("k", 2.6), 0.0, 10.0))
    sg = "\n".join(f"  d=tisSmin(d, sdRoundCone(p,uSeg[{2 * s}].xyz,uSeg[{2 * s + 1}].xyz,uSeg[{2 * s}].w,uSeg[{2 * s + 1}].w), {kk});" for s in segs)
    fi = "\n".join(f"  if(uSeg[{2 * s}].w>0.0) d=tisSmin(d, sdRoundCone(p,uSeg[{2 * s}].xyz,uSeg[{2 * s + 1}].xyz,uSeg[{2 * s}].w,uSeg[{2 * s + 1}].w), 0.35);" for s in filo)
    bl = "\n".join(f"  if(uSeg[{2 * s}].w>0.0) d=tisSmin(d, length(p-uSeg[{2 * s}].xyz)-uSeg[{2 * s}].w, 0.45);" for s in blebs)
    mv = node.get("mv") or {}
    l0, l1 = [float(x) for x in mv.get("len", [0.15, 0.6])]
    r = _rng("mv.r", mv.get("r", 0.05), 0.01, 0.3)
    if not (0 < l0 <= l1 <= 2.0):
        raise TissueError("organic_cell: mv.len fuera de rango")
    m = node.get("mat", "pgc_peach")
    rep = {"{K}": str(k), "{SEGS}": sg, "{FILO}": fi, "{BLEB}": bl, "{LOBE}": _f(_rng("lobe", node.get("lobe", 0.55), 0.0, 2.0)),
           "{MVS}": _f(_rng("mv.spacing", mv.get("spacing", 0.45), 0.15, 3.0)), "{MVD}": _f(_rng("mv.density", mv.get("density", 0.5), 0.0, 1.0)),
           "{MVR}": _f(r), "{MVL0}": _f(l0), "{MVL}": _f(l1), "{SEED}": _f(node.get("seed", 5.0)), "{NUC}": str(2 * nuc),
           # medio interior (σ en µm⁻¹ · albedo lineal); convención de color de la CGP, contraste realzado (declarado)
           **_medium(node.get("medium") or {})}
    src = BODY_TPL
    for a, b in rep.items():
        src = src.replace(a, b)
    gen.cellfns.append(src)
    med = node.get("medium") or {}
    gen.cellvol = {"mat": m, "k": k, "nuc": 2 * nuc, "sn": float(med.get("nuc", MEDIUM["nuc"])[0])}
    tc = "true" if m not in trans else "inclT"
    return f"(({tc}) ? vec2(ocBody{k}({p}),{mat_of(m)}) : vec2(1e5,{mat_of(m)}))"


PRIMS = ("organic_cell",)
