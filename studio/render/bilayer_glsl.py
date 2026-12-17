"""Primitiva «bilayer»: bicapa lipídica 3D con lípidos individuales (unidades: nm).

Modelo procedural con dimensiones de la literatura (no es una simulación de dinámica molecular):
- área por lípido ≈ 0,65 nm² (POPC/DOPC, ~30 °C) → rejilla con fluctuación de 0,81 nm de paso por hemicapa;
- distancia fosfato–fosfato D_HH ≈ 3,8–4,0 nm; núcleo hidrofóbico ≈ 2,7–3 nm; cabeza polar ≈ 0,8 nm de diámetro;
- dos colas acilo por fosfolípido; la insaturada (oleoílo, cis-Δ9) con un codo hacia la mitad de la cadena;
- colesterol (fracción declarable; ~30–40 % molar en membrana plasmática) como cuerpo rígido corto con OH pequeño
  en la interfaz;
- glicolípidos/glucocáliz solo en la hemicapa EXTERNA (asimetría: PC/SM/glucolípidos fuera, PS/PE dentro);
- proteínas transmembrana como haces de 7 hélices α (radio ≈ 0,5 nm, inclinadas, que atraviesan ≈ 4 nm): modelo de
  topología tipo GPCR, NO una estructura experimental concreta; los lípidos se excluyen de su huella.
- agitación térmica ilustrativa (oscilación lateral ±0,1 nm y vertical ±0,05 nm), MUY ralentizada respecto a la real.
Colores: convención declarada (las moléculas son menores que la longitud de onda de la luz).
Nodo: {"prim":"bilayer","c":[..],"rot":[..],"half":[hx,hz],"area_nm2":0.65,"chol":0.3,"glyco":0.08,"seed":1,
       "proteins":[[x,z,radio],…], "mats":{"head_out","head_in","tail","chol","glyco","protein"}}
"""
import math

TPL = r"""
vec2 sdBL{K}(vec3 pw){
  vec3 p={XF};
  float bb=sdBox(p, vec3({HX}+0.6, 3.6, {HZ}+0.6), 0.0); if(bb>0.8) return vec2(bb-0.2, {MT});
  float dP=1e9;
{PROT}
  float dH=1e9, dHi=1e9, dT=1e9, dC=1e9, dG=1e9;
  vec2 cid=floor(p.xz/{A});
  for(int L=0; L<2; L++){ float s = L==0 ? 1.0 : -1.0;
    if(s*p.y < -0.6) continue;                                   // la otra hemicapa queda lejos
    for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++){
      vec2 id=cid+vec2(float(i),float(j)); vec3 hs=vec3(id, s*13.0+{SEED});
      float h1=hash13(hs), h2=hash13(hs+7.1), h3=hash13(hs+19.3), h4=hash13(hs+31.7);
      vec2 c=(id+0.5+(vec2(h1,h2)-0.5)*{JIT})*{A};
      c+=0.10*vec2(sin(uTime*1.3+h3*40.0), cos(uTime*1.1+h4*40.0));
      if(abs(c.x)>{HX} || abs(c.y)>{HZ}) continue;                // lípidos enteros: nunca cortados por el borde
{EXCL}
      float yh=s*({YH}+0.05*sin(uTime*1.7+h1*30.0));
      vec3 head=vec3(c.x, yh, c.y);
      if(h3<{CHOL}){                                               // colesterol: anillo rígido + cola corta
        vec3 a=head-vec3(0.0,s*0.35,0.0); vec3 b=vec3(c.x+0.15*(h4-0.5), s*0.35, c.y);
        dC=min(dC, sdCapsule(p,a,b,0.27)); dC=min(dC, length(p-head+vec3(0.0,s*0.15,0.0))-0.17); continue; }
      float ang=h4*6.2831; vec2 o=0.21*vec2(cos(ang),sin(ang));
      vec3 t0=vec3(c.x+o.x, yh-s*0.45, c.y+o.y), t1=vec3(c.x-o.x, yh-s*0.45, c.y-o.y);
      vec3 e0=vec3(c.x+o.x*1.2+0.1*sin(uTime+h2*20.0), s*0.12, c.y+o.y*1.2);
      vec3 k1=vec3(c.x-o.x+0.28*cos(ang+1.3), s*0.95, c.y-o.y+0.28*sin(ang+1.3));   // codo cis-Δ9 (oleoílo)
      vec3 e1=vec3(c.x-o.x*0.6, s*0.12, c.y-o.y*0.6);
      dT=min(dT, min(sdCapsule(p,t0,e0,0.17), min(sdCapsule(p,t1,k1,0.17), sdCapsule(p,k1,e1,0.17))));
      float dh=length((p-head)*vec3(1.0,1.25,1.0))-{RH};
      if(s>0.0){ dH=mfSmin(dH,dh,0.18);
        if(h3>1.0-{GLY}){                                          // glucolípido: oligosacárido corto (3 residuos)
          vec3 g=head+vec3(0.0,0.3,0.0); for(int q=0;q<3;q++){ vec3 g2=g+vec3(0.22*sin(h1*9.0+float(q)*2.0), 0.36, 0.22*cos(h2*9.0+float(q)*1.7)); dG=mfSmin(dG,sdCapsule(p,g,g2,0.19),0.1); g=g2; } }
      } else dHi=mfSmin(dHi,dh,0.18);
    }
  }
  vec2 r=vec2(dT,{MT});
  if(dH<r.x) r=vec2(dH,{MHO}); if(dHi<r.x) r=vec2(dHi,{MHI}); if(dC<r.x) r=vec2(dC,{MC});
  if(dG<r.x) r=vec2(dG,{MG}); if(dP<r.x) r=vec2(dP,{MP});
  r.x=min(r.x, max(bb+0.2, 0.3));     // cota segura: fuera de la vecindad 3×3 (o sin lípidos cerca) el paso no salta
  return r;
}
"""

HELIX = ("  {{ vec3 q=p-vec3({X},0.0,{Z}); if(length(q.xz)<{R}+1.4){{ for(int h=0;h<7;h++){{ float a=float(h)*0.8976+{PH};"
         " vec2 hc={RB}*vec2(cos(a),sin(a)); vec2 tl=0.55*vec2(-sin(a),cos(a))*(mod(float(h),2.0)*2.0-1.0);"
         " vec3 A=vec3(hc.x-tl.x,-2.3,hc.y-tl.y), B=vec3(hc.x+tl.x,2.3,hc.y+tl.y);"
         " dP=min(dP, sdCapsule(q,A,B,0.52));"
         " if(h<6){{ float a2=float(h+1)*0.8976+{PH}; vec2 hn={RB}*vec2(cos(a2),sin(a2)); float yl=(mod(float(h),2.0)<0.5)?2.5:-2.5;"
         " dP=mfSmin(dP, sdCapsule(q, vec3(hc.x,yl,hc.y), vec3(hn.x,yl,hn.y), 0.42), 0.3); }} }} }} }}")


def emit(gen, node, p, mat_of, S):
    k = len(gen.molfields)
    area = float(node.get("area_nm2", 0.65))
    if not (0.4 <= area <= 1.0):
        raise S.SceneError("bilayer: area_nm2 fuera de [0,4, 1,0] nm²")
    A = math.sqrt(area)
    hx, hz = [float(x) for x in node.get("half", [15.0, 15.0])]
    if not (1 <= hx <= 200 and 1 <= hz <= 200):
        raise S.SceneError("bilayer: half fuera de rango")
    chol, gly = float(node.get("chol", 0.3)), float(node.get("glyco", 0.08))
    if not (0 <= chol <= 0.5 and 0 <= gly <= 0.3):
        raise S.SceneError("bilayer: chol ≤ 0,5 y glyco ≤ 0,3")
    prots = node.get("proteins", [])
    if len(prots) > 6:
        raise S.SceneError("bilayer: máximo 6 proteínas")
    m = dict({"head_out": "lipid_head", "head_in": "mol_pink", "tail": "lipid_tail", "chol": "mol_gold",
              "glyco": "mol_glyco", "protein": "mol_membrane_protein"}, **(node.get("mats") or {}))
    rot = node.get("rot"); R = S._rot(rot) if rot else None; c0 = S._v3(node.get("c", [0, 0, 0]))
    xf = f"({R}*(pw-{c0}))" if R else f"(pw-{c0})"
    prot = []; excl = []
    for n, (x, z, r) in enumerate(prots):
        rb = max(0.9, float(r) - 0.5)
        prot.append(HELIX.format(X=S._f(x), Z=S._f(z), R=S._f(r), RB=S._f(rb), PH=S._f(0.7 * n)))
        excl.append(f"      if(length(c-vec2({S._f(x)},{S._f(z)}))<{S._f(float(r) + 0.35)}) continue;")
    fn = (TPL.replace("{K}", str(k)).replace("{XF}", xf).replace("{HX}", S._f(hx)).replace("{HZ}", S._f(hz))
          .replace("{A}", S._f(A)).replace("{JIT}", S._f(0.35)).replace("{SEED}", S._f(node.get("seed", 1)))
          .replace("{YH}", S._f(1.95)).replace("{RH}", S._f(0.40)).replace("{CHOL}", S._f(chol)).replace("{GLY}", S._f(gly))
          .replace("{PROT}", "\n".join(prot)).replace("{EXCL}", "\n".join(excl))
          .replace("{MT}", mat_of(m["tail"])).replace("{MHO}", mat_of(m["head_out"])).replace("{MHI}", mat_of(m["head_in"]))
          .replace("{MC}", mat_of(m["chol"])).replace("{MG}", mat_of(m["glyco"])).replace("{MP}", mat_of(m["protein"])))
    gen.molfields.append(fn); gen.mol = True; gen.crowd = True
    return f"sdBL{k}({p})"
