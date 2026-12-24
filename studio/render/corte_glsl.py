"""Epitelios TUBULARES para cortes histológicos 3D (unidades del mundo; pensado para µm). Recurso reutilizable.

  {"prim": "epi_tubo", "c": [cx, cy], "r": [rx, ry], "apical": "in"|"out", "height": 30, "spacing": 9,
   "gap": 0.6, "bm": 1.2, "nuc": [0.2, 0.8], "z": [z0, z1], "seed": 1,
   "mat": "epithelium", "nuc_mat": "c1_nucleoplasma", "bm_mat": "basement_membrane", "junction_mat": "mol_membrane_protein"}

Capa de células columnares alrededor de un tubo de sección elíptica paralelo al eje z (intestino, tubo neural,
túbulos y conducto mesonéfricos, endotelio, revestimiento celómico, ectodermo). La superficie BASAL es la elipse
(c, r); las células crecen hacia la luz (apical "in") o hacia fuera ("out") hasta `height` (la geometría de la escena
—luces y cavidades— recorta el ápice real). Cada célula = región de Voronoi 2D en la superficie (arco × z, periódica
en el ángulo) menos una hendidura intercelular `gap`; núcleo elipsoidal alargado radialmente a altura variable entre
`nuc` (fracción de la altura: seudoestratificado si el intervalo es amplio); membrana basal continua de grosor `bm`
bajo la cara basal; cinturón de uniones apicales.
Distancias en coordenadas (arco, radio, z): aproximación de Lipschitz ≈ 1 corregida con un factor 0,8.
Limitaciones declaradas: sin microvellosidades ni cilios; forma celular columnar idealizada; la altura no se adapta
localmente salvo por el recorte de la luz.
"""
from __future__ import annotations

import math

TPL = r"""
vec2 sdEpiTubo{K}(vec3 p){
  vec2 C={C}; vec2 R={R};
  vec2 q=(p.xy-C)/R; float rho=max(length(q),1e-4); float th=atan(q.y,q.x);
  float Rl=length(vec2(R.x*q.x,R.y*q.y))/rho;                     // radio local de la elipse en esa dirección
  float rd=(rho-1.0)*Rl;                                           // distancia (aprox.) a la elipse basal, + fuera
  float hc={SGN}*rd;                                               // 0 = cara basal, + hacia el ápice
  float dz=max({Z0}-p.z, p.z-{Z1});
  float e=max(max(-hc-{BM}-0.5, hc-{H}-1.0), dz); if(e>1.5) return vec2(e*0.8,{MAT});
  float P={PER}; float N={N};                                      // perímetro y n.º de células por vuelta
  float u=(th/6.2831853+0.5)*N; float v=p.z/{SP};
  vec2 g=vec2(u,v); vec2 i0=floor(g); vec2 Cc[9]; float d1=1e9; int k1=0;
  for(int j=0;j<9;j++){ vec2 id=i0+vec2(float(j%3-1),float(j/3-1)); vec2 idw=vec2(mod(id.x,N),id.y);
    vec3 h=tisH3(vec3(idw,{SEED}),{SEED}); Cc[j]=id+0.5+(h.xy-0.5)*0.8;
    vec2 dd=(g-Cc[j])*vec2(P/N,{SP}); float d2=dot(dd,dd); if(d2<d1){ d1=d2; k1=j; } }
  float border=1e9;
  for(int j=0;j<9;j++){ if(j==k1) continue; vec2 a=Cc[k1]*vec2(P/N,{SP}), b=Cc[j]*vec2(P/N,{SP}), x=g*vec2(P/N,{SP});
    vec2 dv=b-a; float L=length(dv); border=min(border, dot(0.5*(a+b)-x, dv/L)); }
  vec2 cid=i0+vec2(float(k1%3-1),float(k1/3-1)); vec3 hh=tisH3(vec3(mod(cid.x,N),cid.y,{SEED}+3.0),{SEED});
  float top={H}*(0.92+0.08*hh.x);
  float dcell=tisSmax(-(border-{GAP}), max(-hc, hc-top), 0.35*{GAP}+0.3);
  dcell=max(dcell, dz);
  float m={MAT};
  if(hc>top-1.2 && border<{GAP}+0.5) m={JMAT};                    // complejo de unión apical
  float hn=mix({N0},{N1},hh.y)*top;                                // núcleo a altura variable (seudoestratificado)
  vec2 cu=(g-Cc[k1])*vec2(P/N,{SP});
  float wn=min(0.42*P/N, 0.42*{SP});
  float dn=sdEllipsoid(vec3(cu.x, hc-hn, cu.y), vec3(wn, max(wn*1.6, min(0.18*top, 3.5*wn)), wn));
  if(dn<0.0) m={NMAT};
  float dbm=max(abs(hc+0.5*{BM})-0.5*{BM}, dz);                    // membrana basal continua
  vec2 r=vec2(dcell*0.8, m);
  if(dbm*0.8<r.x) r=vec2(dbm*0.8,{BMAT});
  return r; }
"""


class CorteError(ValueError):
    pass


def _rng(name, v, lo, hi):
    v = float(v)
    if not (lo <= v <= hi) or math.isnan(v):
        raise CorteError(f"epi_tubo.{name} fuera de rango [{lo}, {hi}]")
    return v


def emit(gen, node, p, mat_of, S):
    k = sum(1 for f in gen.tissue if "sdEpiTubo" in f)
    c = [float(x) for x in node.get("c", [0, 0])]
    rx, ry = (_rng("r", x, 1.0, 1e5) for x in node.get("r", [50, 50]))
    H = _rng("height", node.get("height", 20.0), 1.0, 400.0)
    sp = _rng("spacing", node.get("spacing", 8.0), 1.0, 100.0)
    per = math.pi * (3 * (rx + ry) - math.sqrt((3 * rx + ry) * (rx + 3 * ry)))      # Ramanujan
    n = max(6, round(per / sp))
    n0, n1 = (_rng("nuc", x, 0.05, 0.95) for x in node.get("nuc", [0.25, 0.6]))
    z0, z1 = (float(x) for x in node.get("z", [-1e4, 1e4]))
    ap = node.get("apical", "in")
    if ap not in ("in", "out"):
        raise CorteError("epi_tubo.apical: 'in' | 'out'")
    rep = {"{K}": str(k), "{C}": f"vec2({S._f(c[0])},{S._f(c[1])})", "{R}": f"vec2({S._f(rx)},{S._f(ry)})",
           "{SGN}": "-1.0" if ap == "in" else "1.0", "{H}": S._f(H), "{SP}": S._f(sp), "{PER}": S._f(per), "{N}": S._f(float(n)),
           "{GAP}": S._f(_rng("gap", node.get("gap", 0.5), 0.0, 5.0)), "{BM}": S._f(_rng("bm", node.get("bm", 1.0), 0.1, 10.0)),
           "{N0}": S._f(min(n0, n1)), "{N1}": S._f(max(n0, n1)), "{Z0}": S._f(z0), "{Z1}": S._f(z1),
           "{SEED}": S._f(float(node.get("seed", 1))),
           "{MAT}": mat_of(node.get("mat", "epithelium")), "{NMAT}": mat_of(node.get("nuc_mat", "c1_nucleoplasma")),
           "{BMAT}": mat_of(node.get("bm_mat", "basement_membrane")), "{JMAT}": mat_of(node.get("junction_mat", "mol_membrane_protein"))}
    src = TPL
    for a, b in rep.items():
        src = src.replace(a, b)
    gen.tissue.append(src)
    return f"sdEpiTubo{k}({p})"


PRIMS = ("epi_tubo",)
