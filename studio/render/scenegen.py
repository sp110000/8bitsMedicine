"""Generador de escena V11: amplía el compilador SDF de cine3d (misma lista blanca, mismos nodos) con primitivas
generales que necesitan los mundos moleculares y animados. Las escenas existentes compilan igual.

Nodos nuevos (sólo datos; números validados; materiales de tablas fijas):
  {"prim": "mvol", "name": <activo molecular>, "mats": [mat_etiqueta0, mat_etiqueta1, …]}
        superficie molecular etiquetada (data/molecular/<name>.json → caché .npz); el material sale de la etiqueta.
  {"prim": "mt_lattice", "name": "tubulin_ab_4hna", "mats": ["tubulin_alpha", "tubulin_beta"], "x0": a, "x1": b,
   "radius": 11.2, "rise": -0.946, "period": 8.2, "n_pf": 13, "seam_pf": 6}
        microtúbulo: repetición helicoidal del dímero (eje local +x = extremo +). Red B con costura.
  {"op": "rigid", "slot": k, "bound": r, "children": [...]}
        sólido rígido animado: el renderer fija por fotograma la transformación mundo→local de la ranura k.
  {"op": "xform", "c": [x,y,z], "rot": [rx,ry,rz], "scale": s, "children": [...]}   transformación estática.
  {"prim": "seg", "slot": j}            cono redondeado con extremos animados (uniformes).
  {"prim": "coil", "slot": j, "pitch": 14.0, "rh": 0.5}   hélice superenrollada de dos hélices α (modelo).
  {"prim": "molfield", "cell": 30, "rmin": 4, "rmax": 9, "density": 0.8, "seed": 1, "jitter": 1,
   "kinds": {"globular": 0.6, "complex": 0.3, "fibrous": 0.0, "ribosome": 0.1}, "palette": [mat…], "ribosome_mat": mat,
   "masks": [{"shape": "ellipsoid"|"box", "c": [..], "r"|"b": [..], "keep": "inside"|"outside"|"band",
              "margin": m, "offset": o, "width": w}]}
        campo de macromoléculas (paisaje molecular mesoescalar): una molécula por celda de una rejilla con
        hash; la máscara decide sobre el CENTRO de cada molécula, así que ninguna queda cortada.
  {"prim": "actin", "a": [x,y,z], "b": [x,y,z], "mat": m}   filamento de actina: hélice de subunidades
        (subida 2,75 nm, giro −166,6°, radio 2,6 nm; unidades nm).
"""
from __future__ import annotations

import math

from ..cine3d import sdf as S
from ..cine3d.looks import INDEX
from . import dna_glsl as DNA
from . import tissue_glsl as TIS
from . import cell_glsl as CELL

MAX_MVOL = 6
MAX_RIG = 24
MAX_SEG = 24

MV_FN = r"""
vec2 sdMV(vec3 p, sampler3D T, vec3 lo, vec3 hi, float pad){
  vec3 q=(p-lo)/(hi-lo); vec3 c=clamp(q,0.0,1.0); float de=length((q-c)*(hi-lo));
  if(de>pad) return vec2(de+0.5*pad, 0.0);           // lejos de la caja: cota barata (no muestrea la textura)
  vec4 s=texture(T,c); return vec2(s.r+de, s.g); }
// etiqueta de material junto a la superficie: argmax de indicadores suavizados por etiqueta (interpolación lineal sin
// franjas de etiquetas intermedias ni escalones de vóxel). A: etiquetas 0–3, B: 4–7.
float mvLab(vec3 p, sampler3D A, vec3 lo, vec3 hi){ vec3 c=clamp((p-lo)/(hi-lo),0.0,1.0); vec4 a=texture(A,c);
  float l=0.0, m=a.r; if(a.g>m){m=a.g;l=1.0;} if(a.b>m){m=a.b;l=2.0;} if(a.a>m){m=a.a;l=3.0;} return l; }
float mvLab8(vec3 p, sampler3D A, sampler3D B, vec3 lo, vec3 hi){ vec3 c=clamp((p-lo)/(hi-lo),0.0,1.0); vec4 a=texture(A,c); vec4 b=texture(B,c);
  float l=0.0, m=a.r; if(a.g>m){m=a.g;l=1.0;} if(a.b>m){m=a.b;l=2.0;} if(a.a>m){m=a.a;l=3.0;}
  if(b.r>m){m=b.r;l=4.0;} if(b.g>m){m=b.g;l=5.0;} if(b.b>m){m=b.b;l=6.0;} if(b.a>m){m=b.a;l=7.0;} return l; }
"""

MT_FN = r"""
vec2 sdMT(vec3 p, sampler3D T, vec3 lo, vec3 hi, float R, float rise, float per, float x0, float x1, float npf, float seam, float m0, float m1){
  float rho=length(p.yz);
  float db=max(abs(rho-R)-4.5, max(x0-p.x, p.x-x1)-1.0);
  if(db>0.8) return vec2(db, m0);
  float dA=6.2831853/npf; float k0=floor(atan(p.z,p.y)/dA);
  vec2 best=vec2(1e5,m0);
  for(int j=0;j<2;j++){
    float k=k0+float(j); float kk=mod(k+seam, npf); float a=k*dA; float c=cos(a), s=sin(a);
    vec3 q=vec3(p.x-kk*rise, c*p.y+s*p.z-R, -s*p.y+c*p.z);
    float n=floor(q.x/per+0.5); float n2=n+(q.x-n*per>0.0?1.0:-1.0);
    for(int i=0;i<2;i++){ float nn=i==0?n:n2; float xc=nn*per+kk*rise;
      if(xc<x0||xc>x1) continue;
      vec2 v=sdMV(vec3(q.x-nn*per,q.y,q.z), T, lo, hi, 0.6);
      best=U(best, vec2(v.x, v.y<0.5?m0:m1)); } }
  return best; }
"""

SEG_FN = r"""
uniform vec4 uSeg[2*NSEG];
float sdCoil(vec3 p, vec4 A, vec4 B, float pitch, float rh){
  vec3 a=A.xyz; vec3 ba=B.xyz-a; float L=max(length(ba),1e-4); vec3 ax=ba/L;
  vec3 pa=p-a; float s0=dot(pa,ax); float s=clamp(s0,0.0,L);
  float db=length(pa-ax*s)-(rh+A.w); if(db>0.6) return db;
  vec3 u=normalize(cross(ax, abs(ax.y)<0.9?vec3(0.0,1.0,0.0):vec3(1.0,0.0,0.0))); vec3 v=cross(ax,u);
  vec3 c=a+ax*s; float ph=-6.2831853*s/pitch+B.w; float d=1e5;
  for(int k=0;k<2;k++){ float hp=ph+float(k)*3.1415927; d=min(d, length(p-(c+rh*(cos(hp)*u+sin(hp)*v)))-A.w); }
  return d; }
"""

RIG_UNI = "uniform mat4 uRig[NRIG]; uniform float uRigV[NRIG];\n"

CROWD_FN = r"""
uniform vec4 uCamClear;   // burbuja sin macromoléculas alrededor de la cámara (xyz, radio): nunca dentro de un objeto
float sdCrowd(vec3 p, float cell, float rmin, float rmax, float dens, float seed){
  vec3 id=floor(p/cell); vec3 l=p-(id+0.5)*cell;
  float h=hash13(id+seed); float dcell=-sdBox(l, vec3(cell*0.5), 0.0);   // distancia al borde de la celda (cota)
  if(h>dens) return max(dcell, cell*0.05)+0.0;
  float r=mix(rmin,rmax,hash13(id*1.7+seed+3.1)); float j=cell*0.5-r*1.4;
  vec3 o=(vec3(hash13(id+seed+11.0),hash13(id+seed+23.0),hash13(id+seed+37.0))-0.5)*2.0*max(j,0.0);
  if(length((id+0.5)*cell+o-uCamClear.xyz)<uCamClear.w+r) return max(dcell, cell*0.05);
  vec3 q=l-o; vec3 ax=normalize(vec3(hash13(id+5.0),hash13(id+9.0),hash13(id+13.0))-0.5+1e-3);
  float d=sdEllipsoid(q, vec3(r, r*0.78, r*0.9))+(vnoise(q/r*2.2+id)-0.5)*r*0.35;
  d=min(d, sdSphere(q-ax*r*0.75, r*0.55)+(vnoise(q/r*3.0+id*2.0)-0.5)*r*0.2);
  return min(d, max(dcell, cell*0.05)); }
"""


MOL_FN = r"""
float mfSmin(float a, float b, float k){ float h=clamp(0.5+0.5*(b-a)/k,0.0,1.0); return mix(b,a,h)-k*h*(1.0-h); }
vec3 mfDir(vec3 id, float s){ return normalize(vec3(hash13(id+s),hash13(id+s+17.0),hash13(id+s+29.0))-0.5+1e-3); }
float sdActin(vec3 p, vec3 a, vec3 b, float rise, float tw, float R, float rb){
  vec3 ba=b-a; float L=max(length(ba),1e-4); vec3 ax=ba/L; vec3 pa=p-a; float s=dot(pa,ax);
  float db=length(pa-ax*clamp(s,0.0,L))-(R+rb); if(db>1.0) return db;
  vec3 u=normalize(cross(ax, abs(ax.y)<0.9?vec3(0.0,1.0,0.0):vec3(1.0,0.0,0.0))); vec3 v=cross(ax,u);
  float n0=floor(s/rise+0.5); float d=1e5; float nmax=floor(L/rise);
  for(int i=-2;i<=2;i++){ float n=n0+float(i); if(n<0.0||n>nmax) continue; float an=n*tw;
    d=min(d, length(pa-ax*(n*rise)-R*(cos(an)*u+sin(an)*v))-rb); }
  return d; }
"""

MOLFIELD_TPL = r"""
vec2 sdMF{K}(vec3 p){
  float cell={CELL}; float gap=cell*0.1;
{PRE}
  vec3 pl={XF}; vec3 id=floor(pl/cell); vec3 l=pl-(id+0.5)*cell;
  // cota: cada molécula ocupa su celda con un margen «gap» → ninguna vecina está a menos de (distancia a la cara + gap)
  float dcell=max(-sdBox(l, vec3(cell*0.5), 0.0), 0.0)+gap;
  if(hash13(id+{SEED})>{DENS}) return vec2(dcell,{M0});
  vec3 cc={XFI};   // centro de la molécula en coordenadas del mundo (las máscaras son del mundo)
{MASKS}
  if(length(cc-uCamClear.xyz)<uCamClear.w+{RMAX}*1.6) return vec2(dcell,{M0});
  float r=mix({RMIN},{RMAX},hash13(id*1.7+{SEED}+3.1)); float j=max(cell*0.5-gap-r*1.55,0.0)*{JIT};
  vec3 o=(vec3(hash13(id+{SEED}+11.0),hash13(id+{SEED}+23.0),hash13(id+{SEED}+37.0))-0.5)*2.0*j;
  vec3 q=l-o; vec3 ax=mfDir(id,{SEED}+5.0);
  float k=hash13(id+{SEED}+61.0); float d; float m;
  if(k<{WRIB}){
    d=sdEllipsoid(q+ax*r*0.18, vec3(r*0.95,r*0.8,r*0.88));
    d=mfSmin(d, sdEllipsoid(q-ax*r*0.7, vec3(r*0.66,r*0.45,r*0.72)), r*0.1); m={MRIB};
  } else if(k<{WRIB}+{WFIB}){
    d=sdCapsule(q, -ax*r*0.95, ax*r*0.95, r*0.4)+sin(dot(q,ax)/r*7.0)*r*0.06; m={PAL};
  } else if(k<{WRIB}+{WFIB}+{WCPX}){
    d=1e5; for(int i=0;i<4;i++){ vec3 dd=mfDir(id,{SEED}+71.0+float(i)*13.0); d=mfSmin(d, sdSphere(q-dd*r*0.55, r*0.5), r*0.16); }
    m={PAL};
  } else {
    d=sdEllipsoid(q, vec3(r, r*0.8, r*0.9)); d=mfSmin(d, sdSphere(q-ax*r*0.68, r*0.52), r*0.2); m={PAL};
  }
  d+=(vnoise(q/r*3.2+id)-0.5)*r*0.24;
  return vec2(min(d,dcell), m); }
"""


def _label_expr(lab, mats):
    """[m0] → m0 · [m0, m1, m2] → (lab<0.5?m0:(lab<1.5?m1:m2))"""
    return _nest(lab, mats, 0)


def _nest(lab, mats, i):
    if i == len(mats) - 1:
        return mats[i]
    return f"({lab}<{i + 0.5:.1f}?{mats[i]}:{_nest(lab, mats, i + 1)})"


class GenV11(S.Gen):
    def __init__(self, translucent):
        super().__init__(translucent)
        self.mvols = []          # [(name, lo, hi)]
        self.mv_labels = {}      # nombre → nº de etiquetas usadas (> 1: texturas de etiqueta suavizada)
        self.rig = set(); self.seg = set(); self.coil = False; self.mt = False; self.crowd = False
        self.mol = False; self.molfields = []     # funciones GLSL generadas (una por campo molecular)
        self.tissue = []                           # funciones GLSL de tejido (studio/render/tissue_glsl.py)
        self.dna = []; self.dna_slots = {}         # ADN B por polilínea animada (studio/render/dna_glsl.py)
        self.tex3d = []                            # cachés de geometría horneadas: [(uniforme, (fuente, preajuste))]
        self.cellfns = []                          # células orgánicas v2 (studio/render/cell_glsl.py)
        self.cellvol = None                        # célula volumétrica protagonista: {"mat", "k"}

    def tex(self, source, preset):
        """Registra una textura 3D horneada (p. ej. ('ecm', 'haces')) → nombre del uniforme sampler3D."""
        for u, sp in self.tex3d:
            if sp == (source, preset):
                return u
        u = f"uTX{len(self.tex3d)}"; self.tex3d.append((u, (source, preset)))
        return u

    def _mv(self, name):
        from ..molecular.surface import card
        c = card(name)
        if name not in [x[0] for x in self.mvols]:
            if len(self.mvols) >= MAX_MVOL:
                raise S.SceneError(f"máximo {MAX_MVOL} activos moleculares por escena")
            self.mvols.append((name, c["lo"], c["hi"]))
        return [x[0] for x in self.mvols].index(name), c

    def _mat(self, m):
        if m not in INDEX:
            raise S.SceneError(f"material '{m}' no existe")
        return f"{INDEX[m]}.0"

    def _block(self, child, mat, q):
        """Emite `child` en un bloque propio y devuelve (líneas, variable)."""
        start = len(self.lines); v = self.emit(child, mat, q)
        body = self.lines[start:]; del self.lines[start:]
        return body, v

    def emit(self, node, mat="mesenchyme", p="p"):
        if not isinstance(node, dict):
            raise S.SceneError("nodo inválido")
        t, op = node.get("prim"), node.get("op")
        mat = node.get("mat", mat)
        if t in ("mvol", "mt_lattice", "seg", "coil", "crowd") or op in ("rigid", "xform"):
            self.nodes += 1
            if self.nodes > S.LIMIT_NODES:
                raise S.SceneError("escena demasiado compleja")
            mid = self._mat(mat)
        if t == "mvol":
            k, c = self._mv(str(node["name"]))
            mats = [self._mat(m) for m in node.get("mats", [mat])]
            v = f"mv{self.n}"; self.n += 1
            self.lines.append(f"  vec2 {v}=sdMV({p},uMV{k},{S._v3(c['lo'])},{S._v3(c['hi'])},{S._f(node.get('pad', 0.6))});")
            if len(mats) > 1:
                nl = min(8, len(mats)); self.mv_labels[str(node["name"])] = max(nl, self.mv_labels.get(str(node["name"]), 0))
                lab = (f"mvLab8({p},uML{k}a,uML{k}b,{S._v3(c['lo'])},{S._v3(c['hi'])})" if nl > 4 else
                       f"mvLab({p},uML{k}a,{S._v3(c['lo'])},{S._v3(c['hi'])})")
                self.lines.append(f"  if({v}.x<0.35) {v}.y={lab};")
            return self.var(f"vec2({v}.x, {_label_expr(v + '.y', mats)})")
        if t == "mt_lattice":
            k, c = self._mv(str(node.get("name", "tubulin_ab_4hna")))
            from ..molecular.assets import MT
            m0, m1 = [self._mat(m) for m in node.get("mats", ["tubulin_alpha", "tubulin_beta"])]
            prm = [node.get("radius", MT["radius_nm"]), node.get("rise", MT["rise_per_pf_nm"]), node.get("period", MT["period_nm"]),
                   node["x0"], node["x1"], node.get("n_pf", MT["n_pf"]), node.get("seam_pf", 6)]
            if not (5 <= int(prm[5]) <= 17):
                raise S.SceneError("mt_lattice: n_pf fuera de [5, 17]")
            self.mt = True
            q = p
            if node.get("c") is not None or node.get("rot"):
                q = f"({p}-{S._v3(node.get('c', [0, 0, 0]))})"
                R = S._rot(node.get("rot"))
                if R:
                    q = f"({R}*{q})"
            return self.var(f"sdMT({q},uMV{k},{S._v3(c['lo'])},{S._v3(c['hi'])},{','.join(S._f(x) for x in prm)},{m0},{m1})")
        if t == "molfield":
            return self._molfield(node, p)
        if t == "mitochondrion":
            from . import organelle_glsl as OG
            self.nodes += 1
            return self.var(OG.emit(self, node, p, self._mat, S))
        if t == "epi_tubo":
            from . import corte_glsl as CG
            self.nodes += 1
            try:
                return self.var(CG.emit(self, node, p, self._mat, S))
            except CG.CorteError as e:
                raise S.SceneError(str(e))
        if t in ("golgi", "er_sheets"):
            from . import endomembrana_glsl as EM
            self.nodes += 1
            return self.var(EM.emit(self, node, p, self._mat, S))
        if t == "bilayer":
            from . import bilayer_glsl as BL
            self.nodes += 1
            return self.var(BL.emit(self, node, p, self._mat, S))
        if t == "dna_path":
            self.nodes += 1
            try:
                call = DNA.emit(self, node, self._mat)
            except ValueError as e:
                raise S.SceneError(str(e))
            self.mol = True
            return self.var(call)
        if t in CELL.PRIMS:
            self.nodes += 1
            try:
                call = CELL.emit(self, node, p, self._mat, self.trans)
            except TIS.TissueError as e:
                raise S.SceneError(str(e))
            return self.var(call)
        if t in TIS.PRIMS:
            self.nodes += 1
            try:
                call = TIS.emit(self, node, p, self._mat, self.trans)
            except TIS.TissueError as e:
                raise S.SceneError(str(e))
            self.mol = True
            return self.var(call)
        if t == "actin":
            mid = self._mat(mat); self.mol = True; self.crowd = True
            return self.var(f"vec2(sdActin({p},{S._v3(node['a'])},{S._v3(node['b'])},2.75,-2.9077,{S._f(node.get('R', 2.6))},"
                            f"{S._f(node.get('rb', 2.7))}),{mid})")
        if t == "crowd":
            cell, rmin, rmax = float(node.get("cell", 30.0)), float(node.get("rmin", 2.0)), float(node.get("rmax", 6.0))
            dens, seed = float(node.get("density", 0.5)), float(node.get("seed", 1.0))
            if not (0 < rmin <= rmax < cell / 2.8 and 0 <= dens <= 1):
                raise S.SceneError("crowd: se requiere 0 < rmin ≤ rmax < cell/2,8 y densidad en [0, 1]")
            self.crowd = True
            d = f"sdCrowd({p},{S._f(cell)},{S._f(rmin)},{S._f(rmax)},{S._f(dens)},{S._f(seed)})"
            for e in node.get("exclude", [])[:6]:      # esferas [x,y,z,r]: zonas sin apiñamiento (sujeto del plano)
                d = f"max({d}, -(length({p}-{S._v3(e[:3])})-{S._f(e[3])}))"
            for e in node.get("exclude_x_cyl", [])[:4]:  # cilindros paralelos a x [y,z,r] (p. ej. alrededor de un microtúbulo)
                d = f"max({d}, -(length({p}.yz-vec2({S._f(e[0])},{S._f(e[1])}))-{S._f(e[2])}))"
            box = node.get("box")                       # caja [cx,cy,cz,hx,hy,hz] que limita la población
            if box:
                d = f"max({d}, sdBox({p}-{S._v3(box[:3])},{S._v3(box[3:6])},0.0))"
            return self.var(f"vec2({d},{mid})")
        if t == "seg":
            j = int(node["slot"]); self._slot(j, MAX_SEG, "seg"); self.seg.add(j)
            return self.var(f"vec2(sdRoundCone({p},uSeg[{2 * j}].xyz,uSeg[{2 * j + 1}].xyz,uSeg[{2 * j}].w,uSeg[{2 * j + 1}].w),{mid})")
        if t == "coil":
            j = int(node["slot"]); self._slot(j, MAX_SEG, "coil"); self.seg.add(j); self.coil = True
            pitch, rh = float(node.get("pitch", 14.0)), float(node.get("rh", 0.5))
            if not (1.0 <= pitch <= 100.0 and 0.05 <= rh <= 5.0):
                raise S.SceneError("coil: pitch/rh fuera de rango")
            return self.var(f"vec2(sdCoil({p},uSeg[{2 * j}],uSeg[{2 * j + 1}],{S._f(pitch)},{S._f(rh)}),{mid})")
        if op == "rigid":
            j = int(node["slot"]); self._slot(j, MAX_RIG, "rigid"); self.rig.add(j)
            kids = node.get("children", [])
            if len(kids) != 1:
                raise S.SceneError("rigid necesita exactamente un hijo (use union dentro)")
            q = f"pr{self.n}"; acc = f"rg{self.n}"; self.n += 1
            body, v = self._block(kids[0], mat, q)
            b = node.get("bound")
            head = f"  vec2 {acc}=vec2(1e5,{mid}); if(uRigV[{j}]>0.5){{ vec3 {q}=(uRig[{j}]*vec4({p},1.0)).xyz;"
            if b:
                head += f" float bd{acc}=length({q})-{S._f(b)}; if(bd{acc}>0.6) {acc}=vec2(bd{acc},{mid}); else {{"
                tail = f"  {acc}={v}; }} }}"
            else:
                tail = f"  {acc}={v}; }}"
            self.lines.append(head); self.lines.extend(body); self.lines.append(tail)
            return acc
        if op == "xform":
            kids = node.get("children", [])
            if not kids:
                raise S.SceneError("xform sin hijos")
            s = float(node.get("scale", 1.0))
            if not (1e-3 <= s <= 1e3):
                raise S.SceneError("xform.scale fuera de rango")
            q = f"px{self.n}"; self.n += 1
            R = S._rot(node.get("rot"))
            expr = f"({p}-{S._v3(node.get('c', [0, 0, 0]))})"
            if R:
                expr = f"({R}*{expr})"
            self.lines.append(f"  vec3 {q}={expr}/{S._f(s)};")
            child = kids[0] if len(kids) == 1 else {"op": "union", "children": kids}
            v = self.emit(child, mat, q)
            return self.var(f"vec2({v}.x*{S._f(s)},{v}.y)")
        if op == "bound":
            # V11: volumen envolvente (caja c ± b): fuera de él se devuelve la distancia a la caja (cota inferior
            # conservadora, válida para el trazado); dentro se evalúan los hijos. Acelera escenas con muchas
            # primitivas pequeñas (células, fibras) sin cambiar la forma.
            kids = node.get("children") or []
            if not kids:
                raise S.SceneError("bound sin hijos")
            child = kids[0] if len(kids) == 1 else {"op": "union", "children": kids}
            c, bb = node.get("c", [0, 0, 0]), node.get("b")
            if not bb or min(bb) <= 0:
                raise S.SceneError("bound necesita b > 0")
            margin = float(node.get("margin", 0.5))
            body, v = self._block(child, mat, p)
            acc = f"bv{self.n}"; self.n += 1
            self.lines.append(f"  vec2 {acc}=vec2(sdBox({p}-{S._v3(c)},{S._v3(bb)},0.0),{self._mat(mat)}); if({acc}.x<{S._f(margin)}){{")
            self.lines.extend(body); self.lines.append(f"  {acc}={v}; }}")
            return acc
        if op == "nest":
            # V11: material por región sin exigir que el punto esté DENTRO de la forma: el trazador se detiene a
            # |d| < eps·t, a veces fuera por una fracción de eps, y el `nest` heredado (cine3d) caía entonces al
            # material de la forma. Las regiones internas deciden; la forma (primer hijo) sólo da la distancia.
            kids = node.get("children") or []
            if not kids:
                raise S.SceneError("nest sin hijos")
            vs = [self.emit(k, mat, p) for k in kids]
            out = self.var(f"{vs[0]}")
            for x in vs[1:]:
                self.lines.append(f"  if({x}.x<0.0) {out}.y={x}.y;")
            return out
        return super().emit(node, mat, p)

    def _molfield(self, node, p):
        cell, rmin, rmax = float(node.get("cell", 30.0)), float(node.get("rmin", 4.0)), float(node.get("rmax", 9.0))
        dens, seed, jit = float(node.get("density", 0.8)), float(node.get("seed", 1.0)), float(node.get("jitter", 1.0))
        if not (0 < rmin <= rmax <= cell * 0.26 and 0 <= dens <= 1 and 0 <= jit <= 1):
            raise S.SceneError("molfield: se requiere 0 < rmin ≤ rmax ≤ 0,26·cell (la molécula cabe en su celda con margen), "
                               "densidad y jitter en [0, 1]")
        if len(self.molfields) >= 20:
            raise S.SceneError("máximo 20 campos moleculares por escena")
        kinds = dict({"globular": 0.6, "complex": 0.3, "ribosome": 0.1}, **(node.get("kinds") or {}))
        tot = sum(max(0.0, float(v)) for v in kinds.values()) or 1.0
        wrib, wcpx = float(kinds.get("ribosome", 0)) / tot, float(kinds.get("complex", 0)) / tot
        wfib = float(kinds.get("fibrous", 0)) / tot
        pal = [self._mat(m) for m in (node.get("palette") or ["cytosol_crowder"])[:8]]
        mrib = self._mat(node.get("ribosome_mat", "mol_ribosome" if "mol_ribosome" in INDEX else "cytosol_crowder"))
        hp = f"hash13(id+{S._f(seed)}+91.0)*{len(pal)}.0"
        palx = pal[-1]
        for i in range(len(pal) - 2, -1, -1):
            palx = f"({hp}<{i + 1}.0?{pal[i]}:{palx})"
        masks, pre = [], []
        pad = cell        # cada molécula queda dentro de su celda: a ≤ 0,87·celda de su centro
        for mk in (node.get("masks") or [])[:16]:
            c = S._v3(mk.get("c", [0, 0, 0]))
            box = mk.get("shape", "ellipsoid") == "box"
            if box:
                d = f"sdBox(cc-{c},{S._v3(mk['b'])},0.0)"
            else:
                d = f"sdEllipsoid(cc-{c},{S._v3(mk['r'])})"
            # salida temprana sobre p (el campo es infinito: sin esto el trazador avanza media celda por paso)
            if mk.get("keep") == "inside":
                e = (f"sdBox(p-{c},{S._v3([x + pad for x in mk['b']])},0.0)" if box else
                     f"sdEllipsoid(p-{c},{S._v3([x + pad for x in mk['r']])})*0.8")
                pre.append(f"  {{ float e={e}; if(e>0.0) return vec2(e+gap,{{M0}}); }}")
            elif mk.get("keep", "outside") == "outside":
                dp = f"sdBox(p-{c},{S._v3(mk['b'])},0.0)" if box else f"sdEllipsoid(p-{c},{S._v3(mk['r'])})*0.8"
                pre.append(f"  {{ float e=-({dp})-{S._f(pad)}; if(e>0.0) return vec2(e+gap,{{M0}}); }}")
            elif mk.get("keep") == "band":
                dp = f"sdBox(p-{c},{S._v3(mk['b'])},0.0)" if box else f"sdEllipsoid(p-{c},{S._v3(mk['r'])})"
                w = float(mk.get("width", cell * 0.5)) + pad
                pre.append(f"  {{ float e=(abs({dp}-{S._f(mk.get('offset', 0.0))})-{S._f(w)})*0.8; if(e>0.0) return vec2(e+gap,{{M0}}); }}")
            keep, mg = mk.get("keep", "outside"), S._f(mk.get("margin", 0.0))
            if keep == "inside":
                cond = f"{d}>-{mg}"
            elif keep == "outside":
                cond = f"{d}<{mg}"
            elif keep == "band":
                cond = f"abs({d}-{S._f(mk.get('offset', 0.0))})>{S._f(mk.get('width', cell * 0.5))}"
            else:
                raise S.SceneError("molfield: keep debe ser inside | outside | band")
            masks.append(f"  if({cond}) return vec2(dcell,{pal[0]});")
        k = len(self.molfields)
        # rejilla girada (por defecto, ángulos derivados de la semilla): las filas de la repetición no se alinean
        # con la cámara ni con los ejes de la escena
        rot = node.get("rot") or [(37.0 * seed + 11.0) % 360.0, (53.0 * seed + 23.0) % 360.0, (71.0 * seed + 41.0) % 360.0]
        R = S._rot(rot); c0 = S._v3(node.get("c", [0, 0, 0]))
        xf = f"({R}*(p-{c0}))" if R else f"(p-{c0})"
        xfi = f"(transpose({R})*((id+0.5)*cell)+{c0})" if R else f"((id+0.5)*cell+{c0})"
        fn = (MOLFIELD_TPL.replace("{XFI}", xfi).replace("{XF}", xf).replace("{K}", str(k)).replace("{CELL}", S._f(cell)).replace("{SEED}", S._f(seed))
              .replace("{PRE}", "\n".join(pre)).replace("{DENS}", S._f(dens)).replace("{M0}", pal[0]).replace("{MASKS}", "\n".join(masks))
              .replace("{RMIN}", S._f(rmin)).replace("{RMAX}", S._f(rmax)).replace("{JIT}", S._f(jit))
              .replace("{WRIB}", S._f(wrib)).replace("{WFIB}", S._f(wfib)).replace("{WCPX}", S._f(wcpx)).replace("{MRIB}", mrib).replace("{PAL}", palx))
        self.molfields.append(fn); self.mol = True; self.crowd = True
        return self.var(f"sdMF{k}({p})")

    @staticmethod
    def _slot(j, mx, what):
        if not (0 <= j < mx):
            raise S.SceneError(f"{what}: ranura {j} fuera de [0, {mx})")


def compile_v11(root, translucent, organico=False):
    """→ (código GLSL con mapS, generador). Mismo preludio e instancias que cine3d."""
    g = GenV11(set(translucent))
    v = g.emit(root)
    body = "\n".join(g.lines)
    vol = ""
    if g.volumes:
        vol = "".join(f"uniform sampler3D uVol{k};\n" for k in range(len(g.volumes))) + S.VOL_FN
    mv = ""
    if g.mvols:
        mv = "".join(f"uniform sampler3D uMV{k};\n" for k in range(len(g.mvols)))
        for k, (name, _lo, _hi) in enumerate(g.mvols):
            nl = g.mv_labels.get(name, 0)
            if nl > 1:
                mv += f"uniform sampler3D uML{k}a;\n" + (f"uniform sampler3D uML{k}b;\n" if nl > 4 else "")
        mv += MV_FN + (MT_FN if g.mt else "")
    extra = (RIG_UNI.replace("NRIG", str(max(g.rig) + 1)) if g.rig else "") + (SEG_FN.replace("NSEG", str(MAX_SEG)) if g.seg else "") + \
        (CROWD_FN if g.crowd else "") + (MOL_FN + "".join(g.molfields) if g.mol else "") + \
        (TIS.TIS_COMMON + "".join(g.tissue) if g.tissue else "") + ((DNA.COMMON + "".join(g.dna)) if g.dna else "")
    defs = ({"ORGANICO"} if organico else set()) | ({"C1V2"} if any(gr["kind"] == S.KINDS["pgc_c1_v2"] for gr in g.groups.values()) else set())
    inst = S._resolve_ifdef(S.INSTANCE_FN, defs)
    if "C1V2" not in defs:
        inst = inst.replace("  } else if(kind==9){ // C-1 v2 (Fase A.5). c.x = estado 0 reposo → 1 migración; c.w = contacto con el tejido (0..1)\n", "")
    else:
        inst = inst.replace("(kind==8 ? 3.2 : 1.3)", "(kind>=8 ? 3.2 : 1.3)")
    inst = inst.replace("NUCLEOLUS_C1V2", f"{INDEX['c1_nucleolo']}.0")
    tx = "".join(f"uniform sampler3D {u};\n" for u, _ in g.tex3d)
    extra = tx + extra + ((TIS.TIS_COMMON if not g.tissue else "") + "".join(g.cellfns) if g.cellfns else "")
    code = S.PRELUDE + "\nuniform float uTime;\n" + vol + mv + extra + \
        inst.replace("MAXI", str(max(8, min(S.MAXI, -(-g.used_inst // 8) * 8)))).replace("NUCLEOLUS_C1", f"{INDEX['nucleolus_peach']}.0") + \
        f"\nvec2 mapS(vec3 p, bool inclT){{\n{body}\n  return {v};\n}}\n"
    return code, g
