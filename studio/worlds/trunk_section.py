"""Mundo «trunk_cross_section»: bloque 3D de tronco embrionario humano cortado transversalmente (~T10, CS16,
≈ 5,5–6 semanas), para EP06 (corte transversal: intestino, mesenterio dorsal, aorta dorsal, mesonefros, crestas
gonadales, epitelio celómico).

Geometría REAL en 3D (no un dibujo plano): un bloque de grosor `thickness` µm en el eje craneocaudal, con la cavidad
celómica, las luces (intestino, conducto ependimario) y las superficies externas talladas como superficies; las
caras de corte muestran los tejidos por región (operador `nest`: material = estructura más interna que contiene el
punto), como una sección histológica.

Marco: x = izquierda-derecha del embrión (+x = izquierda del embrión), y = dorsal (+) / ventral (−), z = eje
craneocaudal (+z = craneal: la cara de corte visible). Unidades: µm (METERS_PER_UNIT = 1e-6).
Proporciones: esquemáticas, a partir de las figuras de referencia (Langman 15.ª fig. 16-19; Larsen 6.ª fig. 16.1),
rediseñadas; NO segmentadas de datos de imagen. Se omiten hígado y vísceras ventrales a este nivel (declarado).
"""
from __future__ import annotations

import numpy as np

CLASSIFICATION = {
    "geometry": "esquemática anatómica: proporciones de figuras de referencia, no segmentación de datos",
    "stage": "≈ CS16 (5,5–6 semanas), nivel ≈ T10",
    "pgc_distribution": "ilustrativa (en las crestas y el mesenterio dorsal, según la matriz de evidencia de EP06)",
    "omitted": ["mitad ventral (hígado, vísceras ventrales, pared ventral): bloque recortado en y = −640 µm", "vasos menores", "detalle celular del mesénquima"],
    "sources": ["Sadler TW. Langman Embriología médica, 15.ª ed., fig. 16-19", "Schoenwolf GC et al. Larsen Embriología humana, 6.ª ed., fig. 16.1",
                "Mamsen LS et al. 2012, Int J Dev Biol 56:771 (CGP a 4,5 y 5,5 semanas)"],
}

DEFAULTS = {"thickness": 500.0, "ventral_cut": -640.0, "body_rx": 900.0, "body_ry": 1000.0, "pgc": True, "seed": 6,
            "pgc_stage": "ruta", "celular": False, "relieve": 6.0, "ruta_luz": False, "linea_media": False, "eritroblastos": True}
# celular=True (V6.2/E4): la cara de corte muestra CÉLULAS 3D (epitelios columnares/seudoestratificados con núcleos,
# membranas basales y uniones apicales; mesénquima estrellado en Voronoi 3D; CGP como células) en relieve `relieve` µm
# sobre la matriz/tejido de fondo. Por defecto False: los planos existentes no cambian.
# Distribución de las CGP en la cara de corte (matriz de evidencia de EP06, Mamsen 2012):
#   "4.5" → ≈ 4,5 semanas (CRL ≈ 5 mm): epitelio del intestino posterior y mesénquima del mesenterio dorsal;
#           la cresta gonadal apenas es un engrosamiento del epitelio celómico (escala 0,45, aproximación declarada).
#   "5.5" → ≈ 5,5 semanas (CRL ≈ 9 mm): región de las crestas gonadales.
#   "ruta" → ambas poblaciones a la vez (ilustración de la ruta; no es un único instante).
PGC_SITES = {
    "4.5": [(-44, -110), (40, -142), (10, -76), (-22, -168), (0, 40), (8, 150), (-12, 90), (14, 210)],
    "5.5": [(-170, -20), (-185, 60), (-160, -95), (-192, -60), (172, -40), (182, 70), (158, 10), (190, -100)],
    "ruta": [(-170, -20), (-185, 60), (-160, -95), (172, -40), (182, 70), (0, 40), (8, 150), (-12, 90), (-44, -110)]}


def _ecyl(cx, cy, rx, ry, mat, zr=6000.0):
    """Cilindro elíptico a lo largo de z (elipsoide muy alargado: dentro del bloque es prácticamente un cilindro)."""
    return {"prim": "ellipsoid", "c": [cx, cy, 0.0], "r": [rx, ry, zr], "mat": mat}


def _cyl(cx, cy, r, mat, L=6000.0):
    return {"prim": "capsule", "a": [cx, cy, -L], "b": [cx, cy, L], "r": r, "mat": mat}


class TrunkSectionWorld:
    FEATURE = 30.0
    METERS_PER_UNIT = 1e-6

    def __init__(self, **p):
        self.p = dict(DEFAULTS, **p)
        h = self.p["thickness"] / 2.0; self.h = h
        BX, BY = self.p["body_rx"], self.p["body_ry"]
        self.A = {  # anclas (en la cara de corte visible, z = +h)
            "tubo_neural": [0, 700, h], "notocorda": [0, 440, h], "aorta_dorsal": [0, 345, h],
            "fibras_autonomas": [108, 365, h], "mesenterio_dorsal": [0, 105, h], "intestino": [0, -120, h],
            "mesonefros": [-400, 230, h], "mesonefros_der": [400, 230, h], "conducto_mesonefrico": [-470, 70, h], "cresta_gonadal": [-175, 10, h],
            "cresta_gonadal_der": [175, 10, h], "epitelio_celomico": [-520, -330, h], "celoma": [330, -430, h], "mesotelio": [-443, -66, h], "mesenquima": [-600, 330, h], "neuroepitelio": [-60, 700, h],
            "ganglio_espinal": [-230, 610, h], "pared_corporal": [-800, -500, h], "linea_media": [0, 0, h],
            "cgp_cresta": [-170, -20, h], "cgp_intestino": [-44, -110, h], "cgp_mesenterio": [-12, 90, h], "centro": [0, 50, 0]}

    # ------------------------------------------------------------------------------------------------ geometría
    def scene(self):
        p = self.p; h = self.h; BX, BY = p["body_rx"], p["body_ry"]
        body = _ecyl(0, 0, BX, BY, "mesenchyme")
        meso_l, meso_r = _ecyl(-345, 150, 205, 255, "mesonephros"), _ecyl(345, 150, 205, 255, "mesonephros")
        rk = 0.45 if str(p["pgc_stage"]) == "4.5" else 1.0                                   # cresta incipiente a 4,5 sem
        ridge_l, ridge_r = _ecyl(-175 - 40 * (1 - rk), 10, 58 * rk, 150 * rk, "ridge"), _ecyl(175 + 40 * (1 - rk), 10, 58 * rk, 150 * rk, "ridge")
        gut_out = _cyl(0, -120, 118, "mesenchyme")
        mesentery = {"prim": "box", "c": [0, 95, 0], "b": [36, 150, 6000], "mat": "mesenchyme"}
        coelom_space = _ecyl(0, -260, 735, 600, "coelom")
        cavity = {"op": "subtract", "children": [coelom_space, {"op": "smooth", "k": 18.0, "children": [
            meso_l, meso_r, ridge_l, ridge_r, gut_out, mesentery,
            {"prim": "box", "c": [0, 460, 0], "b": [1200, 190, 6000], "mat": "mesenchyme"}]}]}   # pared dorsal
        shape = {"op": "intersect", "children": [
            # mitad dorsal (como las figuras de referencia): corte ventral plano en y = ventral_cut
            {"prim": "box", "c": [0, (BY + 200 + p["ventral_cut"]) / 2, 0], "b": [BX + 200, (BY + 200 - p["ventral_cut"]) / 2, h],
             "round": 6.0, "mat": "mesenchyme"},
            {"op": "subtract", "children": [
                body,
                {"op": "union", "children": [cavity, _cyl(0, -120, 28, "gut"),                # luz intestinal
                                             _ecyl(0, 700, 14, 135, "neural")]}]}]}           # conducto ependimario
        regions = [
            body,
            _ecyl(-470, 640, 85, 230, "somite"), _ecyl(470, 640, 85, 230, "somite"),            # dermomiotomos
            {"op": "shell", "t": 9.0, "children": [_ecyl(0, 0, BX, BY, "embryo_skin")]},        # ectodermo de superficie
            _ecyl(0, 700, 112, 205, "neural"),
            _ecyl(-230, 610, 66, 86, "ganglion"), _ecyl(230, 610, 66, 86, "ganglion"),
            _cyl(0, 440, 30, "notochord"),
            _cyl(-335, 445, 38, "blood"), _cyl(335, 445, 38, "blood"),                         # venas cardinales posteriores
            _cyl(0, 345, 70, "aorta_wall"), _cyl(0, 345, 54, "blood"),                           # aorta dorsal (pared + luz)
            _ecyl(108, 365, 22, 18, "ganglion"), _ecyl(-108, 365, 22, 18, "ganglion"),          # fibras/ganglios autónomos
            meso_l, meso_r]
        for (tx, ty) in self._tubulos():                                                   # túbulos dentro del mesonefros
            regions += [_cyl(tx, ty, 30, "epithelium"), _cyl(tx, ty, 8, "coelom")]
        for sx in (-1, 1):                                                                     # glomérulos y conductos
            regions += [_ecyl(sx * 285, 235, 26, 22, "vessel"),                                 # glomérulo (esquemático)
                        _cyl(sx * 470, 70, 26, "epithelium"), _cyl(sx * 470, 70, 10, "coelom")]  # conducto mesonéfrico
        lining = {"op": "shell", "t": 9.0, "children": [dict(cavity, children=[dict(coelom_space, mat="coelomic_epithelium"),
                                                                     cavity["children"][1]])]}
        # orden = prioridad (la última región que contiene el punto decide): el revestimiento celómico cubre mesonefros,
        # intestino y mesenterio; la cresta gonadal (engrosamiento del epitelio celómico) va encima.
        regions += [gut_out, _cyl(0, -120, 64, "gut"), lining, ridge_l, ridge_r]
        if p["pgc"] and not p["celular"]:
            for (cx, cy) in PGC_SITES[str(p["pgc_stage"])]:
                regions.append({"prim": "sphere", "c": [cx, cy, h], "r": 8.0, "mat": "pgc_peach"})   # ≈ 16 µm en la cara de corte
        if not p["celular"]:
            return {"op": "nest", "children": [shape, *regions]}
        return self._celular(shape, regions, cavity, lining)

    def _tubulos(self):
        rng = np.random.default_rng(int(self.p["seed"])); out = []
        for sx in (-1, 1):
            k = 0
            while k < 7:
                dx, dy = rng.uniform(-150, 150), rng.uniform(-200, 200)
                if (dx / 185) ** 2 + (dy / 235) ** 2 > 0.75 or abs(dx + sx * 45) < 60 and abs(dy + 110) < 60:
                    continue
                out.append((sx * 345 + dx, 150 + dy)); k += 1
        return out

    def _celular(self, shape, regions, cavity, lining):
        """Cara de corte celular: fondo (tejido/matriz) rebajado `relieve` µm + células 3D que llegan al plano de corte."""
        p = self.p; h = self.h; d = float(p["relieve"]); BX, BY = p["body_rx"], p["body_ry"]
        z = [h - 60.0, h + 1.0]
        def epi(c, r, ap, H, sp, mat, nuc=(0.25, 0.6), gap=0.5, bm=0.6, seed=1):
            return {"prim": "epi_tubo", "c": list(c), "r": list(r), "apical": ap, "height": H, "spacing": sp, "gap": gap,
                    "bm": bm, "nuc": list(nuc), "z": z, "seed": seed, "mat": mat}
        rk = 0.45 if str(p["pgc_stage"]) == "4.5" else 1.0
        cel = [
            epi((0, 700), (112, 205), "in", 230, 6.0, "neural", (0.1, 0.9), seed=2),                # neuroepitelio seudoestratificado
            epi((0, -120), (64, 64), "in", 40, 6.5, "epithelium", (0.15, 0.85), seed=3),             # endodermo del intestino (color distinto de las CGP)
            epi((0, 440), (30, 30), "in", 30, 11.0, "notochord", (0.4, 0.6), seed=4),
            epi((0, 345), (54, 54), "in", 2.5, 14.0, "endothelium", (0.5, 0.5), gap=0.3, bm=0.6, seed=5),   # endotelio aórtico
            epi((-335, 445), (38, 38), "in", 2.5, 14.0, "endothelium", (0.5, 0.5), gap=0.3, bm=0.6, seed=6),
            epi((335, 445), (38, 38), "in", 2.5, 14.0, "endothelium", (0.5, 0.5), gap=0.3, bm=0.6, seed=7),
            epi((0, 0), (BX - 7, BY - 7), "out", 7, 12.0, "embryo_skin", (0.5, 0.5), seed=8),        # ectodermo de superficie
        ]
        for i, (tx, ty) in enumerate(self._tubulos()):
            cel.append(epi((tx, ty), (30, 30), "in", 24, 7.0, "epithelium", (0.3, 0.6), seed=20 + i))
        for sx in (-1, 1):
            cel.append(epi((sx * 470, 70), (26, 26), "in", 18, 7.0, "epithelium", (0.3, 0.6), seed=40 + sx))
        # revestimiento celómico (mesotelio cúbico) sobre las vísceras y la pared, sólo junto a la cavidad; la cresta gonadal
        # es el mismo epitelio engrosado y proliferante (seudoestratificado)
        org = [((-345, 150), (205, 255)), ((345, 150), (205, 255)), ((0, -120), (118, 118))]
        lin = [epi(c, (r[0] - 8, r[1] - 8), "out", 8, 10.0, "coelomic_epithelium", (0.4, 0.6), seed=50 + i) for i, (c, r) in enumerate(org)]
        lin.append(epi((0, -260), (743, 608), "in", 8, 10.0, "coelomic_epithelium", (0.4, 0.6), seed=55))
        mask = {"op": "shell", "t": 14.0, "children": [lining["children"][0]]}
        cel.append({"op": "intersect", "children": [{"op": "union", "children": lin}, mask]})
        ridges = []
        for sx in (-1, 1):                                       # cresta: epitelio celómico engrosado (no enmascarado)
            cx = sx * (175 + 40 * (1 - rk)); rr = (58 * rk, 150 * rk); H = 22 * rk
            cel.append(epi((cx, 10), (rr[0] - H, rr[1] - H), "out", H, 6.0, "ridge", (0.15, 0.85), seed=60 + sx))
            ridges.append({"op": "shell", "t": H / 2 + 1.5, "children": [_ecyl(cx, 10, rr[0] - H / 2, rr[1] - H / 2, "ridge")]})
        # mesénquima: células estrelladas en Voronoi 3D fuera de epitelios, luces y del revestimiento
        excl = [_ecyl(0, 700, 112, 205, "neural"), _cyl(0, -120, 64, "gut"), _cyl(0, 440, 30, "notochord"),
                _cyl(0, 345, 56, "blood"), _cyl(-335, 445, 40, "blood"), _cyl(335, 445, 40, "blood"),
                *ridges,
                {"op": "shell", "t": 16.0, "children": [lining["children"][0]]},
                {"op": "shell", "t": 9.0, "children": [_ecyl(0, 0, BX, BY, "embryo_skin")]}]
        excl += [_cyl(tx, ty, 32, "epithelium") for (tx, ty) in self._tubulos()] + [_cyl(sx * 470, 70, 28, "epithelium") for sx in (-1, 1)]
        pgc = []
        if p["pgc"]:
            for i, (cx, cy) in enumerate(PGC_SITES[str(p["pgc_stage"])]):
                body = {"prim": "ellipsoid", "c": [cx, cy, h - 3.0], "r": [8.0, 7.0, 7.5], "mat": "pgc_peach"}   # CGP ≈ 15 µm
                pgc.append({"op": "nest", "children": [body, {"prim": "sphere", "c": [cx + 0.8, cy + 0.5, h - 3.0], "r": 4.2, "mat": "pgc_peach_nucleus"}]})
                excl.append({"prim": "sphere", "c": [cx, cy, h - 3.0], "r": 10.0, "mat": "pgc_peach"})
        mes = {"prim": "mesen_field", "y0": 5000.0, "amp": 0.0, "half": 0.25, "spacing": 13.0, "r": [3.6, 4.5], "gap": 0.6,
               "density": 0.9, "seed": 11, "box": [0.0, 0.0, h - 18.0, BX, BY, 18.0], "mat": "mesen_cell", "nuc_mat": "c1_nucleoplasma"}
        cel.append({"op": "subtract", "children": [mes, *excl]})
        # CGP: célula cortada por el plano (citoplasma + núcleo en la cara de corte)
        if p["eritroblastos"]:   # eritroblastos primitivos (nucleados, aprox. 10–12 µm) en la luz de aorta y cardinales
            rng = np.random.default_rng(31)
            for (vx, vy, vr, nn) in ((0, 345, 54, 26), (-335, 445, 38, 12), (335, 445, 38, 12)):
                pts = []
                while len(pts) < nn:
                    a, r = rng.uniform(0, 2 * np.pi), vr - 9 - (vr - 9) * rng.random() ** 1.6
                    q = (vx + r * np.cos(a), vy + r * np.sin(a))
                    if all((q[0] - o[0]) ** 2 + (q[1] - o[1]) ** 2 > 11.5 ** 2 for o in pts): pts.append(q)
                for (qx, qy) in pts:
                    zc = h - 1.5 * rng.random()          # cortados por el plano: el núcleo asoma en la cara de corte
                    cel.append({"op": "nest", "children": [
                        {"prim": "ellipsoid", "c": [qx, qy, zc], "r": [5.6, 5.6, 4.6], "mat": "blood"},
                        {"prim": "sphere", "c": [qx + 0.5, qy, zc], "r": 2.4, "mat": "c1_nucleoplasma"}]})
        pex = [{"prim": "sphere", "c": c["children"][0]["c"], "r": 9.0, "mat": "pgc_peach"} for c in pgc]
        celu = {"op": "union", "children": cel}
        if pex:                                                  # ninguna célula vecina invade a la CGP
            celu = {"op": "subtract", "children": [celu, *pex]}
        cells = {"op": "intersect", "children": [{"op": "union", "children": [celu] + pgc}, shape]}
        if p["eritroblastos"]:   # luz vascular: plasma claro bajo los eritroblastos
            regions = [dict(r, mat="ecm_hidratada") if r.get("mat") == "blood" else r for r in regions]
        base = {"op": "nest", "children": [{"op": "intersect", "children": [shape, {"prim": "box", "c": [0, 0, -1000.0], "b": [5000, 5000, 1000.0 + h - d], "mat": "mesenchyme"}]}, *regions]}
        extra = []
        zf = h + 4.0
        if p["ruta_luz"]:      # ruta migratoria (convención gráfica): saco vitelino (ventral, fuera del bloque) → intestino
            for sx in (-1, 1):  # posterior → mesenterio dorsal → pared dorsal → crestas, a ambos lados de la línea media
                pts = [[0, -700, zf], [0, -150, zf], [0, 60, zf], [0, 230, zf], [sx * 70, 250, zf], [sx * 150, 160, zf], [sx * 175, 40, zf]]
                extra.append({"prim": "chain", "pts": pts, "radii": [7.0] * len(pts), "k": 30.0, "mat": "ruta_luz"})
        if p["linea_media"]:
            extra.append({"prim": "capsule", "a": [0, -660, zf], "b": [0, 960, zf], "r": 5.0, "mat": "ruta_luz"})
        if extra:
            return {"op": "union", "children": [{"op": "union", "children": [base, cells]}, *extra]}
        return {"op": "union", "children": [base, cells]}  # noqa

    def state(self, t):
        return {"t": t, "events": []}

    def apply(self, R, st):
        pass

    def anchors(self, st):
        return {k: np.asarray(v, float) for k, v in self.A.items()}
