"""Generador de GLSL a partir de una escena de DATOS (lista blanca de primitivas y operaciones).

Un nodo es un dict JSON. Ningún texto del documento llega al shader: sólo números validados (se emiten con
formato numérico) y nombres de materiales/operaciones que se buscan en tablas fijas.

Primitivas : sphere{c,r} · ellipsoid{c,r[3],rot} · capsule{a,b,r} · cone{a,b,ra,rb} · torus{c,R,r,rot}
             box{c,b[3],rot,round} · chain{pts[],radii[]} (tubo/cuerpo orgánico por conos redondeados)
             lattice{y,spacing,r,extent} (repetición de esferas: cabezas lipídicas)
             slab{y,h,extent} (lámina: colas lipídicas)
Operaciones: union · smooth{k} · subtract{k} · intersect · nest (la primera define la forma; las internas
             sólo dan material en cortes) · displace{amp,freq,speed} · shell{t}
Instancias : instances{group, kind}: poblaciones animadas desde la CPU (células, receptores…), con
             cuatro vec4 por instancia en uniforms.
Material   : `mat` en cualquier nodo (se hereda).
"""
from __future__ import annotations
import math
from .looks import INDEX

MAXI = 160         # instancias máximas por escena (4×160 vec4 uniformes: dentro del mínimo de GL 3.3)
KINDS = {"pgc": 0, "mesen": 1, "epi": 2, "rbc": 3, "receptor": 4, "ligand": 5, "phosphate": 6, "generic": 7,
         "pgc_c1": 8,  # Fase A.1: CGP C-1 (primer plano; reposo ↔ migración), opcional
         "pgc_c1_v2": 9}  # Fase A.5: C-1 refinada (opt-in; su código sólo se compila si la escena la usa)
PRIMS = {"sphere", "ellipsoid", "capsule", "cone", "torus", "box", "chain", "lattice", "slab", "volume"}
MAX_VOLUMES = 4  # Fase A.2: texturas 3D de distancia por escena (prototipo híbrido)
OPS = {"union", "smooth", "subtract", "intersect", "nest", "displace", "shell", "instances", "group", "beat"}
BEAT_RANGES = {"bpm": (30.0, 240.0), "amp": (0.0, 0.3), "time_scale": (0.05, 1.0), "offset": (0.0, 1.0), "systole": (0.15, 0.6)}
LIMIT_NODES = 600


class SceneError(ValueError):
    pass


def _f(x):
    x = float(x)
    if not math.isfinite(x) or abs(x) > 1e5:
        raise SceneError(f"número fuera de rango: {x}")
    return f"{x:.5f}" if x >= 0 else f"({x:.5f})"  # negativos entre paréntesis: evita «p.y--2.0» en GLSL


def _v3(v):
    if not (isinstance(v, (list, tuple)) and len(v) == 3):
        raise SceneError(f"se esperaba [x,y,z]: {v}")
    return f"vec3({_f(v[0])},{_f(v[1])},{_f(v[2])})"


def _rot(r):
    """Euler XYZ en grados → mat3 inversa (para llevar p al espacio local)."""
    if not r:
        return None
    ax, ay, az = [math.radians(float(a)) for a in r]
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    Rx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]; Ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]; Rz = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    mm = lambda A, B: [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    R = mm(Rz, mm(Ry, Rx)); RT = [[R[j][i] for j in range(3)] for i in range(3)]
    # GLSL mat3 es por columnas: mat3(c0, c1, c2); queremos q = RT * p
    cols = [[RT[r][c] for r in range(3)] for c in range(3)]
    return "mat3(" + ",".join(_f(x) for c in cols for x in c) + ")"


PRELUDE = r"""
float hash13(vec3 p){ p = fract(p*0.1031); p += dot(p, p.zyx+31.32); return fract((p.x+p.y)*p.z); }
float vnoise(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
  return mix(mix(mix(hash13(i),hash13(i+vec3(1,0,0)),f.x),mix(hash13(i+vec3(0,1,0)),hash13(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(hash13(i+vec3(0,0,1)),hash13(i+vec3(1,0,1)),f.x),mix(hash13(i+vec3(0,1,1)),hash13(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm3(vec3 p){ return 0.55*vnoise(p)+0.3*vnoise(p*2.03+7.1)+0.15*vnoise(p*4.1+3.3); }
float sdSphere(vec3 p, float r){ return length(p)-r; }
float sdEllipsoid(vec3 p, vec3 r){ float k0=length(p/r); float k1=length(p/(r*r)); return k0*(k0-1.0)/max(k1,1e-5); }
float sdCapsule(vec3 p, vec3 a, vec3 b, float r){ vec3 pa=p-a, ba=b-a; float h=clamp(dot(pa,ba)/dot(ba,ba),0.0,1.0); return length(pa-ba*h)-r; }
float sdRoundCone(vec3 p, vec3 a, vec3 b, float r1, float r2){
  vec3 ba=b-a; float l2=dot(ba,ba); float rr=r1-r2; float a2=l2-rr*rr; float il2=1.0/l2;
  vec3 pa=p-a; float y=dot(pa,ba); float z=y-l2; vec3 xv=pa*l2-ba*y; float x2=dot(xv,xv);
  float y2=y*y*l2; float z2=z*z*l2; float k=sign(rr)*rr*rr*x2;
  if(sign(z)*a2*z2>k) return sqrt(x2+z2)*il2-r2;
  if(sign(y)*a2*y2<k) return sqrt(x2+y2)*il2-r1;
  return (sqrt(x2*a2*il2)+y*rr)*il2-r1; }
float sdTorus(vec3 p, vec2 t){ vec2 q=vec2(length(p.xz)-t.x,p.y); return length(q)-t.y; }
float sdBox(vec3 p, vec3 b, float r){ vec3 q=abs(p)-b+r; return length(max(q,0.0))+min(max(q.x,max(q.y,q.z)),0.0)-r; }
vec2 U(vec2 a, vec2 b){ return a.x<b.x?a:b; }
vec2 SU(vec2 a, vec2 b, float k){ float h=clamp(0.5+0.5*(b.x-a.x)/k,0.0,1.0); return vec2(mix(b.x,a.x,h)-k*h*(1.0-h), h>0.5?a.y:b.y); }
vec2 SUB(vec2 a, vec2 b, float k){ if(k<=0.0) return vec2(max(a.x,-b.x),a.y);
  float h=clamp(0.5-0.5*(a.x+b.x)/k,0.0,1.0); return vec2(mix(a.x,-b.x,h)+k*h*(1.0-h), a.y); }
vec2 INTR(vec2 a, vec2 b){ return a.x>b.x?a:vec2(b.x,a.y); }
"""

INSTANCE_FN = r"""
uniform vec4 uI0[MAXI]; // pos.xyz, radio
uniform vec4 uI1[MAXI]; // dir.xyz (rumbo / eje), fase
uniform vec4 uI2[MAXI]; // motilidad, división 0..1, apoptosis 0..1, estado (unión/fosforilación)
uniform vec4 uI3[MAXI]; // tipo, material principal, material secundario, oculto(1)
vec2 instCell(vec3 p, int i, bool inclT){
  vec4 a=uI0[i], b=uI1[i], c=uI2[i], e=uI3[i];
  if(e.w>0.5) return vec2(1e5,0.0);
  vec3 q=p-a.xyz; float r=a.w; float L=length(q);
  int kind=int(e.x+0.5);
  float B = kind==4 ? 5.6 : (kind==1 ? 2.8 : (kind==0 ? 2.5 : (kind==8 ? 3.2 : 1.3)));  // radio envolvente por tipo
  if(L>r*(B+1.0)) return vec2(L-r*B,e.y); vec3 dir=normalize(b.xyz+vec3(1e-4)); float ph=b.w; float mot=c.x;
  vec2 res=vec2(1e5,e.y);
  if(kind==0){ // CGP: citoplasma translúcido con pseudópodo + núcleo opaco excéntrico + nucléolo
    float sep=r*0.95*c.y;
    vec3 q1=q-dir*sep, q2=q+dir*sep;
    float rr=r*(1.0-0.18*c.y)*(1.0-0.45*c.z);
    float d=sdEllipsoid(q1, vec3(rr*(1.0+0.18*mot), rr*0.92, rr));
    if(c.y>0.01) d=min(d, sdSphere(q2, rr));
    d+= (fbm3(q/r*2.2+ph)-0.5)*r*0.22;
    float pp=sdCapsule(q, vec3(0.0), dir*r*(1.0+0.9*mot*(0.6+0.4*sin(uTime*1.7+ph))), r*0.32);
    float k=r*0.45; float h=clamp(0.5+0.5*(pp-d)/k,0.0,1.0); d=mix(pp,d,h)-k*h*(1.0-h);
    if(c.z>0.01){ d+= c.z*r*0.5*(vnoise(q/r*5.0+ph*3.0)-0.4); }
    if(inclT) res=vec2(d,e.y);
    float dn=sdSphere(q-dir*r*(-0.18+0.95*c.y), r*0.46*(1.0-0.3*c.z));
    if(c.y>0.01) dn=min(dn, sdSphere(q+dir*r*0.95*c.y, r*0.42));
    res=U(res, vec2(dn, e.z));
  } else if(kind==8){ // CGP C-1 (Fase A.1). c.x = estado: 0 reposo (esférica) → 1 migración (polarizada)
    float m=clamp(c.x,0.0,1.0);
    vec3 up=normalize(cross(dir, vec3(0.0,1.0,0.0))+vec3(1e-3)); vec3 sd=cross(dir,up);
    vec3 l=vec3(dot(q,dir),dot(q,up),dot(q,sd));
    // cuerpo: esfera → elipsoide alargado en el eje de avance, con frente ancho y cola (urópodo) estrecha
    float d=sdEllipsoid(l-vec3(0.1*m*r,0.0,0.0), vec3(r*(1.0+0.3*m), r*(1.0-0.14*m), r*(1.0-0.1*m)));
    d=SU(vec2(d,0.0), vec2(sdCapsule(l, vec3(-0.3*r,0.0,0.0), vec3(-r*(0.9+0.5*m),0.0,0.0), r*(0.12+0.2*m)), 0.0), r*0.35*m).x;
    // pseudópodo frontal (lamelipodio redondeado) y filopodios finos, sólo en migración
    float pp=sdEllipsoid(l-vec3(r*(1.05+0.35*m),0.15*r*sin(uTime*1.1+ph),0.0), vec3(r*0.55, r*0.24, r*0.62))*m+(1.0-m)*1e3;
    d=SU(vec2(d,0.0), vec2(pp,0.0), r*0.3).x;
    for(int j=0;j<3;j++){ float an=float(j)*2.1+ph; vec3 tip=vec3(r*(1.6+0.25*sin(uTime*0.8+an)), r*0.5*cos(an), r*0.55*sin(an));
      d=min(d, sdCapsule(l, vec3(r*1.0,0.0,0.0), tip*(0.6+0.4*m), r*0.06)+(1.0-m)*1e3); }
    d+=(vnoise(q/r*3.0+ph)-0.5)*r*0.05;   // membrana: rugosidad mínima, sin moteado
#ifdef MULTICAPA
    if(inclT&&gPeel<1) res=vec2(d,e.y);   // capa 1: membrana plasmática
#else
    if(inclT) res=vec2(d,e.y);
#endif
    // núcleo grande y redondo (eucromático), desplazado hacia atrás en migración; 1-2 nucléolos prominentes
    vec3 nc=vec3(-0.22*m*r,0.0,0.0);
#ifdef MULTICAPA
    float dn=sdSphere(l-nc, r*0.56); if(inclT&&gPeel<2) res=U(res, vec2(dn, e.z));   // capa 2: envoltura nuclear
#else
    float dn=sdSphere(l-nc, r*0.56); res=U(res, vec2(dn, e.z));
#endif
    float dnu=min(sdSphere(l-nc-vec3(r*0.16,r*0.12,0.05*r), r*0.15), sdSphere(l-nc-vec3(-r*0.18,-r*0.1,-r*0.12), r*0.1));
    res=U(res, vec2(dnu, NUCLEOLUS_C1));
  } else if(kind==9){ // C-1 v2 (Fase A.5). c.x = estado 0 reposo → 1 migración; c.w = contacto con el tejido (0..1)
#ifdef C1V2
    float m=clamp(c.x,0.0,1.0); float cw=clamp(c.w,0.0,1.0);
    // A.6: ciclo migratorio opcional (c.y = extensión de la protrusión + 1, c.z = longitud posterior + 1; 0 = sigue a m)
    float xe=c.y>0.0 ? c.y-1.0 : m; float xr=c.z>0.0 ? c.z-1.0 : m;
    vec3 up=normalize(cross(dir, vec3(0.0,1.0,0.0))+vec3(1e-3)); vec3 sd=cross(dir,up);
    vec3 l=vec3(dot(q,dir),dot(q,up),dot(q,sd)); vec3 u=normalize(l+vec3(1e-4));
    // forma: elipsoide con modos de bajo orden ESTABLES por célula (fase ph; amplitud ≤ 4 % del radio): variabilidad
    // morfológica entre células, no ruido ni movimiento aleatorio. Sin moteado de superficie.
    float lob=0.035*(sin(2.0*atan(u.y,u.x)+ph)*(1.0-u.z*u.z)+0.6*sin(3.0*u.z+ph*1.7)*u.x);
    float d=sdEllipsoid(l-vec3(0.12*m*r,0.0,0.0), vec3(r*(1.0+0.32*m), r*(0.94-0.12*m), r*(0.97-0.08*m)))-lob*r;
    // polarización migratoria: urópodo posterior estrecho; frente con lamelipodio aplanado y pliegues de membrana
    d=SU(vec2(d,0.0), vec2(sdCapsule(l, vec3(-0.35*r,0.0,0.0), vec3(-r*(0.95+0.45*xr),0.0,0.0), r*(0.10+0.18*m)),0.0), r*0.4*m+1e-3).x;
    vec3 lf=l-vec3(r*(1.0+0.38*xe),0.0,0.0);
    float pp=sdEllipsoid(lf, vec3(r*0.5, r*0.2, r*0.72))+0.05*r*sin(l.z/r*9.0+uTime*1.3+ph)*m;
    d=mix(d, SU(vec2(d,0.0), vec2(pp,0.0), r*0.32).x, min(xe,1.0));
    for(int j=0;j<2;j++){ float an=float(j)*2.6+ph; vec3 tip=vec3(r*(1.17+0.38*xe+0.2*sin(uTime*0.8+an)), r*0.35*cos(an), r*0.6*sin(an));
      d=min(d, sdCapsule(l, vec3(r*1.0,0.0,0.0), tip, r*0.05)+(1.0-m)*1e3); }
    // contacto: la célula apoya en el tejido subyacente (−y del mundo) con una cara de contacto aplanada
    if(cw>0.0){ float fp=-q.y-r*(1.0-0.16*cw); float k2=r*0.25; float hh=clamp(0.5-0.5*(fp-d)/k2,0.0,1.0); d=mix(fp,d,hh)+k2*hh*(1.0-hh); }
#ifdef MULTICAPA
    if(inclT&&gPeel<1) res=vec2(d,e.y);   // capa 1: membrana plasmática
#else
    if(inclT) res=vec2(d,e.y);
#endif
    // núcleo grande, casi esférico (modos de bajo orden ≤ 3 %), posterior y algo alargado en migración
    vec3 nc=vec3(-r*(0.1+0.16*m)+0.04*r*sin(ph*2.1), r*(0.06+0.03*cos(ph*1.7)), 0.05*r*sin(ph)); vec3 ln=l-nc; vec3 un=normalize(ln+vec3(1e-4));
    float dn=sdEllipsoid(ln, vec3(r*(0.55+0.06*m), r*(0.53-0.03*m), r*0.54))-0.025*r*sin(2.0*atan(un.z,un.x)+ph*2.3)*(1.0-un.y*un.y);
#ifdef MULTICAPA
    if(inclT&&gPeel<2) res=U(res, vec2(dn, e.z));   // capa 2: envoltura nuclear
#else
    res=U(res, vec2(dn, e.z));
#endif
    // nucléolos: 1 o 2 según la célula (ph), tamaño y posición ilustrativos (NO universales); contorno irregular
    // (masa con lóbulos fusionados) en lugar de esferas perfectas
    float nn=fract(ph*0.37)>0.5 ? 2.0 : 1.0; float dnu=1e5;
    for(int j=0;j<2;j++){ if(float(j)>=nn) break; float a=ph*1.9+float(j)*2.4;
      vec3 cc=nc+vec3(r*0.2*cos(a), r*0.12*sin(a*1.3), r*0.16*sin(a)); float rr=r*(j==0?0.16:0.11);
      float dl=sdSphere(l-cc, rr);
      dl=SU(vec2(dl,0.0), vec2(sdSphere(l-cc-vec3(rr*0.7,rr*0.35,-rr*0.3), rr*0.62),0.0), rr*0.5).x;
      dl=SU(vec2(dl,0.0), vec2(sdSphere(l-cc-vec3(-rr*0.5,-rr*0.55,rr*0.4), rr*0.55),0.0), rr*0.5).x;
      dnu=min(dnu, dl); }
    res=U(res, vec2(dnu, NUCLEOLUS_C1V2));
#endif
  } else if(kind==1){ // célula mesenquimal estrellada
#ifdef ORGANICO
    // EP00 v3 · mesenquimal orgánica: soma aplanado e irregular, 3 prolongaciones que se afinan y se funden con el soma
    vec3 ax=normalize(vec3(cos(ph*1.3),0.25*sin(ph*2.1),sin(ph*1.3))); vec3 ay=normalize(cross(ax,vec3(0.0,1.0,0.0))+vec3(1e-3)); vec3 az=cross(ax,ay);
    vec3 l=vec3(dot(q,ax),dot(q,az),dot(q,ay));
    float d=sdEllipsoid(l, vec3(r*1.25, r*0.55, r*0.8));
    for(int j=0;j<3;j++){ float an=ph*2.3+float(j)*2.2; vec3 pd=normalize(vec3(cos(an),0.18*sin(an*1.7+ph),sin(an)));
      vec3 tip=pd*r*(2.6+0.6*sin(ph*3.1+float(j)))+vec3(0.0,0.15*r*sin(uTime*0.4+an),0.0);
      d=SU(vec2(d,0.0), vec2(sdRoundCone(l, pd*r*0.4, tip, r*0.34, r*0.05),0.0), r*0.45).x; }
    d+=(fbm3(q/r*2.5+ph)-0.5)*r*0.14;
    res=vec2(d, e.y);
#else
    float d=sdEllipsoid(q, vec3(r, r*0.7, r*0.8));
    for(int j=0;j<4;j++){ float an=ph+float(j)*1.6; vec3 pd=vec3(cos(an),sin(an*1.3)*0.6,sin(an));
      d=min(d, sdCapsule(q, vec3(0.0), pd*r*(2.0+0.4*sin(uTime*0.6+an)), r*0.16)); }
    res=vec2(d, e.y);
#endif
  } else if(kind==2){ // célula epitelial cilíndrica (eje = dir)
    vec3 up=dir; vec3 t1=normalize(cross(up, vec3(0.0,0.0,1.0)+vec3(1e-3))); vec3 t2=cross(up,t1);
    vec3 l=vec3(dot(q,t1),dot(q,up),dot(q,t2));
    res=vec2(sdBox(l, vec3(r*0.5, r*1.0, r*0.5), r*0.32)+(vnoise(q/r*3.0+ph)-0.5)*r*0.12, e.y);
    res=U(res, vec2(sdSphere(l-vec3(0.0,-r*0.45,0.0), r*0.3), e.z));
  } else if(kind==3){ // eritrocito bicóncavo
    vec3 up=dir; vec3 t1=normalize(cross(up, vec3(0.3,0.1,0.9))); vec3 t2=cross(up,t1);
    vec3 l=vec3(dot(q,t1),dot(q,up),dot(q,t2));
    float d=sdTorus(l, vec2(r*0.62, r*0.38)); d=min(d, sdEllipsoid(l, vec3(r*0.7,r*0.16,r*0.7)));
    res=vec2(d, e.y);
  } else if(kind==4){ // receptor transmembrana: 5 dominios Ig extracelulares + hélice TM + cinasa intracelular
    vec3 ax=dir; float tilt=c.w; float d=1e5; float dk=1e5;
    vec3 side=normalize(cross(ax, vec3(0.0,0.0,1.0)+vec3(1e-3)));
    for(int j=0;j<5;j++){ float s=float(j); vec3 cc=ax*(r*(1.2+s*0.95))+side*(sin(s*1.3+ph)*r*0.25 - tilt*r*s*0.12);
      d=min(d, sdEllipsoid(q-cc, vec3(r*0.42,r*0.5,r*0.42))); }
    d=min(d, sdCapsule(q, -ax*r*0.6, ax*r*0.8, r*0.16));
    dk=sdEllipsoid(q+ax*r*1.5+side*tilt*r*0.3, vec3(r*0.7,r*0.55,r*0.65));
    dk=min(dk, sdEllipsoid(q+ax*r*2.5+side*tilt*r*0.5, vec3(r*0.6,r*0.5,r*0.55)));
    res=U(vec2(d,e.y), vec2(dk,e.z));
  } else if(kind==5){ // ligando dímero (dos subunidades)
    vec3 s1=normalize(cross(dir, vec3(0.0,0.0,1.0)+vec3(1e-3)));
    float d=min(sdEllipsoid(q-s1*r*0.55, vec3(r*0.6,r*0.75,r*0.55)), sdEllipsoid(q+s1*r*0.55, vec3(r*0.6,r*0.75,r*0.55)));
    d+=(vnoise(q/r*4.0+ph)-0.5)*r*0.12; res=vec2(d,e.y);
  } else { // fosfato / partícula genérica
    res=vec2(sdSphere(q, r*(0.7+0.3*c.w)), e.y);
  }
  return res;
}
"""


class Gen:
    def __init__(self, translucent, peel=False):
        self.peel = peel  # Fase A.4: modo multicapa opt-in (las superficies translúcidas genéricas son la capa 1)
        self.lines = []; self.n = 0; self.nodes = 0; self.trans = translucent; self.groups = {}; self.used_inst = 0
        self.volumes = []  # Fase A.2: [(nombre, lo, hi)] → uniform sampler3D uVolK

    def var(self, expr):
        v = f"v{self.n}"; self.n += 1; self.lines.append(f"  vec2 {v} = {expr};"); return v

    def emit(self, node, mat="mesenchyme", p="p"):
        self.nodes += 1
        if self.nodes > LIMIT_NODES:
            raise SceneError(f"escena demasiado compleja (> {LIMIT_NODES} nodos)")
        if not isinstance(node, dict):
            raise SceneError("nodo inválido")
        mat = node.get("mat", mat)
        if mat not in INDEX:
            raise SceneError(f"material '{mat}' no existe (disponibles: {sorted(INDEX)})")
        mid = f"{INDEX[mat]}.0"
        tcond = "true" if mat not in self.trans else ("(inclT&&gPeel<1)" if self.peel else "inclT")
        if "rot" in node and node.get("prim") not in ("ellipsoid", "torus", "box"):
            pass
        if "prim" in node:
            t = node["prim"]
            if t not in PRIMS:
                raise SceneError(f"primitiva '{t}' desconocida ({sorted(PRIMS)})")
            q = p
            if node.get("c") is not None and t in ("sphere", "ellipsoid", "torus", "box"):
                q = f"({p}-{_v3(node['c'])})"
                R = _rot(node.get("rot"))
                if R:
                    q = f"({R}*{q})"
            if t == "sphere":
                d = f"sdSphere({q},{_f(node['r'])})"
            elif t == "ellipsoid":
                d = f"sdEllipsoid({q},{_v3(node['r'])})"
            elif t == "capsule":
                d = f"sdCapsule({p},{_v3(node['a'])},{_v3(node['b'])},{_f(node['r'])})"
            elif t == "cone":
                d = f"sdRoundCone({p},{_v3(node['a'])},{_v3(node['b'])},{_f(node['ra'])},{_f(node['rb'])})"
            elif t == "torus":
                d = f"sdTorus({q},vec2({_f(node['R'])},{_f(node['r'])}))"
            elif t == "box":
                d = f"sdBox({q},{_v3(node['b'])},{_f(node.get('round', 0))})"
            elif t == "chain":
                pts, rad = node["pts"], node["radii"]
                if len(pts) < 2 or len(pts) != len(rad) or len(pts) > 64:
                    raise SceneError("chain: 2–64 puntos con un radio por punto")
                parts = [f"sdRoundCone({p},{_v3(pts[i])},{_v3(pts[i + 1])},{_f(rad[i])},{_f(rad[i + 1])})" for i in range(len(pts) - 1)]
                v = self.var(f"vec2({parts[0]},{mid})")
                for x in parts[1:]:
                    k = node.get("k", 0)
                    v = self.var(f"SU({v},vec2({x},{mid}),{_f(k)})" if k else f"U({v},vec2({x},{mid}))")
                return self.var(f"({tcond}) ? {v} : vec2(1e5,{mid})")
            elif t == "lattice":
                sp = _f(node["spacing"]); ex = node.get("extent", [40, 40])
                d = (f"max(sdSphere(vec3(mod({p}.x+{sp}*0.5,{sp})-{sp}*0.5,{p}.y-({_f(node['y'])}),mod({p}.z+{sp}*0.5,{sp})-{sp}*0.5),"
                     f"{_f(node['r'])}), max(abs({p}.x)-{_f(ex[0])}, abs({p}.z)-{_f(ex[1])}))")
            elif t == "volume":  # Fase A.2: SDF precalculada (malla → rejilla) muestreada en una textura 3D
                from .volumes import meta
                m = meta(node["name"]); lo, hi = m["lo"], m["hi"]
                if node["name"] not in [x[0] for x in self.volumes]:
                    if len(self.volumes) >= MAX_VOLUMES:
                        raise SceneError(f"máximo {MAX_VOLUMES} volúmenes por escena")
                    self.volumes.append((node["name"], lo, hi))
                k = [x[0] for x in self.volumes].index(node["name"])
                d = f"sdVol({p},uVol{k},{_v3(lo)},{_v3(hi)})"
            elif t == "slab":
                ex = node.get("extent", [40, 40])
                d = f"sdBox({p}-vec3(0.0,{_f(node['y'])},0.0), vec3({_f(ex[0])},{_f(node['h'])},{_f(ex[1])}), {_f(node.get('round', 0.3))})"
            v = self.var(f"vec2({d},{mid})")
            return self.var(f"({tcond}) ? {v} : vec2(1e5,{mid})") if tcond != "true" else v
        op = node.get("op")
        if op not in OPS:
            raise SceneError(f"operación '{op}' desconocida ({sorted(OPS)})")
        if op == "instances":
            g = node["group"]; kind = node.get("kind", "generic")
            if kind not in KINDS:
                raise SceneError(f"tipo de instancia '{kind}' desconocido ({sorted(KINDS)})")
            cnt = int(node.get("max", 16))
            if cnt < 1 or self.used_inst + cnt > MAXI:
                raise SceneError(f"demasiadas instancias (máx. {MAXI} por escena)")
            s0 = self.used_inst; self.used_inst += cnt
            self.groups[g] = {"start": s0, "max": cnt, "kind": KINDS[kind], "mat": INDEX[mat],
                              "mat2": INDEX[node.get("mat2", "pgc_nucleus")]}
            acc = f"acc{self.n}"; self.n += 1
            b = node.get("bound")  # esfera envolvente opcional del grupo: si p está lejos, no se recorren las instancias
            pre = f"  vec2 {acc}=vec2(1e5,0.0);"
            loop = f"for(int i={s0};i<{s0 + cnt};i++){{ {acc}=U({acc}, instCell({p},i,inclT)); }}"
            if b:
                bd = f"sdSphere({p}-{_v3(b[:3])},{_f(b[3])})"
                self.lines.append(f"{pre} {{ float bd={bd}; if(bd>1.0) {acc}=vec2(bd,{INDEX[mat]}.0); else {{ {loop} }} }}")
            else:
                self.lines.append(f"{pre} {loop}")
            return acc
        kids = node.get("children", [])
        if op == "beat":  # Fase A: contracción temporal de un subárbol (latido). Sin hijos → error.
            if len(kids) != 1:
                raise SceneError("beat necesita exactamente un hijo")
            prm = {}
            for k, (lo, hi) in BEAT_RANGES.items():
                dv = {"bpm": 150.0, "amp": 0.12, "time_scale": 1.0, "offset": 0.0, "systole": 0.35}[k]
                x = float(node.get(k, dv))
                if not (lo <= x <= hi):
                    raise SceneError(f"beat.{k} fuera de rango [{lo}, {hi}]")
                prm[k] = x
            f = prm["bpm"] / 60.0 * prm["time_scale"]
            ph, sv, q = f"bp{self.n}", f"bs{self.n}", f"pb{self.n}"; self.n += 1
            sy = _f(prm["systole"])
            # fase del ciclo; sístole rápida (subida en el 30 % de la sístole) y relajación; s(t) ≤ 1
            self.lines.append(f"  float {ph}=fract(uTime*{_f(f)}-{_f(prm['offset'])});")
            if "rise" in node:  # EP00: subida de duración explícita (fracción del ciclo) → sin salto de un fotograma a 24 fps
                rs = float(node["rise"])
                if not (0.02 <= rs <= 0.5):
                    raise SceneError("beat.rise fuera de rango [0.02, 0.5]")
                rel = max(prm["systole"] * 1.6, rs + 0.25)
                self.lines.append(f"  float {sv}=1.0-{_f(prm['amp'])}*smoothstep(0.0,{_f(rs)},{ph})*(1.0-smoothstep({_f(rs)},{_f(rel)},{ph}));")
            else:
                self.lines.append(f"  float {sv}=1.0-{_f(prm['amp'])}*smoothstep(0.0,{sy}*0.3,{ph})*(1.0-smoothstep({sy}*0.3,{sy}*1.6,{ph}));")
            c = _v3(node.get("c", [0, 0, 0]))
            self.lines.append(f"  vec3 {q}={c}+({p}-{c})/{sv};")
            v = self.emit(kids[0], mat, q)
            return self.var(f"vec2({v}.x*{sv},{v}.y)")
        if op in ("displace", "shell"):
            if len(kids) != 1:
                raise SceneError(f"{op} necesita exactamente un hijo")
            c = self.emit(kids[0], mat, p)
            if op == "displace":
                amp, fr, spd = _f(node.get("amp", 1)), _f(node.get("freq", 0.1)), _f(node.get("speed", 0))
                # el ruido sólo se evalúa cerca de la superficie (aceleración sin cambiar la forma)
                return self.var(f"({c}.x>{amp}*3.0) ? {c} : vec2({c}.x+(fbm3({p}*{fr}+vec3(uTime*{spd}))-0.5)*2.0*{amp},{c}.y)")
            return self.var(f"vec2(abs({c}.x)-{_f(node['t'])},{c}.y)")
        if not kids:
            raise SceneError(f"{op} sin hijos")
        vs = [self.emit(k, mat, p) for k in kids]
        if op in ("union", "group"):
            v = vs[0]
            for x in vs[1:]:
                v = self.var(f"U({v},{x})")
            return v
        if op == "smooth":
            v = vs[0]
            for x in vs[1:]:
                v = self.var(f"SU({v},{x},{_f(node.get('k', 2))})")
            return v
        if op == "subtract":
            v = vs[0]
            for x in vs[1:]:
                v = self.var(f"SUB({v},{x},{_f(node.get('k', 0))})")
            return v
        if op == "intersect":
            v = vs[0]
            for x in vs[1:]:
                v = self.var(f"INTR({v},{x})")
            return v
        if op == "nest":  # forma = primer hijo; material = el hijo interno más profundo que contiene a p
            v = vs[0]
            out = self.var(f"{v}")
            for x in vs[1:]:
                self.lines.append(f"  if({x}.x<0.0 && {v}.x<0.0) {out}.y={x}.y;")
            return out
        raise SceneError(op)


VOL_FN = r"""
float sdVol(vec3 p, sampler3D T, vec3 lo, vec3 hi){
  vec3 q=(p-lo)/(hi-lo); vec3 c=clamp(q,0.002,0.998);
  float d=texture(T,c).r; vec3 e=(q-c)*(hi-lo);
  return d+length(e);   // fuera de la caja: distancia a la caja + valor del borde (cota inferior conservadora)
}
"""


def _resolve_ifdef(src, defined):
    """Resuelve en Python los bloques #ifdef NOMBRE/#else/#endif (MULTICAPA, C1V2): sin ellos el GLSL resultante es
    idéntico, carácter a carácter, al de versiones anteriores (las escenas existentes no cambian).
    `defined`: bool (sólo MULTICAPA, compatibilidad) o conjunto de nombres definidos."""
    if isinstance(defined, bool): defined = {"MULTICAPA"} if defined else set()
    out, keep = [], [True]
    for line in src.split("\n"):
        t = line.strip()
        if t.startswith("#ifdef "): keep.append(t[7:].strip() in defined); continue
        if t == "#else" and len(keep) > 1: keep[-1] = not keep[-1]; continue
        if t == "#endif" and len(keep) > 1: keep.pop(); continue
        if all(keep): out.append(line)
    return "\n".join(out)


def compile_scene_ex(root, translucent, multicapa=False, organico=False):
    """Como compile_scene, más la lista de volúmenes [(nombre, lo, hi)] que el renderer debe enlazar.
    multicapa (Fase A.4, opt-in): define MULTICAPA y la variable de pelado gPeel; sin él el código es idéntico."""
    g = Gen(set(translucent), peel=multicapa)
    v = g.emit(root)
    body = "\n".join(g.lines)
    vol = ""
    if g.volumes:
        vol = "".join(f"uniform sampler3D uVol{k};\n" for k in range(len(g.volumes))) + VOL_FN
    mc = "#define MULTICAPA\nint gPeel=0;\n" if multicapa else ""  # (las directivas ya se resolvieron en Python)
    defs = ({"MULTICAPA"} if multicapa else set()) | ({"ORGANICO"} if organico else set()) | ({"C1V2"} if any(gr["kind"] == KINDS["pgc_c1_v2"] for gr in g.groups.values()) else set())
    inst = _resolve_ifdef(INSTANCE_FN, defs)
    if "C1V2" not in defs:  # sin C-1 v2 en la escena: el bloque vacío desaparece → GLSL idéntico al anterior
        inst = inst.replace("  } else if(kind==9){ // C-1 v2 (Fase A.5). c.x = estado 0 reposo → 1 migración; c.w = contacto con el tejido (0..1)\n", "")
    else:
        inst = inst.replace("(kind==8 ? 3.2 : 1.3)", "(kind>=8 ? 3.2 : 1.3)")
    inst = inst.replace("NUCLEOLUS_C1V2", f"{INDEX['c1_nucleolo']}.0")
    # arrays de instancias al uso real (múltiplo de 8): límite de registros de uniformes en GPU NVIDIA
    code = mc + PRELUDE + "\nuniform float uTime;\n" + vol + inst.replace("MAXI", str(max(8, min(MAXI, -(-g.used_inst // 8) * 8)))).replace("NUCLEOLUS_C1", f"{INDEX['nucleolus_peach']}.0") + \
        f"\nvec2 mapS(vec3 p, bool inclT){{\n{body}\n  return {v};\n}}\n"
    return code, g.groups, g.nodes, g.volumes


def compile_scene(root, translucent):
    code, groups, nodes, _ = compile_scene_ex(root, translucent)
    return code, groups, nodes
