"""Biblioteca procedural de TEJIDO y MATRIZ EXTRACELULAR (directiva 9): campos SDF infinitos, recortados por regiones,
que generan en el shader miles de células y fibrillas sin nodos por objeto (coste ≈ independiente del número).

Primitivas (sólo datos; números validados; materiales de tablas fijas). Todas comparten la superficie basal
y = y0 + tisH(x, z; amp) — la membrana basal ondulada — para que epitelio, membrana y mesénquima encajen sin huecos
ni solapes:

  {"prim": "bm_sheet", "y0": 0, "amp": 1.2, "half": 0.25, "mat": "basement_membrane"}
      membrana basal continua (lámina) siguiendo tisH; sin teselas ni anillos.
  {"prim": "epi_field", "y0", "amp", "half", "height": 16, "spacing": 5.2, "gap": 0.12, "seed", "mat", "nuc_mat",
   "junction_mat", "box": [cx,cz,hx,hz]}
      epitelio cilíndrico (seudoestratificado): teselación de Voronoi 2D en xz (columnas poligonales irregulares que
      se tocan por sus caras laterales; hendidura intercelular = 2·gap), base sobre la membrana basal, ápice en cúpula,
      núcleos a alturas distintas, cinturón de uniones apicales (complejo de unión) con material propio.
  {"prim": "mesen_field", "y0", "amp", "half", "spacing": 11, "seed", "density": 0.8, "r": [2.4, 3.2], "gap": 0.25,
   "ceiling_gap": 1.2, "box": [cx,cy,cz,hx,hy,hz], "tunnels": [[ax,ay,az,bx,by,bz,r], …], "push": [slot, …],
   "push_r": 3.5, "fiber": {...}, "mat", "nuc_mat", "fiber_mat"}
      mesénquima: teselación de Voronoi 3D de centros con jitter; cada célula (soma irregular + 3 prolongaciones que se
      afinan) queda recortada por su región de Voronoi menos `gap` → las células NUNCA se interpenetran y, donde sus
      prolongaciones llegan a la cara común, se tocan (contactos célula-célula). Regiones vacías (density < 1) =
      espacios intersticiales más amplios. `push`: ranuras de segmentos animados (envolvente de una célula migratoria):
      desplazan los centros vecinos (el Voronoi se recalcula → las vecinas se deforman y se apartan) y recortan lo que
      quede dentro (aplanamiento por contacto, sin penetración). `tunnels`: cápsulas sin células (camino de cámara).
      "fiber": fibrillas de matriz (fibronectina/colágeno; grosor exagerado y declarado) en una rejilla girada con
      dirección preferente, recortadas por las células (terminan en la membrana: anclaje) y desviadas por la
      envolvente migratoria (no la atraviesan).
"""
from __future__ import annotations

import math
import re

TIS_COMMON = r"""
float tisH(vec2 q, float A){ return A*(0.6*sin(q.x*0.11+1.3)+0.5*sin(q.y*0.09+0.4)+0.25*sin((q.x+q.y)*0.21+2.0)); }
vec3 tisH3(vec3 id, float s){ vec3 q=fract((id+s)*vec3(0.1031,0.1030,0.0973)); q+=dot(q,q.yxz+33.33); return fract((q.xxy+q.yxx)*q.zyx); }
float tisSmax(float a, float b, float k){ float h=clamp(0.5-0.5*(b-a)/k,0.0,1.0); return mix(b,a,h)+k*h*(1.0-h); }
float tisSmin(float a, float b, float k){ float h=clamp(0.5+0.5*(b-a)/k,0.0,1.0); return mix(b,a,h)-k*h*(1.0-h); }
"""

BM_TPL = r"""
vec2 sdBM{K}(vec3 p){
  float d=(abs(p.y-({Y0}+tisH(p.xz,{AMP})))-{HALF})*0.95;
  if({HASENV}) d=tisSmax(d, -(tisEnv{K}(p)-{EGAP}), 0.5);     // abertura que rodea a la célula que la atraviesa
  return vec2(d,{MAT}); }
"""

EPI_TPL = r"""
vec2 sdEpi{K}(vec3 p, bool inclT){
  float yb={Y0}+tisH(p.xz,{AMP})+{HALF};                 // cara basal = cara superior de la membrana basal
  float yt={Y0}+{HEIGHT};
  float ebox=max(abs(p.x-{BX})-{BHX}, abs(p.z-{BZ})-{BHZ});
  float e=max(max(yb-p.y, p.y-yt-2.0), ebox); if(e>0.8) return vec2(e*0.9,{MAT});
  float denv=1e5; if({HASENV}) denv=tisEnv{K}(p); bool near=denv<{PUSHR}+2.0*{SP};
  vec2 g=p.xz/{SP}; vec2 i0=floor(g); vec2 C[9]; float d1=1e9; int k1=0;
  for(int j=0;j<9;j++){ vec2 id=i0+vec2(float(j%3-1),float(j/3-1));
    vec3 h=tisH3(vec3(id,{SEED}),{SEED});
    C[j]=(id+0.5+(h.xy-0.5)*{JIT})*{SP};
    if(near){ vec3 c3=tisPush{K}(vec3(C[j].x,{Y0}+{HEIGHT}*0.4,C[j].y),vec3(id,0.0)); C[j]=c3.xz; }
    float dd=dot(p.xz-C[j],p.xz-C[j]); if(dd<d1){ d1=dd; k1=j; } }
  float border=1e9;
  for(int j=0;j<9;j++){ if(j==k1) continue; vec2 dv=C[j]-C[k1]; float L=length(dv);
    border=min(border, dot(0.5*(C[j]+C[k1])-p.xz, dv/L)); }
  vec2 cid=i0+vec2(float(k1%3-1),float(k1/3-1)); vec3 h=tisH3(vec3(cid,{SEED}+3.0),{SEED});
  float top=yt-1.2*h.x+1.4*(1.0-clamp(d1/({SP}*{SP}*0.36),0.0,1.0));   // ápice en cúpula, altura irregular
  float ds=-(border-{GAP});
  float d=tisSmax(ds, max(yb-p.y, p.y-top), 0.5);
  d=max(d, ebox); float d0=d;
  if({HASENV}) d=tisSmax(d, -(denv-{EGAP}), 0.6);             // las columnas rodean a la CGP sin penetrarla
  float m={MAT};
  if(p.y>top-1.6 && border<{GAP}+0.32) m={JMAT};             // complejo de unión apical (cinturón)
  float yn=mix(yb+2.6, top-3.2, h.y);                         // seudoestratificado: núcleo a altura variable
  float dn=sdEllipsoid(vec3(p.x-C[k1].x, p.y-yn, p.z-C[k1].y), vec3(1.5,2.6,1.5)*(0.9+0.2*h.z));
  if(!{TRANS}||inclT){ if(dn<0.0 && d<d0+1e-3) m={NMAT}; return vec2(d,m); }
  return vec2(max(dn,ebox),{NMAT}); }
"""

ENV_TPL = r"""
float tisEnv{K}(vec3 p){ float d=1e5;
{ENV}
  return d; }
vec3 tisPush{K}(vec3 c, vec3 id){
{PUSH}
  return c; }
"""

MES_TPL = r"""
vec2 sdMes{K}(vec3 p, bool inclT){
  float ceil0={Y0}+tisH(p.xz,{AMP})-{HALF};
  float e=sdBox(p-{BC},{BB},0.0)-{EXT}; e=max(e, (p.y-ceil0)*0.9);
  if(e>1.0) return vec2(e,{MAT});
  float denv=tisEnv{K}(p); bool near=denv<{PUSHR}+2.0*{SP};      // el empuje sólo afecta a la vecindad
  vec3 g=p/{SP}; vec3 i0=floor(g); float d1=1e9, d2=1e9, d3=1e9; vec3 c1=vec3(0.0), c2=vec3(1e4), c3=vec3(2e4); vec3 cid=i0;
  for(int j=0;j<27;j++){ vec3 id=i0+vec3(float(j%3-1),float((j/3)%3-1),float(j/9-1));
    vec3 c=(id+0.5+(tisH3(id,{SEED})-0.5)*{JIT})*{SP}; if(near) c=tisPush{K}(c,id);
    float dd=dot(p-c,p-c);
    if(dd<d1){ d3=d2; c3=c2; d2=d1; c2=c1; d1=dd; c1=c; cid=id; } else if(dd<d2){ d3=d2; c3=c2; d2=dd; c2=c; } else if(dd<d3){ d3=dd; c3=c; } }
  // distancia a la frontera de Voronoi con los 2 vecinos más próximos (aprox. de F2−F1 refinada; error sólo en vértices)
  float border=min(dot(0.5*(c2+c1)-p, normalize(c2-c1)), dot(0.5*(c3+c1)-p, normalize(c3-c1)));
  float other=max(border+{GAP}, sqrt(d2)-{CEXT});            // cota para las demás células (más allá de su cara)
  vec3 hh=tisH3(cid,{SEED}+5.0);
  float dtun=1e5;
  bool alive=hh.x<{DENS} && sdBox(c1-{BC},{BB},0.0)<0.0 && c1.y<{Y0}+tisH(c1.xz,{AMP})-{HALF}-{CGAP}-1.5;
{TUN}
  float dcell=1e5; float m={MAT};
  if(alive){
    float r=mix({RMIN},{RMAX},hh.y);
    vec3 ax=normalize(tisH3(cid,{SEED}+41.0)-0.5+1e-3); vec3 u=normalize(cross(ax, abs(ax.y)<0.9?vec3(0,1,0):vec3(1,0,0))); vec3 v=cross(ax,u);
    vec3 l=p-c1; vec3 q=vec3(dot(l,ax),dot(l,u),dot(l,v));
    float d=sdEllipsoid(q, vec3(r*1.2, r*0.8, r*0.7));
    for(int j=0;j<4;j++){ float an=6.2831853*(hh.z+float(j)*0.25)+0.6*sin(float(j)*2.3+hh.x*9.0);
      vec3 pd=normalize(ax*cos(an)*1.3+u*sin(an)+v*(fract(hh.y*7.0+float(j)*0.37)-0.5)*1.4);
      float pl={PLEN}*(0.75+0.25*fract(hh.x*13.0+float(j)*0.61));
      d=tisSmin(d, sdRoundCone(l, pd*r*0.5, pd*pl, r*0.3, r*0.06), r*0.45); }
    d+=(vnoise(l/r*2.2+cid*3.1)-0.5)*r*0.2; float d0=d;
    d=tisSmax(d, -(border-{GAP}), 0.6); d=max(d, -(border-{GAP}));   // región de Voronoi: sin solapes; contacto redondeado
    d=max(d, p.y-(ceil0-{CGAP}));                             // bajo la membrana basal, con matriz entre ambas
    d=max(d, -(denv-{EGAP}));                                 // contacto con la célula migratoria: se aplana
    d=tisSmax(d, -dtun, 1.5);                                 // camino de cámara despejado
    float dn=sdEllipsoid(q-vec3(r*0.1,0.0,0.0), vec3(r*0.78, r*0.5, r*0.44));
    if(!{TRANS}||inclT){ dcell=d*0.8; if(dn<0.0 && d<d0+1e-3) m={NMAT}; }   // 0,8: el ruido de superficie eleva la constante de Lipschitz      // caras recortadas: citoplasma, nunca núcleo expuesto
    else { dcell=dn; m={NMAT}; }
  }
  vec2 res=vec2(min(dcell, other), m);
  if(dcell>other) res.y={MAT};
{FIBER}
  return res; }
"""

FIBER_TPL = r"""
  if(sdBox(p-{FBC},{FBB},0.0)<res.x) { // fibrillas de matriz: rejilla girada (eje x' = dirección preferente), filas desfasadas, recorte por células
    vec3 pw=p; if(denv<{FW}) { vec3 gq=vec3(tisEnv{K}(p+vec3(0.05,0,0))-denv, tisEnv{K}(p+vec3(0,0.05,0))-denv, tisEnv{K}(p+vec3(0,0,0.05))-denv);
      pw=p-normalize(gq+1e-5)*max(0.0,{FW}-max(denv,0.0))*0.55; }          // las fibras se apartan de la envolvente
    vec3 f={FR}*pw; vec3 fc=vec3({FL},{FS},{FS});
    vec3 rid=floor(f/fc); float sh=hash13(vec3(0.0,rid.yz)+{FSEED})*{FL}; f.x+=sh; vec3 id=floor(f/fc); vec3 l=f-(id+0.5)*fc;
    float dc=max(-sdBox(l, fc*0.5, 0.0),0.0)+{FS}*0.06;
    float df=dc; vec3 h=tisH3(id,{FSEED});
    vec3 cw=transpose({FR})*((id+0.5)*fc);
    bool ok=h.x<{FDENS} && cw.y<{Y0}+tisH(cw.xz,{AMP})-{HALF}-0.6 && sdBox(cw-{FBC},{FBB},0.0)<0.0;
{FTUN}
    if(ok && (!{FTRANS}||inclT)){
      float rr=mix({FRMIN},{FRMAX},h.y); float hl={FL}*(0.3+0.17*h.z); float ty=(h.x/{FDENS}-0.5)*0.6, tz=(fract(h.z*17.0)-0.5)*0.6;
      vec3 o=vec3(0.0,(h.z-0.5),(h.y-0.5))*2.0*max({FS}*0.5-hl*0.55-0.45-rr,0.0);
      vec3 q=l-o;
      q.y-=q.x*ty; q.z-=q.x*tz; q.y-=0.22*sin(q.x*0.7+h.z*6.28); q.z-=0.22*sin(q.x*0.55+h.y*6.28);
      df=min(sdCapsule(q, vec3(-hl,0,0), vec3(hl,0,0), rr)*0.66, dc);
    }
    df*=0.62;
    df=max(df, -(dcell-0.04)); df=max(df, -(denv-0.1));       // terminan en la membrana (anclaje), no la cruzan
    df=max(df, (p.y-(ceil0-0.3))*0.9); df=max(df, -dtun);
    if(df<res.x) res=vec2(df,{FMAT});
  }
"""

FIBER_MESH_TPL = r"""
  if(gShadowRay<{FSH} && sdBox(p-{FBC},{FBB},0.0)<res.x) { // RED fibrilar horneada (ecm_bake): haces + filamentos finos, conectada y ramificada
    vec3 pw=p; if(denv<{FW}) { vec3 gq=vec3(tisEnv{K}(p+vec3(0.05,0,0))-denv, tisEnv{K}(p+vec3(0,0.05,0))-denv, tisEnv{K}(p+vec3(0,0,0.05))-denv);
      pw=p-normalize(gq+1e-5)*max(0.0,{FW}-max(denv,0.0))*0.55; }          // la red se aparta de la envolvente migratoria
    float pc=exp(-max(dcell,0.0)/1.5)+0.8*exp(-max(ceil0-p.y,0.0)/1.2)+{PCE}*exp(-max(denv,0.0)/1.0);   // pericelular, bajo la MB y en contactos de la CGP
    vec3 qa={RA}*pw; qa.x*={ANI};
    vec2 a=texture({TXA}, qa*(1.0/{TA})).rg;
    float df=sqrt(max(a.x,0.0))-a.y*{FTHK}*(0.8+0.35*clamp(pc,0.0,1.0));     // haces enteros; {FTHK}: grosor relativo (fiber.thickness)
    if({FINE} && df<0.5 && pc>0.05){                                   // filamentos finos: matriz PERICELULAR, con nivel de detalle
      float fp=length(pw-uEye)*2.0*tan(radians(uFov)*0.5)/uRes.y;      // huella del píxel (µm)
      float fl=smoothstep(0.075,0.03,fp);
      if(fl>0.0){ vec3 qb={RB}*pw; vec2 b=texture({TXB}, qb*(1.0/{TB})).rg;
        float db=sqrt(max(b.x,0.0))-b.y*fl*clamp(pc,0.0,1.0)*smoothstep(0.5,0.2,df); df=tisSmin(df, db, 0.035); }   // se afinan hasta 0 en el borde de la región (sin caras de corte)
    }
    df*=0.9;
    float dm=denv+{FCUT};                                              // ≈ distancia a la membrana de la CGP (envolvente − holgura)
    df+=a.y*0.6*(1.0-smoothstep(0.0,0.35,dm));                         // se afinan al llegar a la membrana: sin franjas planas de corte
    df=max(df, -(dcell-0.02)); df=max(df, -dm);                        // terminan en la membrana (anclaje), no la cruzan
    df=max(df, (p.y-ceil0)*0.9); df=max(df, -dtun);
    if(df<res.x) res=vec2(df,{FMAT});
  }
"""


def _rot_any(seed):
    """Rotación fija «genérica» (oculta los ejes de la tesela periódica) → literal mat3 de GLSL."""
    import numpy as np
    q = np.random.default_rng(int(seed)).normal(size=4); q /= np.linalg.norm(q); w, x, y, z = q
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    return "mat3(" + ",".join(_f(v) for v in R.T.reshape(-1)) + ")"


def _f(x):
    """Literal GLSL de coma flotante (siempre con punto; negativos entre paréntesis)."""
    v = float(x)
    if not math.isfinite(v):
        raise TissueError("número no finito")
    t = f"{v:.6f}".rstrip("0")
    t = t + "0" if t.endswith(".") else t
    return f"({t})" if v < 0 else t


def _v3(v):
    return f"vec3({_f(v[0])},{_f(v[1])},{_f(v[2])})"


def _rot_to(d):
    """Matriz GLSL que lleva el mundo a un marco cuyo eje x' es la dirección d (columnas = filas de R)."""
    import numpy as np
    x = np.asarray(d, float); x /= np.linalg.norm(x)
    a = np.array([0, 1, 0]) if abs(x[1]) < 0.9 else np.array([1, 0, 0])
    y = np.cross(a, x); y /= np.linalg.norm(y); z = np.cross(x, y)
    R = np.stack([x, y, z])        # filas: f = R·p
    cols = R.T                     # mat3 de GLSL se rellena por columnas
    return "mat3(" + ",".join(_f(v) for v in cols.reshape(-1)) + ")"


class TissueError(ValueError):
    pass


def _rng(name, v, lo, hi):
    v = float(v)
    if not (lo <= v <= hi) or math.isnan(v):
        raise TissueError(f"{name} fuera de [{lo}, {hi}]")
    return v


def _env(gen, node, sp):
    """Funciones GLSL de la envolvente animada (ranuras de segmentos) → (código, reemplazos)."""
    slots = [int(s) for s in node.get("push", [])][:8]
    for s in slots:
        gen._slot(s, 24, "push"); gen.seg.add(s)
    pr = _rng("push_r", node.get("push_r", 3.5), 0.0, 20.0)
    env = "\n".join(f"  d=min(d, sdRoundCone(p,uSeg[{2 * s}].xyz,uSeg[{2 * s + 1}].xyz,uSeg[{2 * s}].w,uSeg[{2 * s + 1}].w));" for s in slots)
    push = "\n".join(
        f"  {{ vec3 a=uSeg[{2 * s}].xyz, b=uSeg[{2 * s + 1}].xyz; float rr=max(uSeg[{2 * s}].w,uSeg[{2 * s + 1}].w)+{_f(pr)};"
        f" vec3 ba=b-a; float hq=clamp(dot(c-a,ba)/max(dot(ba,ba),1e-6),0.0,1.0); vec3 w=c-(a+ba*hq); float L=length(w);"
        f" if(L<rr){{ vec3 n=L>1e-3?w/L:normalize(tisH3(id,7.0)-0.5); c+=n*min(rr-L,{_f(sp * 0.5)})*0.85; }} }}" for s in slots)
    return ENV_TPL.replace("{ENV}", env).replace("{PUSH}", push), {
        "{HASENV}": "true" if slots else "false", "{PUSHR}": _f(pr), "{EGAP}": _f(_rng("env_gap", node.get("env_gap", 0.3), 0.0, 5.0))}


def emit(gen, node, p, mat_of, trans):
    """→ (función GLSL, llamada). gen: GenV11 (registro de ranuras); mat_of: nombre → literal; trans: materiales translúcidos."""
    t = node["prim"]; k = len(gen.tissue)
    y0, amp, half = _rng("y0", node.get("y0", 0.0), -1e4, 1e4), _rng("amp", node.get("amp", 1.2), 0.0, 5.0), _rng("half", node.get("half", 0.25), 0.02, 3.0)
    base = {"{K}": str(k), "{Y0}": _f(y0), "{AMP}": _f(amp), "{HALF}": _f(half)}
    mat = node.get("mat")
    if t == "bm_sheet":
        efn, erep = _env(gen, node, 10.0)
        rep = dict(base, **erep, **{"{MAT}": mat_of(mat or "basement_membrane")})
        call = f"sdBM{k}({p})"; tpl = efn + BM_TPL
        tc = "true" if (mat or "basement_membrane") not in trans else "inclT"
        call = f"(({tc}) ? {call} : vec2(1e5,{rep['{MAT}']}))"
    elif t == "epi_field":
        bx = node.get("box", [0, 0, 60, 60])
        m = mat or "epithelium"
        sp = _rng("spacing", node.get("spacing", 5.2), 1.0, 40.0)
        efn, erep = _env(gen, node, sp)
        rep = dict(base, **erep, **{"{MAT}": mat_of(m), "{NMAT}": mat_of(node.get("nuc_mat", "c1_nucleoplasma")),
                            "{JMAT}": mat_of(node.get("junction_mat", "mol_membrane_protein")),
                            "{HEIGHT}": _f(_rng("height", node.get("height", 16.0), 2.0, 80.0)),
                            "{SP}": _f(sp),
                            "{GAP}": _f(_rng("gap", node.get("gap", 0.12), 0.0, 2.0)),
                            "{JIT}": _f(_rng("jitter", node.get("jitter", 0.85), 0.0, 1.0)),
                            "{SEED}": _f(node.get("seed", 1.0)), "{TRANS}": "true" if m in trans else "false",
                            "{BX}": _f(bx[0]), "{BZ}": _f(bx[1]), "{BHX}": _f(bx[2]), "{BHZ}": _f(bx[3])})
        call = f"sdEpi{k}({p},inclT)"; tpl = efn + EPI_TPL
    elif t == "mesen_field":
        m = mat or "mesen_cell"
        sp = _rng("spacing", node.get("spacing", 11.0), 2.0, 60.0)
        rmin, rmax = [float(x) for x in node.get("r", [2.4, 3.2])]
        if not (0 < rmin <= rmax <= sp * 0.35):
            raise TissueError("mesen_field: se requiere 0 < rmin ≤ rmax ≤ 0,35·spacing")
        box = node.get("box", [0, -30, 0, 60, 30, 60])
        bc, bb = _v3(box[:3]), _v3(box[3:6])
        plen = sp * _rng("proc_len", node.get("proc_len", 0.85), 0.2, 1.2)
        efn, erep = _env(gen, node, sp)
        tun = []
        for tb in (node.get("tunnels") or [])[:12]:
            if len(tb) != 7:
                raise TissueError("tunnels: [ax,ay,az,bx,by,bz,r]")
            tun.append(f"  if(sdCapsule(c1,{_v3(tb[:3])},{_v3(tb[3:6])},{_f(tb[6] + 3.0)})<0.0) alive=false;"
                       f" dtun=min(dtun, sdCapsule(p,{_v3(tb[:3])},{_v3(tb[3:6])},2.0));")
        ftun = [x.replace("c1,", "cw,").replace("alive", "ok").split(" dtun")[0] for x in tun]
        fib = ""
        fd = node.get("fiber")
        if fd and fd.get("kind") == "mesh":
            from .ecm_bake import PRESETS
            dens = _rng("fiber.density", fd.get("density", 0.6), 0.0, 1.0); lo = 0.62 - 0.5 * dens
            fib = (FIBER_MESH_TPL.replace("{RA}", _rot_to(fd.get("dir", [1, 0, 0]))).replace("{RB}", _rot_any(fd.get("seed", 3) + 17))
                   .replace("{ANI}", _f(1.0 / _rng("fiber.anisotropy", fd.get("anisotropy", 1.3), 1.0, 3.0)))
                   .replace("{TXA}", gen.tex("ecm", fd.get("preset", "haces"))).replace("{TXB}", gen.tex("ecm", "fina"))
                   .replace("{TA}", _f(PRESETS[fd.get("preset", "haces")]["tile"])).replace("{TB}", _f(PRESETS["fina"]["tile"]))
                   .replace("{FINE}", "true" if fd.get("fine", True) else "false").replace("{FSH}", _f(0.5 if fd.get("no_shadow", True) else 2.0))
                   .replace("{PCE}", _f(_rng("fiber.contact", fd.get("contact", 0.0), 0.0, 3.0))).replace("{FCUT}", _f(_rng("fiber.anchor", fd.get("anchor", -0.08), -0.5, 1.0))).replace("{FDLO}", _f(lo)).replace("{FDHI}", _f(lo + 0.28)).replace("{FSEED}", _f(fd.get("seed", 3.0)))
                   .replace("{FTHK}", _f(_rng("fiber.thickness", fd.get("thickness", 1.0), 0.3, 1.5)))
                   .replace("{FMAT}", mat_of(fd.get("mat", "ecm"))).replace("{FW}", _f(_rng("fiber.warp", fd.get("warp", 3.0), 0.0, 10.0)))
                   .replace("{FBC}", _v3(fd.get("box", box)[:3])).replace("{FBB}", _v3(fd.get("box", box)[3:6])))
        elif fd:
            fl, fs = _rng("fiber.length_cell", fd.get("cell_len", 9.0), 1.0, 60.0), _rng("fiber.cell", fd.get("cell", 4.0), 0.5, 20.0)
            frmin, frmax = [float(x) for x in fd.get("r", [0.1, 0.18])]
            if not (0 < frmin <= frmax <= fs * 0.12):
                raise TissueError("fiber: se requiere 0 < rmin ≤ rmax ≤ 0,12·cell")
            fib = (FIBER_TPL.replace("{FR}", _rot_to(fd.get("dir", [1, 0, 0]))).replace("{FL}", _f(fl)).replace("{FS}", _f(fs))
                   .replace("{FSEED}", _f(fd.get("seed", 3.0))).replace("{FDENS}", _f(_rng("fiber.density", fd.get("density", 0.5), 0.0, 1.0)))
                   .replace("{FRMIN}", _f(frmin)).replace("{FRMAX}", _f(frmax)).replace("{FMAT}", mat_of(fd.get("mat", "ecm")))
                   .replace("{FTRANS}", "true" if fd.get("mat", "ecm") in trans else "false").replace("{FW}", _f(_rng("fiber.warp", fd.get("warp", 3.0), 0.0, 10.0))).replace("{FTUN}", "\n".join(ftun))
                   .replace("{FBC}", _v3(fd.get("box", box)[:3])).replace("{FBB}", _v3(fd.get("box", box)[3:6])))
        rep = dict(base, **{"{MAT}": mat_of(m), "{NMAT}": mat_of(node.get("nuc_mat", "c1_nucleoplasma")), "{SP}": _f(sp),
                            "{SEED}": _f(node.get("seed", 1.0)), "{JIT}": _f(_rng("jitter", node.get("jitter", 0.8), 0.0, 1.0)),
                            "{DENS}": _f(_rng("density", node.get("density", 0.8), 0.0, 1.0)), "{RMIN}": _f(rmin), "{RMAX}": _f(rmax),
                            "{GAP}": _f(_rng("gap", node.get("gap", 0.25), 0.01, 3.0)), "{CGAP}": _f(_rng("ceiling_gap", node.get("ceiling_gap", 1.2), 0.0, 10.0)),
                            **erep, "{PLEN}": _f(plen),
                            "{CEXT}": _f(plen + rmax * 0.4), "{EXT}": _f(sp), "{BC}": bc, "{BB}": bb,
                            "{TRANS}": "true" if m in trans else "false", 
                            "{TUN}": "\n".join(tun), "{FIBER}": fib})
        call = f"sdMes{k}({p},inclT)"; tpl = efn + MES_TPL
    else:
        raise TissueError(f"primitiva de tejido '{t}' desconocida")
    src = tpl
    for _ in range(2):                   # 2 pasadas: los bloques insertados ({FIBER}) traen marcadores comunes
        for a, b in rep.items():
            src = src.replace(a, b)
    left = re.findall(r"\{[A-Z0-9]+\}", src)
    if left:
        raise TissueError(f"plantilla sin resolver: {left}")
    gen.tissue.append(src)
    return call


PRIMS = ("bm_sheet", "epi_field", "mesen_field")
