"""Sistema de endomembranas 3D procedural (unidades: µm). Recursos reutilizables: «golgi» y «er_sheets».

APARATO DE GOLGI (Ladinsky et al. 1999, J Cell Biol 144:1135 — tomografía electrónica de la cinta de Golgi;
Rambourg & Clermont 1990, Eur J Cell Biol 51:189; Klumperman 2011, Cold Spring Harb Perspect Biol 3:a005181):
- pila de 4–8 cisternas aplanadas, ~0,5–1,5 µm de diámetro, curvada (cara cis convexa, trans cóncava);
- lumen central muy estrecho (~15–30 nm) y bordes DILATADOS con contorno irregular;
- separación entre cisternas ~20–30 nm de citosol (paso de la pila ~50–60 nm);
- vesículas de 50–80 nm en los bordes (COPI); la cara trans tiende a ser más pequeña y fenestrada.
RETÍCULO ENDOPLASMÁTICO RUGOSO (Shibata et al. 2010, Cell 143:774; Terasaki et al. 2013, Cell 154:285;
Puhka et al. 2012, Mol Biol Cell 23:2424):
- láminas apiladas con lumen de ~50 nm, separadas ~0,1–0,3 µm en células secretoras;
- ribosomas (~25–30 nm) en la cara CITOSÓLICA, en hileras/espirales de polisomas, no en cuadrícula;
- láminas onduladas con bordes curvos. NO modelado aún: rampas helicoidales de Terasaki que conectan láminas.
Colores convencionales (declarar en pantalla). Grosor de membrana ~7,5 nm (tm).
"""

GOLGI = r"""
vec2 sdGolgi{K}(vec3 pw){
  vec3 C={C}, N=normalize({N}); vec3 u=normalize(cross(N, abs(N.y)<0.9?vec3(0.0,1.0,0.0):vec3(1.0,0.0,0.0))); vec3 v=cross(N,u);
  vec3 q=pw-C; float h=dot(q,N); vec2 xy=vec2(dot(q,u),dot(q,v)); float rho=length(xy); float th=atan(xy.y,xy.x);
  float Rmax={R}*1.25; float pitch={PITCH}; float n=float({NC});
  float dB=max(rho-Rmax, abs(h)-(0.5*n*pitch+0.15)); if(dB>0.12) return vec2(dB-0.04,{MG});
  float hc=h-rho*rho/(2.0*{RC});                                         // cisternas como casquetes (curvatura de la pila)
  float k0=clamp(floor(hc/pitch+0.5*n),0.0,n-1.0); float tm=0.0075;
  vec2 r=vec2(1e9,{MG});
  for(int j=-1;j<=1;j++){ float k=k0+float(j); if(k<0.0||k>n-1.0) continue;
    float f=k/max(n-1.0,1.0);                                            // 0 = cis, 1 = trans
    float rk={R}*(0.85+0.25*sin(3.1416*f))*(1.0-0.25*f*f);               // medial mayor; trans más pequeña
    float rkw=rk*(1.0+0.07*sin(th*5.0+k*1.9+{SEED})+0.04*sin(th*11.0-k*0.7));   // contorno irregular
    float hk=(k-0.5*(n-1.0))*pitch+0.006*sin(th*3.0+k);
    float t=mix(0.009,0.030,smoothstep(0.62*rkw,rkw,rho));               // lumen estrecho → borde dilatado
    vec2 w=vec2(rho-rkw, abs(hc-hk)-t);
    float dS=length(max(w,0.0))+min(max(w.x,w.y),0.0);                   // cisterna (sólido), borde redondeado
    float dM=abs(dS)-tm;
    // vesículas en el borde (COPI, ~60 nm): 7 por cisterna, ángulos pseudoaleatorios
    for(int m=0;m<7;m++){ float a=6.283*hash13(vec3(k,float(m),{SEED})); float rv=0.026+0.008*hash13(vec3(k,float(m),7.0));
      float rr=rkw+0.05+0.06*hash13(vec3(k,float(m),3.0)); float hv=hk+(hash13(vec3(k,float(m),5.0))-0.5)*pitch;
      vec3 pv=C+N*(hv+rr*rr/(2.0*{RC}))+u*(rr*cos(a))+v*(rr*sin(a));
      float dv=abs(length(pw-pv)-rv)-tm*0.9; if(dv<r.x) r=vec2(dv,{MV}); }
    if(dM<r.x) r=vec2(dM,{MG}); }
  r.x*=0.75; return r;                                                    // margen de Lipschitz (casquete + contorno)
}
"""

ER = r"""
vec2 sdER{K}(vec3 pw){
  vec3 C={C}, N=normalize({N}); vec3 u=normalize(cross(N, abs(N.y)<0.9?vec3(0.0,1.0,0.0):vec3(1.0,0.0,0.0))); vec3 v=cross(N,u);
  vec3 q=pw-C; float h=dot(q,N); vec2 xy=vec2(dot(q,u),dot(q,v));
  float n=float({NS}); float pitch={PITCH};
  float dB=max(length(xy)-{R}*1.2, abs(h)-(0.5*n*pitch+0.1)); if(dB>0.1) return vec2(dB-0.03,{ME});
  float wav=0.035*sin(xy.x*2.3+{SEED})*sin(xy.y*1.7-{SEED}*0.6);        // láminas onduladas
  float hw=h-wav; float k=clamp(floor(hw/pitch+0.5*n),0.0,n-1.0); float tm=0.0075;
  vec2 r=vec2(1e9,{ME});
  for(int j=-1;j<=1;j++){ float kk=k+float(j); if(kk<0.0||kk>n-1.0) continue;
    float hk=(kk-0.5*(n-1.0))*pitch; float th=atan(xy.y,xy.x);
    float re={R}*(0.8+0.2*hash13(vec3(kk,{SEED},1.0)))*(1.0+0.09*sin(th*4.0+kk*2.1)+0.05*sin(th*9.0+kk));
    vec2 w=vec2(length(xy)-re, abs(hw-hk)-0.025);                          // lumen ~50 nm
    float dS=length(max(w,0.0))+min(max(w.x,w.y),0.0); float dM=abs(dS)-tm;
    if(dM<r.x) r=vec2(dM,{ME});
    // ribosomas (~28 nm) en ambas caras citosólicas, en hileras curvas de polisomas (celda de 45 nm desplazada)
    for(int s=-1;s<=1;s+=2){ vec2 g=xy*vec2(1.0,1.0)+vec2(0.0,0.03*sin(xy.x*14.0+kk*3.0+float(s)));
      vec2 cid=floor(g/0.045); vec2 cc=(cid+0.5)*0.045; float pres=hash13(vec3(cid,kk*2.0+float(s)));
      float line=0.5+0.5*sin(cid.x*0.9+cid.y*1.7+kk);                     // agrupación en polisomas
      if(pres<0.25+0.55*line && length(cc)<re-0.02){
        vec3 pr=C+N*(hk+wav+float(s)*(0.025+tm+0.014))+u*cc.x+v*cc.y;
        float dr=length(pw-pr)-0.014; if(dr<r.x) r=vec2(dr,{MR}); } }
  }
  r.x*=0.7; return r;
}
"""


def emit(gen, node, p, mat_of, S):
    t = node["prim"]
    if t == "golgi":
        k = sum(1 for f in gen.molfields if "sdGolgi" in f)
        R = float(node.get("r", 0.6)); nc = int(node.get("cisternae", 6))
        if not (0.2 <= R <= 1.2 and 3 <= nc <= 9):
            raise S.SceneError("golgi: r ∈ [0,2, 1,2] µm y cisternae ∈ [3, 9]")
        m = dict({"membrane": "golgi_membrane", "vesicle": "vesicle_membrane"}, **(node.get("mats") or {}))
        fn = (GOLGI.replace("{K}", str(k)).replace("{C}", S._v3(node.get("c", [0, 0, 0]))).replace("{N}", S._v3(node.get("n", [0, 1, 0])))
              .replace("{R}", S._f(R)).replace("{NC}", str(nc)).replace("{PITCH}", S._f(float(node.get("pitch", 0.055))))
              .replace("{RC}", S._f(float(node.get("curv_r", 1.6)))).replace("{SEED}", S._f(node.get("seed", 1)))
              .replace("{MG}", mat_of(m["membrane"])).replace("{MV}", mat_of(m["vesicle"])))
        gen.molfields.append(fn); gen.mol = True
        return f"sdGolgi{k}({p})"
    k = sum(1 for f in gen.molfields if "sdER" in f)
    R = float(node.get("r", 1.0)); ns = int(node.get("sheets", 4))
    if not (0.3 <= R <= 3.0 and 1 <= ns <= 8):
        raise S.SceneError("er_sheets: r ∈ [0,3, 3] µm y sheets ∈ [1, 8]")
    m = dict({"membrane": "er_membrane", "ribosome": "mol_ribosome"}, **(node.get("mats") or {}))
    fn = (ER.replace("{K}", str(k)).replace("{C}", S._v3(node.get("c", [0, 0, 0]))).replace("{N}", S._v3(node.get("n", [0, 1, 0])))
          .replace("{R}", S._f(R)).replace("{NS}", str(ns)).replace("{PITCH}", S._f(float(node.get("pitch", 0.18))))
          .replace("{SEED}", S._f(node.get("seed", 1))).replace("{ME}", mat_of(m["membrane"])).replace("{MR}", mat_of(m["ribosome"])))
    gen.molfields.append(fn); gen.mol = True
    return f"sdER{k}({p})"
