"""EP00 · activos científicos del prólogo (sustituyen a las tarjetas de previsualización del animatic v1).

Entidades esquemáticas (no reconstrucciones de un espécimen) construidas con las primitivas SDF existentes:

- disco_embrionario   disco embrionario ≈ 2-3 semanas: epiblasto, hipoblasto, línea primitiva, amnios, saco vitelino,
                      pedículo de fijación y alantoides; zona de origen de las CGP INFERIDA (no observada en humanos).
- embrion_raton       embrión de ratón ≈ E9,5, esquema (modelo animal: nunca se usa el maestro humano para un ratón).
- placa_cultivo       placa de cultivo con agregados de células humanas (modelo celular humano, in vitro).
- nube_incertidumbre  volumen translúcido que marca lo que no se conoce (registro 6: vacío, no contenido inventado).
- cromatina_c1        fibras de cromatina dentro del núcleo de C-1 (geometría del núcleo idéntica a la del shader C1V2).

Fuentes: Sadler, Langman 15.ª ed. esp. (disco embrionario, línea primitiva, saco vitelino, alantoides);
Schoenwolf et al., Larsen 6.ª ed.; Roelen & Chuva de Sousa Lopes, Phil Trans R Soc B 2022 (origen inferido,
modelos animales y celulares); Tang et al., Cell 2015 (desmetilación en CGP humanas).
"""
from __future__ import annotations
import math
import numpy as np

VERSION = "1.0"
REFS = {
    "langman": "Sadler TW. Langman. Embriología médica. 15.ª ed. esp. Wolters Kluwer; 2023",
    "larsen": "Schoenwolf GC et al. Larsen's Human Embryology. 6th ed. Elsevier; 2021",
    "roelen": "Roelen BAJ, Chuva de Sousa Lopes SM. Phil Trans R Soc B 2022;377:20210259",
    "tang": "Tang WWC et al. Cell 2015;161:1453-1467",
    "mamsen": "Mamsen LS et al. Int J Dev Biol 2012;56:771-778",
    "defelici": "De Felici M et al. Int J Mol Sci 2021;22:5982",
    "zhang": "Zhang Y et al. Sci Rep 2026;16:7086",
}


def _e(c, r, mat=None, rot=None):
    n = {"prim": "ellipsoid", "c": [float(x) for x in c], "r": [float(x) for x in r]}
    if rot: n["rot"] = rot
    if mat: n["mat"] = mat
    return n


# ----------------------------------------------------------------------------------------------- disco embrionario
def disco_embrionario(p, A=None):
    """Disco bilaminar/trilaminar temprano visto en el conjunto amnios–saco vitelino. Eje craneocaudal = +x → −x
    (caudal en +x, hacia el pedículo). Colores de convención: ectodermo/epiblasto azul, endodermo/hipoblasto amarillo."""
    s = float(p.get("size", 1.0)); S = lambda v: [x * s for x in v]
    epi = _e(S([0, 0.9, 0]), S([20, 1.2, 13]), "neural")
    hipo = _e(S([0, -0.7, 0]), S([20, 0.9, 13]), "gut")
    surco = {"prim": "chain", "pts": [S([3, 2.1, 0]), S([10, 2.0, 0]), S([17, 1.8, 0])], "radii": [0.8 * s, 0.9 * s, 0.7 * s]}
    disco = {"op": "subtract", "children": [{"op": "union", "children": [epi, hipo]}, surco]}
    nodo = _e(S([2.4, 1.7, 0]), S([1.5, 0.9, 1.5]), "neural")
    domo = {"prim": "ellipsoid", "c": S([0, 0.5, 0]), "r": S([22, 13, 15])}
    bajo = {"prim": "box", "c": S([0, -20, 0]), "b": S([40, 20, 40])}
    amnios = {"op": "shell", "t": 0.3 * s, "mat": "amnion", "children": [{"op": "subtract", "children": [domo, bajo]}]}
    saco = {"op": "displace", "amp": 0.25 * s, "freq": 0.4 / s, "children": [
        {"op": "shell", "t": 0.6 * s, "children": [{"prim": "sphere", "c": S([-1, -12.5, 0]), "r": 12.5 * s}]}], "mat": "yolk"}
    pediculo = {"prim": "chain", "pts": [S([19, 1.5, 0]), S([27, 7, 0]), S([33, 15, 0])], "radii": S([3.6, 3.2, 2.8]), "mat": "mesenchyme"}
    alantoides = {"prim": "chain", "pts": [S([12, -6.5, 0]), S([19, -1.5, 0]), S([25, 5, 0]), S([30, 12, 0])],
                  "radii": S([0.9, 0.8, 0.7, 0.6]), "mat": "gut"}
    node = {"op": "union", "children": [disco, nodo, amnios, saco, pediculo, alantoides]}
    A = {"disc": np.array(S([-6, 2.2, 0])), "primitive_streak": np.array(S([12, 2.0, 0])), "amnion": np.array(S([-4, 13.2, 0])),
         "yolk_sac": np.array(S([-8, -22, 0])), "allantois": np.array(S([22, 1.6, 0])), "stalk": np.array(S([30, 12, 0])),
         "origin_zone": np.array(S([16, 1.5, 0])), "yolk_wall_caudal": np.array(S([10, -7.5, 0])), "center": np.array(S([2, -4, 0]))}
    return node, A


def zona_origen(p, A=None):
    """Volumen translúcido que delimita la región donde se INFIERE la especificación de las CGP humanas (epiblasto
    posterior / base del pedículo). Registro 4: inferencia a partir de modelos (no observado en el embrión humano)."""
    s = float(p.get("size", 1.0))
    c = p.get("c", [16 * s, 1.5 * s, 0]); r = p.get("r", [6 * s, 4 * s, 7 * s])
    return {"op": "displace", "amp": 0.35 * s, "freq": 0.6 / s, "mat": p.get("material", "ridge"),
            "children": [_e(c, r)]}, {"zone": np.array(c, float)}


# ----------------------------------------------------------------------------------------------- embrión de ratón
def embrion_raton(p, A=None):
    """Embrión de ratón ≈ E9,5 (esquema): cuerpo enrollado (giro completado), cabeza grande, prominencia cardíaca
    muy marcada, esbozo del miembro anterior, cola que llega junto a la cabeza. Proporciones ilustrativas."""
    s = float(p.get("size", 1.0)); R0 = 13.0 * s
    ths = np.linspace(150, -190, 16); pts, rad = [], []
    for i, th in enumerate(ths):
        k = i / (len(ths) - 1); R = R0 * (1.0 - 0.38 * k)
        pts.append([R * math.cos(math.radians(th)), R * math.sin(math.radians(th)), -3.0 * s * k])
        rad.append(s * (5.6 - 4.9 * k ** 1.3))
    body = {"prim": "chain", "pts": pts, "radii": rad}
    head = _e([R0 * 0.55 * math.cos(math.radians(160)) - 1 * s, R0 * 0.75, 0], [8.6 * s, 7.6 * s, 6.4 * s], rot=[0, 0, 25])
    fore = _e([-R0 * 0.95, R0 * 0.2, 0], [5.4 * s, 5.0 * s, 5.0 * s])
    heart = _e([-R0 * 0.25, -R0 * 0.05, 0.5 * s], [5.8 * s, 5.4 * s, 5.0 * s], "skin")  # prominencia cardíaca: pared íntegra
    limb = _e([R0 * 0.55, R0 * 0.15, 4.4 * s], [2.4 * s, 1.6 * s, 1.2 * s], rot=[0, 0, 40])
    arches = [_e([-R0 * 0.55 + 1.4 * j * s, R0 * 0.32 - 1.6 * j * s, 2.2 * s], [1.6 * s, 1.0 * s, 2.0 * s], rot=[0, 0, -30]) for j in range(2)]
    somites = []
    for th in np.linspace(105, -120, 22):
        k = (150 - th) / 340; rb = s * (5.6 - 4.9 * k ** 1.3); R = R0 * (1.0 - 0.38 * k) + rb * 0.55
        for zs in (1, -1):
            somites.append(_e([R * math.cos(math.radians(th)), R * math.sin(math.radians(th)), zs * rb * 0.55 - 3.0 * s * k],
                              [0.55 * rb, 0.42 * rb, 0.35 * rb], "somite"))
    outer = {"op": "smooth", "k": 2.0 * s, "children": [body, head, fore, limb] + arches, "mat": "skin"}
    node = {"op": "smooth", "k": 0.6 * s, "children": [{"op": "smooth", "k": 1.2 * s, "children": [outer, heart]}] + somites}
    A = {"head": np.array([-R0 * 0.6, R0 * 0.95, 0]), "heart": np.array([-R0 * 0.25, -R0 * 0.05, 6 * s]),
         "forelimb": np.array([R0 * 0.55, R0 * 0.15, 5.6 * s]), "tail": np.array(pts[-1]), "center": np.array([0.0, 0.0, 0.0]),
         "hindgut": np.array([R0 * 0.45, -R0 * 0.55, 2 * s])}
    return {"op": "displace", "amp": 0.08 * s, "freq": 0.5 / s, "children": [node]}, A


# ----------------------------------------------------------------------------------------------- placa de cultivo
def placa_cultivo(p, A=None):
    """Pocillo/placa de cultivo con medio y agregados celulares en el fondo (modelo celular humano in vitro).
    Los agregados usan el material de CGP humana (durazno); el plano lo rotula como modelo in vitro."""
    s = float(p.get("size", 1.0)); R = 26.0 * s
    fondo = _e([0, -0.5 * s, 0], [R, 0.6 * s, R], "lipid_head")  # fondo visible (la pared es translúcida)
    banda = {"op": "subtract", "children": [_e([0, 0, 0], [R + 0.9 * s, 40 * s, R + 0.9 * s]), _e([0, 0, 0], [R, 40 * s, R])]}
    pared = {"op": "subtract", "children": [banda, {"prim": "box", "c": [0, 40 * s, 0], "b": [60 * s, 31 * s, 60 * s]},
                                            {"prim": "box", "c": [0, -31 * s, 0], "b": [60 * s, 30 * s, 60 * s]}], "mat": "amnion"}
    medio = _e([0, 3.0 * s, 0], [R - 0.2 * s, 0.15 * s, R - 0.2 * s], "lipid_tail")
    borde = {"prim": "torus", "c": [0, 9 * s, 0], "R": R + 0.4 * s, "r": 0.6 * s, "mat": "amnion"}
    rng = np.random.default_rng(int(p.get("seed", 3))); ags = []; centers = []
    for c in p.get("agregados", [[-9, 0, -4], [7, 0, 6], [10, 0, -9], [-4, 0, 11]]):
        cc = np.array(c, float) * s; centers.append(cc); cells = []
        for k in range(int(p.get("celulas", 11))):
            d = rng.normal(size=3); d[1] = abs(d[1]) * 0.8; d /= np.linalg.norm(d)
            cells.append({"prim": "sphere", "c": (cc + [0, 1.6 * s, 0] + d * rng.uniform(0.4, 2.6) * s).tolist(), "r": float(rng.uniform(1.0, 1.4) * s)})
        ags.append({"op": "smooth", "k": 0.35 * s, "children": cells, "mat": "pgc_peach"})
    node = {"op": "union", "children": [fondo, pared, borde] + ags}
    A = {"dish": np.array([0, 9 * s, R * 0.7]), "aggregate": centers[0] + [0, 2.5 * s, 0], "center": np.array([0, 1.5 * s, 0])}
    return node, A


# ----------------------------------------------------------------------------------------------- incertidumbre
def nube_incertidumbre(p, A=None):
    """Volumen translúcido de bordes irregulares (registro 6, «no se conoce»): marca un hueco, no lo rellena."""
    c = p.get("c", [0, 0, 0]); r = p.get("r", [14, 10, 10]); s = float(p.get("size", 1.0))
    c = np.asarray(c, float); r = np.asarray(r, float); rng = np.random.default_rng(4)
    blobs = [_e(c, r * 0.8)] + [_e(c + rng.uniform(-0.5, 0.5, 3) * r, r * rng.uniform(0.35, 0.55)) for _ in range(5)]
    return {"op": "displace", "amp": 0.3 * s, "freq": 0.15 / s, "mat": "amnion",
            "children": [{"op": "smooth", "k": 4.0 * s, "children": blobs}]}, {"cloud": c}


# ----------------------------------------------------------------------------------------------- núcleo de C-1
def c1_nucleo(pos, dirv, r, fase=1.3, m=0.0):
    """Centro y radio del núcleo de la C-1 v2 en el mundo (mismas fórmulas que el shader C1V2)."""
    d = np.asarray(dirv, float); d /= np.linalg.norm(d)
    up = np.cross(d, [0.0, 1.0, 0.0]) + 1e-3; up /= np.linalg.norm(up); sd = np.cross(d, up)
    ph = float(fase)
    nc = np.array([-r * (0.1 + 0.16 * m) + 0.04 * r * math.sin(ph * 2.1), r * (0.06 + 0.03 * math.cos(ph * 1.7)), 0.05 * r * math.sin(ph)])
    return np.asarray(pos, float) + d * nc[0] + up * nc[1] + sd * nc[2], r * 0.54


def cromatina_puntos(pos, dirv, r, fase=1.3, n=9, seed=21):
    """Recorridos de cromatina dentro del núcleo (semilla fija); lista de polilíneas en coordenadas del mundo."""
    c, rn = c1_nucleo(pos, dirv, r, fase); rng = np.random.default_rng(seed); fibras = []
    for _ in range(n):
        q = c + rng.normal(size=3) * rn * 0.35; pts = [q.copy()]
        for _ in range(6):
            q = q + rng.normal(size=3) * rn * 0.22
            v = q - c; L = np.linalg.norm(v)
            if L > rn * 0.78: q = c + v / L * rn * 0.78
            pts.append(q.copy())
        fibras.append(pts)
    return fibras


def cromatina_c1(p, A=None):
    fib = cromatina_puntos(p["pos"], p.get("dir", [1, 0, 0]), float(p.get("r", 6.0)), float(p.get("fase", 1.3)),
                           int(p.get("n", 9)), int(p.get("seed", 21)))
    rr = float(p.get("grosor", 0.2))
    kids = [{"prim": "chain", "pts": [q.tolist() for q in f], "radii": [rr] * len(f)} for f in fib]
    c, _ = c1_nucleo(p["pos"], p.get("dir", [1, 0, 0]), float(p.get("r", 6.0)), float(p.get("fase", 1.3)))
    return {"op": "smooth", "k": 0.15, "children": kids, "mat": "cromatina"}, {"nucleus": c, "chromatin": np.array(fib[0][3])}


ENTITIES = {
    "disco_embrionario": dict(fn=disco_embrionario, scale="embrionaria", fidelity="esquemática (≈2-3 semanas; Langman/Larsen)",
                              params={"size": "escala"}, source=f"propio; {REFS['langman']}; {REFS['larsen']}", license="propio"),
    "zona_origen": dict(fn=zona_origen, scale="embrionaria", fidelity="región inferida (registro 4), no observada",
                        params={"c": "[x,y,z]", "r": "[rx,ry,rz]", "size": ""}, source=f"propio; {REFS['roelen']}", license="propio"),
    "embrion_raton": dict(fn=embrion_raton, scale="embrionaria", fidelity="esquemática (ratón ≈E9,5; modelo animal)",
                          params={"size": "escala"}, source=f"propio; {REFS['roelen']}", license="propio"),
    "placa_cultivo": dict(fn=placa_cultivo, scale="histologica", fidelity="esquemática (cultivo in vitro)",
                          params={"size": "", "agregados": "[[x,y,z]…]", "celulas": "por agregado", "seed": ""},
                          source=f"propio; {REFS['roelen']}", license="propio"),
    "nube_incertidumbre": dict(fn=nube_incertidumbre, scale="cualquiera", fidelity="convención (registro 6)",
                               params={"c": "", "r": "", "size": ""}, source="propio", license="propio"),
    "cromatina_c1": dict(fn=cromatina_c1, scale="subcelular", fidelity="esquemática (fibras ilustrativas, no a escala)",
                         params={"pos": "C-1", "dir": "", "r": "", "fase": "", "n": "fibras", "grosor": ""},
                         source=f"propio; {REFS['tang']}", license="propio"),
}
