"""Orgánulos 3D procedurales (unidades del mundo: µm). Primer orgánulo: «mitochondrion».

Fundamento (ultraestructura por tomografía electrónica; Frey & Mannella 2000, Trends Biochem Sci 25:319;
Mannella 2006, Biochim Biophys Acta 1763:542; Cogliati et al. 2016, Trends Biochem Sci 41:261):
- túbulo de 0,5–1 µm de diámetro y 1–4 µm de longitud, curvado y con calibre irregular (no cápsula rígida);
- membrana externa y membrana interna de contorno separadas por un espacio intermembrana estrecho (~20 nm aquí);
- crestas LAMELARES (láminas huecas con espacio intracrestal de ~20–30 nm), mayoritariamente perpendiculares al eje
  largo pero con inclinación, separación y extensión IRREGULARES; unidas a la membrana de contorno por uniones de
  cresta estrechas (cuellos de ~20–40 nm), con borde libre ondulado; ninguna atraviesa la matriz de lado a lado.
- matriz más densa que el citosol (material translúcido propio).
Colores de convención. Para ver el interior: plano de corte del plano («cut») o sección declarada (`section`).
Nodo: {"prim":"mitochondrion","a":[..],"b":[..],"r":0.3,"bend":0.15,"cristae":11,"seed":3,"section":true,
       "mats":{"outer","inner","matrix"}}
"""

TPL = r"""
vec2 sdMito{K}(vec3 pw){
  vec3 A={A}, B={B}; vec3 ax=normalize(B-A); float L=length(B-A);
  vec3 u=normalize(cross(ax, abs(ax.y)<0.9?vec3(0.0,1.0,0.0):vec3(1.0,0.0,0.0))); vec3 v=cross(ax,u);
  vec3 pa=pw-A; float s=dot(pa,ax); vec2 yz=vec2(dot(pa,u),dot(pa,v));
  float sc=clamp(s,0.0,L)/L;
  yz-= {BEND}*{R}*vec2(sin(sc*3.1416*1.3+{SEED}), 0.6*sin(sc*3.1416*2.1+{SEED}*1.7));          // curvatura del túbulo
  float rr={R}*(1.0+0.10*sin(sc*9.0+{SEED}*2.3)+0.06*sin(sc*23.0+{SEED}))*(1.0-0.04*cos(atan(yz.y,yz.x)*3.0+sc*5.0)); // calibre irregular
  float dcap=length(vec2(max(abs(s-0.5*L)-0.5*L,0.0)*1.0, 0.0)+vec2(0.0,length(yz)))-rr;
  dcap=length(vec2(max(abs(s-0.5*L)-0.5*L,0.0), length(yz)))-rr;
  if(dcap>0.15) return vec2(dcap-0.05, {MO});
  float tm=0.0075;                                                        // ~7,5 nm por membrana
  float dOut=abs(dcap)-tm;
  float dIn=abs(dcap+0.03)-tm;                                            // membrana interna de contorno (EIM ~20 nm)
  float inner=dcap+0.03+tm;                                               // <0 dentro de la matriz
  float dC=1e9;
  float step=L/float({NC}); float i0=floor(s/step);
  for(int k=-1;k<=1;k++){ float id=i0+float(k); if(id<0.0||id>=float({NC})) continue;
    float h1=hash13(vec3(id,{SEED},1.0)), h2=hash13(vec3(id,{SEED},2.0)), h3=hash13(vec3(id,{SEED},3.0));
    float xc=(id+0.5+(h1-0.5)*0.55)*step;
    vec2 n2=vec2(cos(h2*6.283),sin(h2*6.283));                            // lado de anclaje de la cresta
    float tilt=(h3-0.5)*0.6;                                               // inclinación respecto al eje
    float w=s-xc-tilt*dot(yz,n2.yx*vec2(1.0,-1.0))-0.025*sin(dot(yz,vec2(19.0,13.0))+id);   // lámina ondulada
    float reach=rr*(0.75+0.35*h3);                                         // extensión: nunca cruza toda la matriz
    float free=dot(yz,-n2)-(reach-rr)-0.04*sin(atan(yz.y,yz.x)*5.0+id*3.0);  // borde libre ondulado
    float hw=mix(0.005, 0.014, smoothstep(-0.015,-0.07, inner));           // unión de cresta: el lumen se estrecha junto al contorno
    float plate=abs(abs(w)-hw)-tm;                                         // cresta hueca: dos membranas + espacio intracrestal
    float body=max(max(plate, free), inner+0.004);                         // dentro de la matriz
    dC=min(dC,body*0.7); }                                                 // 0,7: margen de Lipschitz (lámina ondulada e inclinada)
  float dMem=min(dIn, dC);
{SECTION}
  vec2 r=vec2(dOut,{MO});
  if(dMem<r.x) r=vec2(dMem,{MI});
  if(inner<r.x && {MATRIX}) r=vec2(max(inner+0.004, -dC-0.002), {MM});
  return r;
}
"""

SECTION = ("  float cut=dot(pw-0.5*(A+B), normalize(cross(ax,vec3(0.13,0.97,0.21))))-{SOFF};\n"
           "  dOut=max(dOut,cut); dMem=max(dMem,cut); inner=max(inner,cut);")


def emit(gen, node, p, mat_of, S):
    k = sum(1 for f in gen.molfields if "sdMito" in f)
    r = float(node.get("r", 0.3)); nc = int(node.get("cristae", 10))
    if not (0.1 <= r <= 0.8 and 2 <= nc <= 40):
        raise S.SceneError("mitochondrion: r ∈ [0,1, 0,8] µm y cristae ∈ [2, 40]")
    m = dict({"outer": "mito_outer_membrane", "inner": "mol_mito_matrix", "matrix": "mol_mito_matrix"}, **(node.get("mats") or {}))
    fn = (TPL.replace("{K}", str(k)).replace("{A}", S._v3(node["a"])).replace("{B}", S._v3(node["b"]))
          .replace("{R}", S._f(r)).replace("{BEND}", S._f(node.get("bend", 0.15))).replace("{SEED}", S._f(node.get("seed", 1)))
          .replace("{NC}", str(nc)).replace("{SECTION}", (SECTION if node.get("section", True) else "").replace("{SOFF}", S._f(float(node.get("section_offset", 0.0)) * r)))
          .replace("{MATRIX}", "true" if node.get("matrix", False) else "false")
          .replace("{MO}", mat_of(m["outer"])).replace("{MI}", mat_of(m["inner"])).replace("{MM}", mat_of(m["matrix"])))
    fn = fn.replace("sdMito" + str(k), f"sdMito{k}") 
    gen.molfields.append(fn); gen.mol = True; gen.crowd = True
    return f"sdMito{k}({p})"
