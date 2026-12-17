"""Biblioteca anatómica 3D componible (V8.1).

Un ESCENARIO no se programa: se compone con entidades de esta biblioteca, sus parámetros y sus relaciones
(«en», «junto a», «rodea», «unido a») mediante anclas con nombre. Cada entidad declara su ESCALA, sus
parámetros, sus anclas, su fuente/licencia y su nivel de fidelidad. Lo que no existe se informa como
capacidad faltante.

Escalas: molecular · subcelular · celular · histológica · embrionaria · orgánica · sistémica · organismo.

Las proporciones siguen esquemas clásicos (Langman, Moore: estadio de Carnegie 13–14, ~5 semanas, 4–6 mm);
son ESQUEMÁTICAS, no reconstrucciones a escala de un espécimen.
"""
from __future__ import annotations
import json
import math
from pathlib import Path
import numpy as np

SCALES = ["molecular", "subcelular", "celular", "histologica", "embrionaria", "organica", "sistemica", "organismo"]
SCALE_UNITS = {"molecular": "nm", "subcelular": "100 nm", "celular": "µm", "histologica": "10 µm",
               "embrionaria": "0,1 mm", "organica": "mm", "sistemica": "cm", "organismo": "10 cm"}
ASSET_LICENSES = {"CC0-1.0", "PD", "CC-BY-4.0", "CC-BY-SA-4.0", "MIT", "Apache-2.0", "propio"}
from .masters import embryo_cs16 as _cs16  # noqa: E402  (activo maestro versionado)
from .masters import embryo_carnegie as _carn  # noqa: E402  (biblioteca de estadios 9–17, V6.2)
ASSETS_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "assets3d"


class LibraryError(ValueError):
    pass


def _arc(theta_deg, R, c=(0.0, 0.0)):
    t = math.radians(theta_deg); return np.array([c[0] + R * math.cos(t), c[1] + R * math.sin(t), 0.0])


def _interp(table, x):
    xs, ys = zip(*table); return float(np.interp(x, xs, ys))


# ============================================================================ embrionaria
def embryo_cs13(p):
    """Embrión humano ~5 semanas (estadio de Carnegie 13–14), vista lateral: curvatura en C, cabeza grande
    con prominencia del prosencéfalo, arcos faríngeos, prominencia cardíaca y hepática, somitas, esbozos de
    miembros, cola. Interior (visible en cortes): tubo neural, notocorda, aortas dorsales, intestino,
    mesenterio dorsal, mesonefros, crestas gonadales y celoma."""
    s = float(p.get("size", 1.0)); R = 16.0 * s
    ths = [128, 100, 70, 40, 10, -20, -50, -80, -105, -128]
    rad = [7.0, 5.4, 5.0, 5.2, 5.3, 5.0, 4.2, 3.1, 2.0, 1.0]
    rad = [r * s for r in rad]
    pts = [_arc(t, R).tolist() for t in ths]
    pts[-1] = (_arc(-128, R * 0.86)).tolist()  # punta de la cola curvada hacia ventral
    body = {"prim": "chain", "pts": pts, "radii": rad, "k": 2.5 * s, "mat": "skin"}
    head = {"prim": "ellipsoid", "c": (_arc(140, R * 0.86)).tolist(), "r": [8.0 * s, 8.8 * s, 6.6 * s], "rot": [0, 0, 20]}
    mid = {"prim": "ellipsoid", "c": (_arc(128, R * 1.08)).tolist(), "r": [5.6 * s, 5.2 * s, 5.2 * s]}  # prominencia mesencefálica
    fore = {"prim": "ellipsoid", "c": (_arc(168, R * 0.6)).tolist(), "r": [6.4 * s, 5.6 * s, 5.8 * s], "rot": [0, 0, -15]}
    arches = [{"prim": "ellipsoid", "c": (_arc(a, R * f)).tolist(), "r": [2.6 * s * w, 1.6 * s * w, 3.4 * s * w], "rot": [0, 0, a - 90]}
              for a, f, w in ((118, 0.46, 1.0), (104, 0.5, 0.85), (92, 0.55, 0.7))]
    heart = {"prim": "ellipsoid", "c": [-2.5 * s, 2.0 * s, 0.4 * s], "r": [6.6 * s, 5.8 * s, 5.6 * s], "rot": [0, 0, 25], "mat": "heart"}
    liver = {"prim": "ellipsoid", "c": [1.5 * s, -5.5 * s, 0.0], "r": [5.6 * s, 4.6 * s, 5.4 * s], "mat": "skin"}
    limbs = [{"prim": "ellipsoid", "c": (_arc(th, R * 0.82) + [0, 0, 5.3 * s]).tolist(), "r": [2.4 * s, 1.5 * s, 1.3 * s],
              "rot": [0, 0, th + 60]} for th in (22, -62)]
    eye = {"prim": "ellipsoid", "c": (_arc(160, R * 0.66) + [0, 0, 5.6 * s]).tolist(), "r": [1.7 * s, 1.7 * s, 0.9 * s], "mat": "neural"}
    somites = []
    for i in range(30):
        th = 108 - i * 7.6
        r = _interp(list(zip(ths[::-1], rad[::-1])), th)
        d = R + r * 0.55
        c = _arc(th, d)
        sz = max(0.55, 1.35 * s * (r / (5.2 * s)) ** 0.6)
        for zs in (1, -1):
            somites.append({"prim": "ellipsoid", "c": (c + [0, 0, zs * r * 0.7]).tolist(), "r": [sz * 0.62, sz, sz * 0.8],
                            "rot": [0, 0, th], "mat": "somite"})
    outer = {"op": "smooth", "k": 2.2 * s, "children": [body, head, mid, fore, liver] + arches + limbs, "mat": "skin"}
    outer = {"op": "smooth", "k": 1.2 * s, "children": [outer, heart]}
    outer = {"op": "smooth", "k": 0.7 * s, "children": [outer] + somites}
    outer = {"op": "displace", "amp": 0.12 * s, "freq": 0.9 / s, "children": [outer]}
    # interior (planos de corte): tubos a lo largo del eje, cavidades restadas
    def along(off, rr, z=0.0, th0=110, th1=-110, n=9):
        P, Rr = [], []
        for th in np.linspace(th0, th1, n):
            r = _interp(list(zip(ths[::-1], rad[::-1])), th)
            P.append((_arc(th, R + r * off) + [0, 0, z * r]).tolist()); Rr.append(max(0.25 * s, r * rr))
        return P, Rr
    nt, ntr = along(0.55, 0.26); lum, lumr = along(0.55, 0.09)
    no, nor = along(0.2, 0.08)
    ao_l, aor = along(0.02, 0.1, 0.24); ao_r, _ = along(0.02, 0.1, -0.24)
    gu, gur = along(-0.38, 0.18, 0, 95, -118); gl, glr = along(-0.38, 0.08, 0, 95, -118)
    mn_l, mnr = along(0.1, 0.15, 0.48, 40, -80, 6); mn_r, _ = along(0.1, 0.15, -0.48, 40, -80, 6)
    gr_l, grr = along(-0.12, 0.1, 0.3, 20, -60, 5); gr_r, _ = along(-0.12, 0.1, -0.3, 20, -60, 5)
    co_l, cor = along(-0.3, 0.2, 0.33, 60, -90, 7); co_r, _ = along(-0.3, 0.2, -0.33, 60, -90, 7)
    me, mer = along(-0.12, 0.06, 0, 60, -90, 7)
    cav = {"op": "union", "children": [
        {"prim": "chain", "pts": lum, "radii": lumr}, {"prim": "chain", "pts": gl, "radii": glr},
        {"prim": "chain", "pts": co_l, "radii": cor}, {"prim": "chain", "pts": co_r, "radii": cor},
        {"prim": "chain", "pts": ao_l, "radii": [r * 0.5 for r in aor]}, {"prim": "chain", "pts": ao_r, "radii": [r * 0.5 for r in aor]}]}
    shape = {"op": "subtract", "children": [outer, cav]}
    tissues = [
        {"prim": "chain", "pts": nt, "radii": ntr, "mat": "neural"},
        {"prim": "chain", "pts": no, "radii": nor, "mat": "notochord"},
        {"prim": "chain", "pts": ao_l, "radii": aor, "mat": "vessel"}, {"prim": "chain", "pts": ao_r, "radii": aor, "mat": "vessel"},
        {"prim": "chain", "pts": me, "radii": mer, "mat": "mesen_cell"},
        {"prim": "chain", "pts": gu, "radii": gur, "mat": "gut"},
        {"prim": "chain", "pts": mn_l, "radii": mnr, "mat": "epithelium"}, {"prim": "chain", "pts": mn_r, "radii": mnr, "mat": "epithelium"},
        {"prim": "chain", "pts": gr_l, "radii": grr, "mat": "ridge"}, {"prim": "chain", "pts": gr_r, "radii": grr, "mat": "ridge"},
    ]
    node = {"op": "union", "children": [{"op": "nest", "children": [shape] + tissues, "mat": "mesenchyme"}, eye]}
    A = {"head": _arc(142, R * 0.78), "heart": np.array([-2.5 * s, 2.0 * s, 6 * s]), "tail": np.array(pts[-1]),
         "umbilicus": np.array([-3.0 * s, -8.0 * s, 0.0]), "dorsum": _arc(20, R + 6 * s),
         "gonadal_ridge": np.array(gr_l[2]), "dorsal_mesentery": np.array(me[3]), "hindgut": np.array(gu[-2]),
         "neural_tube": np.array(nt[4]), "center": np.array([0.0, 0.0, 0.0]), "R": R,
         "cut_trunk": {"theta": -35.0}}
    # anclas EN el plano de corte transversal (θ = −35°): para rótulos y cámara de los planos de corte
    th = -35.0; rc = _interp(list(zip(ths[::-1], rad[::-1])), th)
    def at(off, z=0.0): return _arc(th, R + rc * off) + np.array([0, 0, z * rc])
    A.update({"cut_center": at(0.0), "cut_neural_tube": at(0.55), "cut_notochord": at(0.2), "cut_aorta": at(0.02, 0.24),
              "cut_gut": at(-0.38), "cut_mesentery": at(-0.12), "cut_gonadal_ridge": at(-0.12, 0.3),
              "cut_mesonephros": at(0.1, 0.48), "cut_coelom": at(-0.3, 0.33)})
    return node, A


def embryo_cs16_v1_0(p):
    """Embrión humano, estadio de Carnegie 16 (37-42 días posfecundación; 8-11 mm de longitud máxima).
    Diseño propio según docs/capitulo01/direccion_artistica/FICHA_EMBRION_MAESTRO_CS16.md (no es CS13 escalado).
    Exterior: curvatura en C más abierta que en CS13, cabeza grande con prominencia mesencefálica, ojo con pigmento
    retiniano, fosita nasal, montículos auriculares sugeridos, dos arcos faríngeos visibles, prominencias cardíaca
    y hepática, cordón umbilical, placa de la mano y placa del pie, eminencia caudal corta, SIN somitas en
    superficie (último estadio con somitas visibles: CS15). Corazón: aurículas, ventrículo y tracto de salida,
    cada uno con la operación `beat` (contracción secuencial; sin emisión). Interior para cortes: tubo neural,
    notocorda, aorta dorsal, intestino posterior, mesenterio dorsal, mesonefros y crestas gonadales.
    Escala: longitud máxima modelada = 10 mm (`mm_per_unit` en las anclas). ESQUEMÁTICO."""
    s = float(p.get("size", 1.0)); R = 12.0 * s
    beat = bool(p.get("heartbeat", True)); bpm = float(p.get("bpm", 150.0)); ts = float(p.get("time_scale", 1.0))
    amp = float(p.get("beat_amp", 0.12))
    ths = [120, 96, 70, 44, 16, -12, -40, -66, -90, -110]
    rad = [6.4, 6.0, 6.0, 6.2, 6.3, 6.0, 5.2, 4.0, 2.6, 1.3]
    rad = [r * s for r in rad]
    pts = [_arc(t, R).tolist() for t in ths]
    pts[-1] = (_arc(-114, R * 0.9)).tolist()  # eminencia caudal corta
    body = {"prim": "chain", "pts": pts, "radii": rad, "k": 2.5 * s, "mat": "skin"}
    hc = _arc(146, R * 1.02)
    head = {"prim": "ellipsoid", "c": hc.tolist(), "r": [8.6 * s, 9.0 * s, 7.0 * s], "rot": [0, 0, 28]}
    mid = {"prim": "ellipsoid", "c": (_arc(132, R * 1.22)).tolist(), "r": [6.6 * s, 6.2 * s, 6.2 * s]}  # mesencéfalo
    fore = {"prim": "ellipsoid", "c": (_arc(178, R * 0.62)).tolist(), "r": [7.0 * s, 6.6 * s, 6.4 * s], "rot": [0, 0, -20]}
    arches = [{"prim": "ellipsoid", "c": (_arc(a, R * f)).tolist(), "r": [2.8 * s * w, 1.7 * s * w, 3.8 * s * w], "rot": [0, 0, a - 90]}
              for a, f, w in ((126, 0.52, 1.0), (112, 0.55, 0.8))]
    # corazón: tres cámaras con contracción secuencial (aurículas → ventrículo → tracto de salida)
    hcen = np.array([-1.6 * s, 0.4 * s, 0.0])  # prominencia cardíaca: ocupa la concavidad ventral bajo la cabeza
    ch = [("atria", hcen + [2.6 * s, 2.4 * s, 0], [4.6 * s, 4.0 * s, 6.6 * s], 0.0),
          ("ventricle", hcen + [-0.6 * s, -0.8 * s, 0], [6.0 * s, 5.6 * s, 7.0 * s], 0.12),
          ("outflow", hcen + [-2.8 * s, 3.8 * s, 0.4 * s], [2.6 * s, 3.4 * s, 2.6 * s], 0.20)]
    chambers = []
    for name, c, r, off in ch:
        e = {"prim": "ellipsoid", "c": c.tolist(), "r": r, "rot": [0, 0, 20], "mat": "myocardium"}
        chambers.append({"op": "beat", "c": c.tolist(), "bpm": bpm, "amp": amp, "offset": off, "time_scale": ts,
                         "children": [e]} if beat else e)
    heart = {"op": "smooth", "k": 1.0 * s, "children": chambers, "mat": "myocardium"}
    liver = {"prim": "ellipsoid", "c": [1.8 * s, -6.8 * s, 0.0], "r": [6.4 * s, 5.4 * s, 6.0 * s], "mat": "skin"}
    # miembros: estilo + placa (mano / pie), aplanados dorsoventralmente, hacia lateral (z)
    def limb(th, rr, plate, fwd):
        # el esbozo sale de la pared lateral (z) y se dirige en sentido ventrocaudal
        t = math.radians(th); inward = np.array([-math.cos(t), -math.sin(t), 0.0]); caudal = np.array([math.sin(t), -math.cos(t), 0.0])
        dv = caudal * fwd + inward * (1 - fwd); dv /= np.linalg.norm(dv)
        base = _arc(th, R - rr * 0.45) + np.array([0, 0, rr * 0.7])  # pared ventrolateral
        tip = base + dv * plate * 1.7 + np.array([0, 0, plate * 0.9])
        stalk = {"prim": "capsule", "a": base.tolist(), "b": tip.tolist(), "r": plate * 0.55}
        ang = math.degrees(math.atan2(dv[1], dv[0]))
        pl = {"prim": "ellipsoid", "c": (tip + dv * plate * 0.5 + [0, 0, plate * 0.25]).tolist(),
              "r": [plate * 1.05, plate * 0.95, plate * 0.42], "rot": [0, 0, ang]}
        return [stalk, pl], tip + dv * plate * 0.5
    arm, arm_tip = limb(30, 5.6 * s, 2.6 * s, 0.55); leg, leg_tip = limb(-72, 4.0 * s, 2.1 * s, 0.6)
    # cordón umbilical (sale ventralmente, entre la prominencia hepática y la cola)
    um = np.array([-1.5 * s, -10.0 * s, 0.0])  # cordón corto y grueso, seccionado fuera de cuadro (no se confunde con un miembro)
    cord = {"prim": "chain", "pts": [um.tolist(), (um + [-3.0 * s, -3.0 * s, 0.4 * s]).tolist(), (um + [-5.5 * s, -5.2 * s, 0.8 * s]).tolist()],
            "radii": [3.4 * s, 3.2 * s, 3.0 * s], "k": 1.0 * s, "mat": "skin"}
    outer = {"op": "smooth", "k": 2.4 * s, "children": [body, head, mid, fore, liver, cord] + arches + arm + leg, "mat": "skin"}
    outer = {"op": "smooth", "k": 1.0 * s, "children": [outer, heart]}
    # fosita nasal (restada) y montículos auriculares (sugeridos)
    nasal = {"prim": "sphere", "c": (_arc(190, R * 0.5) + [0, 0, 4.6 * s]).tolist(), "r": 1.1 * s}
    outer = {"op": "subtract", "k": 0.5 * s, "children": [outer, nasal]}
    hill = [{"prim": "sphere", "c": (_arc(a, R * f) + [0, 0, 3.6 * s]).tolist(), "r": 0.75 * s}
            for a, f in ((124, 0.74), (119, 0.78), (115, 0.72), (121, 0.84))]
    outer = {"op": "smooth", "k": 0.5 * s, "children": [outer] + hill}
    outer = {"op": "displace", "amp": 0.1 * s, "freq": 0.9 / s, "children": [outer]}
    # interior para los planos de corte
    def along(off, rr, z=0.0, th0=110, th1=-104, n=9):
        P, Rr = [], []
        for th in np.linspace(th0, th1, n):
            r = _interp(list(zip(ths[::-1], rad[::-1])), th)
            P.append((_arc(th, R + r * off) + [0, 0, z * r]).tolist()); Rr.append(max(0.25 * s, r * rr))
        return P, Rr
    nt, ntr = along(0.55, 0.24); lum, lumr = along(0.55, 0.07)
    no, nor = along(0.22, 0.07)
    ao, aor = along(0.04, 0.12, 0.0, 60, -90, 7)  # aorta dorsal (tramo fusionado; nivel exacto ⚑ en la ficha)
    gu, gur = along(-0.38, 0.17, 0, 80, -106); gl, glr = along(-0.38, 0.07, 0, 80, -106)
    mn_l, mnr = along(0.08, 0.17, 0.5, 30, -84, 6); mn_r, _ = along(0.08, 0.17, -0.5, 30, -84, 6)
    gr_l, grr = along(-0.12, 0.11, 0.3, 14, -64, 5); gr_r, _ = along(-0.12, 0.11, -0.3, 14, -64, 5)
    co_l, cor = along(-0.3, 0.2, 0.34, 54, -90, 7); co_r, _ = along(-0.3, 0.2, -0.34, 54, -90, 7)
    me, mer = along(-0.13, 0.06, 0, 54, -92, 7)
    cav = {"op": "union", "children": [
        {"prim": "chain", "pts": lum, "radii": lumr}, {"prim": "chain", "pts": gl, "radii": glr},
        {"prim": "chain", "pts": co_l, "radii": cor}, {"prim": "chain", "pts": co_r, "radii": cor},
        {"prim": "chain", "pts": ao, "radii": [r * 0.55 for r in aor]}]}
    shape = {"op": "subtract", "children": [outer, cav]}
    tissues = [
        {"prim": "chain", "pts": nt, "radii": ntr, "mat": "neural"},
        {"prim": "chain", "pts": no, "radii": nor, "mat": "notochord"},
        {"prim": "chain", "pts": ao, "radii": aor, "mat": "vessel"},
        {"prim": "chain", "pts": me, "radii": mer, "mat": "mesen_cell"},
        {"prim": "chain", "pts": gu, "radii": gur, "mat": "gut"},
        {"prim": "chain", "pts": mn_l, "radii": mnr, "mat": "epithelium"}, {"prim": "chain", "pts": mn_r, "radii": mnr, "mat": "epithelium"},
        {"prim": "chain", "pts": gr_l, "radii": grr, "mat": "ridge"}, {"prim": "chain", "pts": gr_r, "radii": grr, "mat": "ridge"},
    ]
    # ojo: vesícula óptica con pigmento retiniano (anillo oscuro) y cristalino
    ec = _arc(160, R * 0.84) + [0, 0, 6.7 * s]
    eye = {"op": "union", "children": [
        {"prim": "ellipsoid", "c": ec.tolist(), "r": [1.6 * s, 1.6 * s, 0.7 * s], "mat": "nucleolus"},
        {"prim": "ellipsoid", "c": (ec + [0, 0, 0.45 * s]).tolist(), "r": [0.75 * s, 0.75 * s, 0.6 * s], "mat": "amnion"}]}
    node = {"op": "union", "children": [{"op": "nest", "children": [shape] + tissues, "mat": "mesenchyme"}, eye]}
    # longitud máxima (línea recta entre los puntos externos más alejados de la silueta lateral)
    ext = [np.array(c) + np.array(d) * r for c, r in zip(pts, rad) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0))]
    for c, r in ((hc, [8.6 * s, 9.0 * s]), (_arc(132, R * 1.22), [6.6 * s, 6.2 * s]), (_arc(178, R * 0.62), [7.0 * s, 6.6 * s])):
        ext += [np.array(c) + np.array([dx * r[0], dy * r[1], 0]) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7))]
    ext = np.array(ext)[:, :2]
    gl_u = max(float(np.linalg.norm(a - b)) for a in ext for b in ext)
    mpu = float(p.get("greatest_length_mm", 10.0)) / gl_u
    th = -35.0; rc = _interp(list(zip(ths[::-1], rad[::-1])), th)
    def at(off, z=0.0): return _arc(th, R + rc * off) + np.array([0, 0, z * rc])
    A = {"head": hc, "heart": hcen + [0, 0, 7.0 * s], "heart_center": hcen, "tail": np.array(pts[-1]), "umbilicus": um,
         "cord": um + [-5.5 * s, -5.2 * s, 0.8 * s], "eye": ec, "hand_plate": arm_tip, "foot_plate": leg_tip,
         "dorsum": _arc(20, R + 6 * s), "gonadal_ridge": np.array(gr_l[2]), "gonadal_ridge_l": np.array(gr_l[2]),
         "gonadal_ridge_r": np.array(gr_r[2]), "dorsal_mesentery": np.array(me[3]), "hindgut": np.array(gu[-2]),
         "aorta": np.array(ao[3]), "aorta_path": [np.array(q) for q in ao],
         "neural_tube": np.array(nt[4]), "center": np.array([0.0, 0.0, 0.0]), "R": R,
         "mm_per_unit": mpu, "greatest_length_units": gl_u, "cut_trunk": {"theta": th},
         "cut_center": at(0.0), "cut_neural_tube": at(0.55), "cut_notochord": at(0.22), "cut_aorta": at(0.04),
         "cut_gut": at(-0.38), "cut_mesentery": at(-0.13), "cut_gonadal_ridge": at(-0.12, 0.3),
         "cut_mesonephros": at(0.08, 0.5), "cut_coelom": at(-0.3, 0.34)}
    return node, A


def embryo_cut_plane(A, theta=-35.0, offset=0.0):
    """Plano transversal del tronco a un ángulo del eje (normal = tangente del eje en ese punto)."""
    R = A["R"]; c = _arc(theta, R)
    tg = np.array([math.sin(math.radians(theta)), -math.cos(math.radians(theta)), 0.0])
    return [*tg.tolist(), float(np.dot(tg, c) + offset)], c, tg


def amnion(p, A):
    s = float(p.get("size", 1.0))
    return {"op": "shell", "t": 0.35 * s, "mat": "amnion",
            "children": [{"prim": "ellipsoid", "c": [0.0, 1.5 * s, 0.0], "r": [31 * s, 30 * s, 18 * s]}]}, {}


def yolk_sac(p, A):
    s = float(p.get("size", 1.0)); c = np.array(p.get("c", [-22 * s, -30 * s, 2 * s]))
    u = A.get("umbilicus", np.array([0, 0, 0]))
    duct = {"prim": "cone", "a": u.tolist(), "b": (c + (u - c) / np.linalg.norm(u - c) * 8 * s).tolist(), "ra": 1.6 * s, "rb": 1.2 * s, "mat": "gut"}
    sac = {"op": "displace", "amp": 0.35 * s, "freq": 0.5 / s, "children": [{"prim": "sphere", "c": c.tolist(), "r": 9.5 * s, "mat": "yolk"}]}
    vessels = [{"prim": "chain", "pts": [(c + 9.3 * s * np.array([math.cos(a), math.sin(a) * 0.3 + 0.2 * k, math.sin(a)])).tolist() for a in np.linspace(0.3 + k, 2.4 + k, 5)],
                "radii": [0.45 * s] * 5, "mat": "vessel"} for k in range(3)]
    stalk = {"prim": "chain", "pts": [u.tolist(), (u + [-6 * s, -6 * s, -3 * s]).tolist(), (u + [-4 * s, -16 * s, -6 * s]).tolist()],
             "radii": [2.4 * s, 2.0 * s, 1.8 * s], "mat": "mesenchyme"}
    return {"op": "union", "children": [{"op": "smooth", "k": 1.0 * s, "children": [duct, sac]}, stalk] + vessels}, {"yolk_sac": c}


def allantois(p, A):
    """Alantoides (EP01 Embriología): divertículo endodérmico estrecho que sale de la pared caudal del saco vitelino /
    intestino posterior y se introduce en el pedículo de fijación (cordón umbilical primitivo). Esquemática: tubo de
    luz mínima desde el intestino posterior hasta el pedículo. Ref.: Sadler, Langman's Medical Embryology (cap. 6);
    Moore & Persaud, The Developing Human. Requiere un embrion_cs13 previo (anclas hindgut y umbilicus)."""
    s = float(p.get("size", 1.0))
    h = np.array(A.get("hindgut", [6.0 * s, -12.0 * s, 0.0]), float); u = np.array(A.get("umbilicus", [-3.0 * s, -8.0 * s, 0.0]), float)
    pts = [h, h + (u - h) * 0.55 + [0, -2.0 * s, 0], u + [-1.5 * s, -2.5 * s, -0.5 * s], u + [-5.0 * s, -9.0 * s, -2.5 * s], u + [-4.5 * s, -15.0 * s, -5.0 * s]]
    tube = {"prim": "chain", "pts": [q.tolist() for q in pts], "radii": [0.9 * s, 0.8 * s, 0.75 * s, 0.65 * s, 0.5 * s], "mat": "gut"}
    return tube, {"allantois": pts[3], "base": pts[1]}


# ============================================================================ histológica / celular
def tissue_block(p, A):
    """Bloque de mesénquima con epitelio celómico encima (escena histológica): matriz + poblaciones."""
    ext = p.get("extent", [40, 30])
    matrix = {"op": "displace", "amp": 0.8, "freq": 0.12, "children": [
        {"prim": "box", "c": [0, -14, 0], "b": [ext[0], 10, ext[1]], "round": 2.0, "mat": "mesenchyme"}]}
    basal = {"prim": "box", "c": [0, -3.6, 0], "b": [ext[0], 0.35, ext[1]], "round": 0.2, "mat": "lipid_tail"}
    return {"op": "union", "children": [matrix, basal]}, {"surface": np.array([0, -3.0, 0])}


CELL_MATERIALS = {"pgc", "pgc_nucleus", "pgc_peach", "pgc_peach_nucleus", "mesen_cell", "epithelium", "blood",
                  "pgc_peach_membrane", "c1_membrana_tejido"}  # A.5: superficie opaca de la C-1 v2 (rampa de membrana de A.1)


def cell_population(p, A):
    """Población celular animada (instancias): tipo pgc | mesen | epi | rbc."""
    kind = p.get("kind", "pgc")
    mats = {"pgc": ("pgc", "pgc_nucleus"), "mesen": ("mesen_cell", "pgc_nucleus"), "epi": ("epithelium", "pgc_nucleus"),
            "rbc": ("blood", "blood"), "pgc_c1": ("pgc_peach", "pgc_peach_nucleus"), "pgc_c1_v2": ("pgc_peach", "pgc_peach_nucleus")}
    m1, m2 = mats.get(kind, ("mesen_cell", "pgc_nucleus"))
    # Fase A: material configurable (lista blanca); por defecto, el de siempre
    m1 = p.get("material", m1); m2 = p.get("material2", m2)
    if m1 not in CELL_MATERIALS or m2 not in CELL_MATERIALS:
        raise LibraryError(f"material de célula no permitido (disponibles: {sorted(CELL_MATERIALS)})")
    node = {"op": "instances", "group": p["group"], "kind": kind, "max": int(p.get("max", 16)), "mat": m1, "mat2": m2}
    if p.get("bound"):
        node["bound"] = p["bound"]
    return node, {}


def vessel(p, A):
    """Vaso: pared (endotelio translúcido por defecto, para ver el contenido) y luz hueca."""
    pts, r = p["pts"], float(p.get("r", 2.0))
    wall = {"prim": "chain", "pts": pts, "radii": [r] * len(pts), "mat": "endothelium" if p.get("translucent", True) else "vessel"}
    lumen = {"prim": "chain", "pts": pts, "radii": [r * 0.72] * len(pts)}
    return {"op": "subtract", "children": [wall, lumen]}, {"lumen": np.array(pts[len(pts) // 2])}


def ecm_fibers(p, A):
    """Matriz extracelular: fibras finas onduladas (colágeno/fibronectina, esquemáticas) en una caja; semilla fija."""
    rng = np.random.default_rng(int(p.get("seed", 7)))
    lo, hi = np.array(p.get("lo", [-30, -20, -20]), float), np.array(p.get("hi", [30, 0, 10]), float)
    n = int(min(40, p.get("n", 18))); kids = []
    for _ in range(n):
        a = rng.uniform(lo, hi); d = rng.normal(size=3); d /= np.linalg.norm(d)
        L = rng.uniform(10, 26); pts = [(a + d * L * u + np.array([0, math.sin(u * 6 + a[0]) * 0.8, 0])).tolist() for u in np.linspace(0, 1, 5)]
        kids.append({"prim": "chain", "pts": pts, "radii": [float(p.get("r", 0.22))] * 5, "mat": "ecm"})
    return {"op": "union", "children": kids}, {}


# ============================================================================ molecular / subcelular
def lipid_bilayer(p, A):
    """Bicapa lipídica: dos láminas de cabezas polares (esferas repetidas) y el núcleo hidrófobo de colas."""
    ex = p.get("extent", [30, 30]); sp = float(p.get("spacing", 1.1)); y = float(p.get("y", 0.0))
    heads = {"op": "union", "children": [
        {"prim": "lattice", "y": y + 2.0, "spacing": sp, "r": sp * 0.46, "extent": ex, "mat": "lipid_head"},
        {"prim": "lattice", "y": y - 2.0, "spacing": sp, "r": sp * 0.46, "extent": ex, "mat": "lipid_head"}]}
    tails = {"prim": "slab", "y": y, "h": 1.6, "extent": ex, "round": 0.4, "mat": "lipid_tail"}
    return {"op": "union", "children": [heads, tails]}, {"membrane_top": np.array([0, y + 2.5, 0]), "membrane_bottom": np.array([0, y - 2.5, 0])}


def receptor_population(p, A):
    return {"op": "instances", "group": p["group"], "kind": "receptor", "max": int(p.get("max", 8)), "mat": "kit", "mat2": "kinase"}, {}


def ligand_population(p, A):
    return {"op": "instances", "group": p["group"], "kind": "ligand", "max": int(p.get("max", 8)), "mat": "scf", "mat2": "scf"}, {}


def particles(p, A):
    return {"op": "instances", "group": p["group"], "kind": "phosphate", "max": int(p.get("max", 16)),
            "mat": p.get("material", "phosphate"), "mat2": p.get("material", "phosphate")}, {}


def mitochondrion(p, A):
    c = np.array(p.get("c", [0, 0, 0])); L = float(p.get("length", 4)); r = float(p.get("r", 1.2))
    ax = np.array(p.get("axis", [1, 0, 0]), float); ax /= np.linalg.norm(ax)
    outer = {"prim": "capsule", "a": (c - ax * L / 2).tolist(), "b": (c + ax * L / 2).tolist(), "r": r, "mat": "heart"}
    return outer, {"mito": c}


# ============================================================================ organismo
def neonate(p, A):
    """Silueta de recién nacido (escala de organismo) para correlación clínica; esquemática."""
    s = float(p.get("size", 1.0))
    parts = [
        {"prim": "sphere", "c": [0, 22 * s, 0], "r": 9 * s},
        {"prim": "ellipsoid", "c": [0, 4 * s, 0], "r": [10 * s, 14 * s, 7 * s]},
        {"prim": "chain", "pts": [[-9 * s, 12 * s, 0], [-15 * s, 3 * s, 2 * s], [-14 * s, -6 * s, 4 * s]], "radii": [3 * s, 2.6 * s, 2.2 * s]},
        {"prim": "chain", "pts": [[9 * s, 12 * s, 0], [15 * s, 3 * s, 2 * s], [14 * s, -6 * s, 4 * s]], "radii": [3 * s, 2.6 * s, 2.2 * s]},
        {"prim": "chain", "pts": [[-5 * s, -8 * s, 0], [-7 * s, -20 * s, 3 * s], [-6 * s, -30 * s, 2 * s]], "radii": [4 * s, 3.2 * s, 2.6 * s]},
        {"prim": "chain", "pts": [[5 * s, -8 * s, 0], [7 * s, -20 * s, 3 * s], [6 * s, -30 * s, 2 * s]], "radii": [4 * s, 3.2 * s, 2.6 * s]},
    ]
    return {"op": "smooth", "k": 2.5 * s, "children": parts, "mat": "skin"}, {"sacrococcygeal": np.array([0, -8 * s, -6 * s])}


# ============================================================================ recursos importados
def asset(p, A):
    """Recurso anatómico importado desde data/assets3d/<nombre>.json (esqueleto de cadenas/elipsoides) con
    licencia compatible declarada. No se aceptan recursos sin licencia ni de licencias no compatibles."""
    name = str(p["name"])
    if not name.replace("_", "").replace("-", "").isalnum():
        raise LibraryError("nombre de recurso inválido")
    f = ASSETS_DIR / f"{name}.json"
    if not f.exists():
        raise LibraryError(f"recurso '{name}' no existe en data/assets3d/")
    if f.stat().st_size > 2_000_000:
        raise LibraryError("recurso demasiado grande")
    d = json.loads(f.read_text(encoding="utf-8"))
    if d.get("license") not in ASSET_LICENSES:
        raise LibraryError(f"licencia '{d.get('license')}' no compatible ({sorted(ASSET_LICENSES)})")
    if not d.get("source"):
        raise LibraryError("el recurso debe declarar su fuente")
    s = float(p.get("size", 1.0))
    kids = []
    for ch in d.get("chains", []):
        kids.append({"prim": "chain", "pts": [[x * s for x in q] for q in ch["pts"]], "radii": [r * s for r in ch["radii"]], "mat": ch.get("mat", "skin")})
    for e in d.get("ellipsoids", []):
        kids.append({"prim": "ellipsoid", "c": [x * s for x in e["c"]], "r": [x * s for x in e["r"]], "rot": e.get("rot", [0, 0, 0]), "mat": e.get("mat", "skin")})
    if not kids:
        raise LibraryError("recurso vacío")
    return {"op": "smooth", "k": float(d.get("k", 1.0)) * s, "children": kids}, {k: np.array(v) * s for k, v in d.get("anchors", {}).items()}


def embryo_mesh(p, A=None):
    """Embrión reconstruido desde una malla anatómica externa registrada (data/mallas/registro.json), como SDF."""
    from ..render.malla_sdf import hornear
    nv = hornear(p["name"], int(p.get("res", 160)))
    node = {"prim": "volume", "name": nv, "mat": p.get("mat", "embryo_skin")}
    anc = {k: np.asarray(v, float) for k, v in (p.get("anchors") or {}).items()}
    anc.setdefault("center", np.zeros(3))
    return node, anc


ENTITIES = {
    "embryo_mesh": dict(fn=lambda p, A: embryo_mesh(p, A), scale="embrionaria", fidelity="reconstrucción de cortes seriados (fuente externa registrada)",
                        params={"name": "entrada de data/mallas/registro.json", "res": "vóxeles por lado (160)"},
                        source="ver data/mallas/registro.json (licencia y atribución por malla)", license="según registro"),
    "embryo_carnegie": dict(fn=lambda p, A: _carn.build(p), scale="embrionaria", fidelity=_carn.FIDELITY, params=_carn.PARAMS,
                            anchors=_carn.ANCHORS, source=_carn.SOURCES, license="propio", version=_carn.VERSION),
    "embryo_cs16": dict(fn=lambda p, A: _cs16.build(p), scale="embrionaria", fidelity=_cs16.FIDELITY,
                        params=_cs16.PARAMS, anchors=_cs16.ANCHORS, source=_cs16.SOURCES, license="propio", version=_cs16.VERSION),
    "embryo_cs16_v1_0": dict(fn=lambda p, A: embryo_cs16_v1_0(p), scale="embrionaria", fidelity="esquemática (CS16; ficha v1.0, pendiente de validación anatómica)",
                        params={"size": "escala del modelo (1.0)", "heartbeat": "latido on/off", "bpm": "lpm (150)",
                                "time_scale": "1 = tiempo real; <1 cámara lenta (exige time_note)", "beat_amp": "0–0,3",
                                "greatest_length_mm": "longitud máxima en mm (10)"},
                        anchors=["head", "heart", "heart_center", "eye", "hand_plate", "foot_plate", "umbilicus", "cord",
                                 "gonadal_ridge_l", "gonadal_ridge_r", "dorsal_mesentery", "hindgut", "aorta", "cut_trunk"],
                        source="Hill MA, Embryology (UNSW) CS16/CS15; Langman 15.ª p. 270; Larsen 6.ª cap. 16; Mamsen 2012", license="propio"),
    "embryo_cs13": dict(fn=lambda p, A: embryo_cs13(p), scale="embrionaria", fidelity="esquemática",
                        params={"size": "escala (1 = ~50 u. de longitud)"},
                        source="propio; proporciones según Langman/Moore (estadio de Carnegie 13–14)"),
    "amnion": dict(fn=amnion, scale="embrionaria", fidelity="esquemática", params={"size": ""}, source="propio"),
    "allantois": dict(fn=allantois, scale="embrionaria", fidelity="esquemática", params={"size": ""}, source="propio (EP01; Langman/Moore)"),
    "yolk_sac": dict(fn=yolk_sac, scale="embrionaria", fidelity="esquemática", params={"c": "[x,y,z]", "size": ""}, source="propio"),
    "tissue_block": dict(fn=tissue_block, scale="histologica", fidelity="esquemática", params={"extent": "[x,z]"}, source="propio"),
    "cell_population": dict(fn=cell_population, scale="celular", fidelity="aproximada (posiciones por simulación)",
                            params={"group": "id", "kind": "pgc|mesen|epi|rbc", "max": "≤96"}, source="propio"),
    "vessel": dict(fn=vessel, scale="histologica", fidelity="esquemática", params={"pts": "[[x,y,z]…]", "r": ""}, source="propio"),
    "ecm_fibers": dict(fn=ecm_fibers, scale="histologica", fidelity="esquemática", params={"lo": "", "hi": "", "n": "≤40", "seed": ""}, source="propio"),
    "lipid_bilayer": dict(fn=lipid_bilayer, scale="molecular", fidelity="esquemática (bicapa ~5 nm)",
                          params={"extent": "[x,z]", "spacing": "", "y": ""}, source="propio"),
    "receptor_population": dict(fn=receptor_population, scale="molecular", fidelity="esquemática (KIT: 5 dominios Ig + TM + cinasa)",
                                params={"group": "id", "max": ""}, source="propio; topología de dominios de KIT (receptor tirosina-cinasa clase III)"),
    "ligand_population": dict(fn=ligand_population, scale="molecular", fidelity="esquemática (SCF dimérico)",
                              params={"group": "id", "max": ""}, source="propio"),
    "particles": dict(fn=particles, scale="molecular", fidelity="esquemática", params={"group": "id", "material": ""}, source="propio"),
    "mitochondrion": dict(fn=mitochondrion, scale="subcelular", fidelity="esquemática", params={"c": "", "length": "", "r": ""}, source="propio"),
    "neonate": dict(fn=neonate, scale="organismo", fidelity="esquemática (silueta)", params={"size": ""}, source="propio"),
    "asset": dict(fn=asset, scale="cualquiera", fidelity="según el recurso", params={"name": "data/assets3d/<name>.json", "size": ""},
                  source="importado (licencia obligatoria)"),
}


def compose(world):
    """world = {"entities":[{"id","type","params","relation":{"at": "otro.ancla", "offset":[x,y,z]}}…]}
    → (nodo raíz, anclas {"id.ancla": vec3}, informe). Las relaciones se resuelven por anclas de entidades
    ya compuestas (el orden importa)."""
    ents = world.get("entities", [])
    if not ents or len(ents) > 48:
        raise LibraryError("un escenario necesita 1–48 entidades")
    nodes, anchors, report = [], {}, []
    for e in ents:
        t = e.get("type")
        if t not in ENTITIES:
            raise LibraryError(f"capacidad faltante — entidad '{t}' no existe (disponibles: {sorted(ENTITIES)})")
        p = dict(e.get("params", {}))
        rel = e.get("relation") or {}
        if "at" in rel:
            if rel["at"] not in anchors:
                raise LibraryError(f"relación: ancla '{rel['at']}' no existe todavía (orden de las entidades)")
            base = anchors[rel["at"]] + np.array(rel.get("offset", [0, 0, 0]), float)
            p.setdefault("c", base.tolist())
        own = {k.split(".", 1)[1]: v for k, v in anchors.items() if k.startswith(rel.get("context", "") + ".")} if rel.get("context") else {}
        if t in ("embryo_cs13", "embryo_cs16", "embryo_cs16_v1_0", "embryo_carnegie"):
            node, A = ENTITIES[t]["fn"](p, own)
        else:
            ctx = {k.split(".", 1)[1]: v for k, v in anchors.items() if "." in k}
            node, A = ENTITIES[t]["fn"](p, ctx)
        nodes.append(node)
        for k, v in A.items():
            if isinstance(v, np.ndarray):
                anchors[f"{e['id']}.{k}"] = v
            else:
                anchors[f"{e['id']}.{k}"] = v
        report.append({"id": e["id"], "type": t, "scale": ENTITIES[t]["scale"], "fidelity": ENTITIES[t]["fidelity"]})
    return {"op": "union", "children": nodes}, anchors, report


def catalog():
    by = {s: [] for s in SCALES}
    for n, e in ENTITIES.items():
        by.setdefault(e["scale"], []).append(n)
    return {"scales": SCALES, "units": SCALE_UNITS, "entities": {n: {k: v for k, v in e.items() if k != "fn"} for n, e in ENTITIES.items()},
            "by_scale": by, "missing_by_scale": [s for s in SCALES if not by.get(s)],
            "asset_licenses": sorted(ASSET_LICENSES)}


# EP00 · activos científicos del prólogo (módulo propio; no altera las entidades anteriores)
from .masters import ep00_activos as _ep00  # noqa: E402
ENTITIES.update(_ep00.ENTITIES)
