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
            "pgc_stage": "ruta"}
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
            "cresta_gonadal_der": [175, 10, h], "epitelio_celomico": [-520, -330, h], "celoma": [330, -430, h],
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
        rng = np.random.default_rng(int(p["seed"]))
        for sx in (-1, 1):                                                                     # túbulos y glomérulos
            k = 0
            while k < 7:                                                                       # túbulos dentro del mesonefros
                dx, dy = rng.uniform(-150, 150), rng.uniform(-200, 200)
                if (dx / 185) ** 2 + (dy / 235) ** 2 > 0.75 or abs(dx + sx * 45) < 60 and abs(dy + 110) < 60:
                    continue
                regions += [_cyl(sx * 345 + dx, 150 + dy, 30, "epithelium"), _cyl(sx * 345 + dx, 150 + dy, 8, "coelom")]
                k += 1
            regions += [_ecyl(sx * 285, 235, 26, 22, "vessel"),                                 # glomérulo (esquemático)
                        _cyl(sx * 470, 70, 26, "epithelium"), _cyl(sx * 470, 70, 10, "coelom")]  # conducto mesonéfrico
        lining = {"op": "shell", "t": 9.0, "children": [dict(cavity, children=[dict(coelom_space, mat="coelomic_epithelium"),
                                                                     cavity["children"][1]])]}
        # orden = prioridad (la última región que contiene el punto decide): el revestimiento celómico cubre mesonefros,
        # intestino y mesenterio; la cresta gonadal (engrosamiento del epitelio celómico) va encima.
        regions += [gut_out, _cyl(0, -120, 64, "gut"), lining, ridge_l, ridge_r]
        if p["pgc"]:
            for (cx, cy) in PGC_SITES[str(p["pgc_stage"])]:
                regions.append({"prim": "sphere", "c": [cx, cy, h], "r": 8.0, "mat": "pgc_peach"})   # ≈ 16 µm en la cara de corte
        return {"op": "nest", "children": [shape, *regions]}

    def state(self, t):
        return {"t": t, "events": []}

    def apply(self, R, st):
        pass

    def anchors(self, st):
        return {k: np.asarray(v, float) for k, v in self.A.items()}
