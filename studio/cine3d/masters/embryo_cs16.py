"""Activo maestro · Embrión humano, estadio de Carnegie 16 — v1.1 (Fase A.1, 2026-12).

Patrimonio permanente del estudio: versionado, con fuentes y limitaciones declaradas. La v1.0 se conserva como
entidad `embryo_cs16_v1_0` en library.py (no se modifica).

Sistema de coordenadas (vista lateral izquierda = cámara en +z):
  plano x-y = plano sagital; +z = lado izquierdo del embrión; el eje corporal sigue un arco (curvatura en C)
  centrado en el origen; dorsal = hacia fuera del arco; ventral = hacia el centro; cabeza arriba-izquierda.

Cambios v1.0 → v1.1 (ver docs/studio/fase_a1/AUDITORIA_CS16_V1_0.md):
- cabeza reconstruida por regiones: prominencia mesencefálica (vértice de la flexura cefálica), prosencéfalo con
  vesículas telencefálicas, rombencéfalo con depresión del techo del IV ventrículo, flexura cervical;
- cara: prominencia frontonasal, fositas nasales con rebordes nasales medial y lateral, prominencias maxilar y
  mandibular (arco 1), arco hioideo (2), seno cervical (arcos 3-4 hundidos);
- región óptica: copa óptica con anillo de pigmento retiniano y cristalino (vesícula) más claro, ligeramente
  elevada sobre la superficie; fisura coroidea ventral ⚑ (ver ficha); sin párpados;
- seis montículos auriculares alrededor del primer surco faríngeo (3 en el arco 1, 3 en el arco 2);
- corazón INTERNO: la prominencia cardíaca es pared corporal (piel) que lo cubre; las cavidades sólo se ven a
  través de una ventana de pared translúcida (`heart_window=True`) o en corte;
- miembros: esbozos de base ancha implantados en la pared ventrolateral, aplanados, con placa de la mano
  (superior) y placa del pie (inferior), dirigidos ventrocaudalmente;
- superficie lisa (desplazamiento mínimo): el relieve lo dan la geometría y la luz, no el ruido;
- material de superficie propio (`embryo_skin`), sin moteado.
"""
from __future__ import annotations
import math
import numpy as np

VERSION = "1.1"
FIDELITY = "esquemática anatómica (CS16 v1.1; pendiente de validación del director médico)"
SOURCES = ("Hill MA, Embryology (UNSW): Carnegie Stage 16 y 17; Langman 15.ª ed. esp. (cap. 17 cabeza y cuello, "
           "p. 270 gónada); Larsen 6.ª ed.; Mamsen 2012. Detalle y grado de verificación: "
           "docs/studio/fase_a1/REFERENCIAS_CS16_VERIFICADAS.md")
PARAMS = {"size": "escala (1.0)", "heartbeat": "latido on/off", "bpm": "lpm (150)", "time_scale": "1 = tiempo real",
          "beat_amp": "contracción lineal máx. de las cavidades (0,12; aproximación pedagógica)",
          "beat_rise": "subida de la sístole en fracción del ciclo (EP00: 0,32 ≈ 3 fotogramas a 24 fps; convención 4)",
          "prominence_beat": "pulsación de la prominencia cardíaca externa, pared intacta (EP00: 0,035; convención 4)",
          "cut_detail": "EP00: topografía ampliada del corte del tronco (venas cardinales posteriores, túbulos mesonéfricos, "
                        "epitelio celómico, esclerotomo y dermomiotomo); esquemática, Langman/Larsen; off por defecto",
          "heart_window": "pared de la prominencia cardíaca translúcida (ventana anatómica)",
          "greatest_length_mm": "longitud máxima (10)",
          "surface_only": "Fase A.4: sólo superficie externa, material único (evaluación)",
          "body_volume": "Fase A.4: superficie externa desde un volumen horneado (evaluación; sin órganos internos)"}
ANCHORS = ["head", "mesencephalon", "forebrain", "hindbrain", "eye", "nasal_pit", "maxillary", "mandibular", "hyoid_arch",
           "auricular_hillocks", "cervical_sinus", "heart", "heart_center", "liver", "hand_plate", "foot_plate", "umbilicus",
           "cord", "tail", "gonadal_ridge_l", "gonadal_ridge_r", "dorsal_mesentery", "hindgut", "aorta", "cut_trunk"]


# Región cefálica del prototipo híbrido (Fase A.2): caja [lo, hi] en unidades del modelo (size = 1)
HEAD_BOX = ([-21.5, -3.5, -9.0], [3.5, 21.5, 9.0])


def _arc(th, R):
    t = math.radians(th); return np.array([R * math.cos(t), R * math.sin(t), 0.0])


def _interp(table, x):
    xs, ys = zip(*table); return float(np.interp(x, xs, ys))


def _ell(c, r, rot=0.0, mat=None):
    n = {"prim": "ellipsoid", "c": [float(v) for v in c], "r": [float(v) for v in r], "rot": [0, 0, float(rot)]}
    if mat: n["mat"] = mat
    return n


def _surf_z(c, r, x, y, inset=0.0):
    """z de la superficie lateral (+z) de un elipsoide alineado en (x, y): para apoyar estructuras en la piel."""
    u = 1 - ((x - c[0]) / r[0]) ** 2 - ((y - c[1]) / r[1]) ** 2
    return c[2] + r[2] * math.sqrt(max(u, 0.0)) - inset


V11_IDENT = {"head_scale": 1.0, "head_dx": 0.0, "head_dy": 0.0, "head_rot": 0.0, "trunk_k": 1.0, "R_k": 1.0,
             "tail_k": 1.0, "mes_k": 1.0, "face_k": 1.0, "sinus_dz": 0.0,
             "outflow_cover": 0.0}
# v1.2 candidata: valores del ajuste acotado documentado en docs/studio/fase_a5/CS16_V1_2_CORRECCIONES.md
# ajuste posterior al ajuste (revisión visual, documentado): con la región cefálica desplazada, la esfera del seno
# cervical queda sobre una superficie más saliente (+0,78 u) y forma una «copa» circular artificial con reborde. Con
# +1,8 u queda una depresión suave y somera (profundidad medida 0,42 u frente a 1,22 u en v1.1); en el CS16 el
# segundo arco cubre los arcos 3–4 y el seno cervical se está cerrando. Pendiente de validación médica.
# outflow_cover: en v1.2 el arco 1 (que en v1.1 cubría el extremo del tracto de salida) sube con la cara y el tracto
# de salida asoma por la pared (1,5 % de su superficie, ≤0,03 mm). Sin mover el corazón, se añade pared corporal sólo
# sobre el tracto de salida (su elipsoide + 0,45 u, unido a la prominencia cardíaca). Pendiente de validación médica.
V12_POST = {"sinus_dz": 1.8, "outflow_cover": 0.45}
NECK_F = 1.0  # v1.2: fracción con que el cuello sigue a la región cefálica (fija; ver informe)
V12 = {"head_scale": 1.014, "head_rot": -1.437, "head_dx": 2.426, "head_dy": 4.586, "trunk_k": 0.979, "R_k": 0.997, "tail_k": 1.001, "mes_k": 1.031, "face_k": 0.976}


def build(p):
    s = float(p.get("size", 1.0)); R = 12.0 * s
    beat = bool(p.get("heartbeat", True)); bpm = float(p.get("bpm", 150.0)); ts = float(p.get("time_scale", 1.0))
    amp = float(p.get("beat_amp", 0.12)); window = bool(p.get("heart_window", False))
    rise = p.get("beat_rise"); rise = float(rise) if rise else None      # EP00: subida de la sístole (fracción del ciclo)
    prom_beat = float(p.get("prominence_beat", 0.0))                    # EP00: pulsación de la prominencia externa
    S = lambda v: [x * s for x in v]  # noqa: E731
    # Fase A.5 · v1.2 candidata (opt-in, version="1.2"): corrección mínima de proporciones guiada por la referencia
    # morfológica NIH 3D (ver V12 y docs/studio/fase_a5). Con version="1.1" (defecto) todo es idéntico a v1.1.
    cfg = dict(V11_IDENT); cfg.update(dict(V12, **V12_POST) if str(p.get("version", "1.1")) == "1.2" else {})
    for k in V11_IDENT:
        if k in p: cfg[k] = float(p[k])
    hs, hrot = cfg["head_scale"], cfg["head_rot"]
    piv = np.array([-1.6, 13.2, 0.0]) * s  # pivote: rombencéfalo (la región que mejor coincide con la referencia)
    _ca, _sa = math.cos(math.radians(hrot)), math.sin(math.radians(hrot))

    def HT(c):  # región cefálica: giro en el plano sagital + escala uniforme alrededor del pivote + traslación
        d = np.asarray(c, float) - piv
        d = np.array([_ca * d[0] - _sa * d[1], _sa * d[0] + _ca * d[1], d[2]]) * hs
        return (piv + d + np.array([cfg["head_dx"], cfg["head_dy"], 0.0]) * s).tolist()
    SH = lambda v: HT(S(v))  # noqa: E731   vesículas encefálicas, ojo, techo del IV ventrículo
    SR = lambda v: [x * s * hs for x in v]  # noqa: E731
    fk = cfg["face_k"]  # cara y arcos faríngeos: siguen la traslación/escala cefálica sólo en la fracción fk (0..1),
    # para que permanezcan entre el prosencéfalo y la prominencia cardíaca (relación anatómica)

    def FT(c):
        c = np.asarray(c, float); return (c + (np.asarray(HT(c)) - c) * fk).tolist()
    SF = lambda v: FT(S(v))  # noqa: E731
    fs = 1.0 + (hs - 1.0) * fk
    SRF = lambda v: [x * s * fs for x in v]  # noqa: E731
    R = R * cfg["R_k"]
    # ------------------------------------------------------------------ tronco (curvatura en C)
    ths = [104, 84, 62, 40, 16, -10, -36, -62, -86, -108]
    tk_ = cfg["tail_k"]; _tl = lambda t: t if t >= -36 else -36 + (t + 36) * tk_  # noqa: E731  extensión del arco caudal
    ths = [_tl(t) for t in ths]
    rad = [5.4, 5.6, 5.9, 6.2, 6.3, 6.0, 5.3, 4.1, 2.7, 1.3]
    rad = [r * s * cfg["trunk_k"] for r in rad]
    pts = [_arc(t, R).tolist() for t in ths]
    pts[-1] = (_arc(_tl(-112), R * 0.9)).tolist()
    trunk = {"prim": "chain", "pts": pts, "radii": rad, "k": 2.5 * s}
    # dorsal: relieve suave del tubo neural a lo largo de la línea media (sin somitas en superficie: CS16)
    ridge = {"prim": "chain", "pts": [(_arc(t, R + _interp(list(zip(ths[::-1], rad[::-1])), t) * 0.78)).tolist() for t in range(100, -100, -25)],
             "radii": [2.0 * s] * 8, "k": 1.5 * s}
    # ------------------------------------------------------------------ cabeza (por regiones)
    mes_c = SH([-8.4, 14.6, 0]); mes_r = [x * cfg["mes_k"] for x in SR([6.4, 6.0, 5.6])]          # prominencia mesencefálica (vértice)
    hind_c = SH([-1.6, 13.2, 0]); hind_r = SR([5.6, 5.0, 5.0])        # rombencéfalo (dorsal, hacia el cuello)
    fore_c = SH([-13.6, 7.2, 0]); fore_r = SR([6.6, 7.0, 6.2])        # prosencéfalo (diencéfalo + telencéfalo)
    tel_c = SH([-15.4, 9.6, 0]); tel_r = SR([4.6, 4.8, 4.2])          # vesículas telencefálicas (bilaterales, z ±)
    head = [_ell(mes_c, mes_r, 10 + hrot), _ell(hind_c, hind_r, -20 + hrot), _ell(fore_c, fore_r, -25 + hrot),
            _ell([tel_c[0], tel_c[1], 2.4 * s * hs], tel_r, -30 + hrot), _ell([tel_c[0], tel_c[1], -2.4 * s * hs], tel_r, -30 + hrot)]
    # cara (ventral del prosencéfalo, apoyada sobre la prominencia cardíaca)
    fn_c = SF([-13.4, 1.6, 0]); fn_r = SRF([3.4, 3.6, 3.0])           # prominencia frontonasal
    # arcos faríngeos: bandas de ventral (cerca de la línea media, sobre el corazón) a dorsal (hacia el rombencéfalo)
    ARCH = {1: (SF([-10.2, 0.2, 2.6]), SF([-7.2, 5.6, 4.5]), 1.55 * s * fs), 2: (SF([-8.0, -1.4, 2.4]), SF([-4.9, 5.9, 4.3]), 1.4 * s * fs),
            3: (SF([-6.0, -2.0, 2.2]), SF([-3.1, 5.2, 3.8]), 0.85 * s * fs)}
    max_c = SF([-9.6, 4.0, 0]); max_r = SRF([2.2, 1.4, 4.6])           # proceso maxilar (arco 1, bajo el ojo)
    man_c = list((np.array(ARCH[1][0]) + np.array(ARCH[1][1])) / 2 * [1, 1, 0]); man_r = SRF([1.6, 2.8, 4.4])
    hy_c = list((np.array(ARCH[2][0]) + np.array(ARCH[2][1])) / 2 * [1, 1, 0]); hy_r = SRF([1.4, 2.8, 4.2])
    face = [_ell(fn_c, fn_r, -40 + hrot * fk), _ell(max_c, max_r, 15 + hrot * fk)]
    for k, (v, d, r) in ARCH.items():
        for sg in (1, -1):
            face.append({"prim": "capsule", "a": [v[0], v[1], sg * v[2]], "b": [d[0], d[1], sg * d[2]], "r": r})
    face.append({"prim": "capsule", "a": SF([-10.2, 0.2, 0.0]), "b": SF([-10.2, 0.2, 2.6]), "r": 1.55 * s * fs})  # arcos 1 unidos en la línea media
    # cuello / flexura cervical: puente entre rombencéfalo y tronco
    # v1.2: el cuello (puente rombencéfalo–tronco) sigue a la región cefálica en la fracción NECK_F (acoplamiento
    # geométrico fijo, no ajustado): evita que entierre los arcos faríngeos desplazados
    _nk = np.asarray(S([-2.2, 8.4, 0])); _nk = (_nk + (np.asarray(HT(_nk)) - _nk) * NECK_F).tolist()
    neck = _ell(_nk, S([5.4, 5.0, 5.0]), -30 + hrot * NECK_F)
    # ------------------------------------------------------------------ prominencias ventrales
    hcen = np.array(S([-1.4, -1.6, 0.0]))  # caudal y ventral a los arcos: la cara descansa sobre la prominencia
    prom_r = S([6.6, 6.0, 6.4])                                      # prominencia cardíaca (pared corporal)
    liver_c = S([3.0, -7.0, 0]); liver_r = S([6.0, 5.0, 5.8])        # prominencia hepática
    prom = _ell(hcen, prom_r, 25, "body_wall" if window else None)
    if beat and not window and prom_beat > 0:  # EP00: la prominencia EXTERNA acompaña al latido (pared intacta; convención 4)
        prom = {"op": "beat", "c": hcen.tolist(), "bpm": bpm, "amp": prom_beat, "offset": 0.12, "time_scale": ts,
                **({"rise": rise} if rise else {}), "children": [prom]}
    if cfg["outflow_cover"] > 0:  # v1.2: pared corporal sobre el tracto de salida (ver V12_POST)
        oc = cfg["outflow_cover"] * s
        cover = _ell(hcen + S([-2.4, 2.8, 0.4]), [1.9 * s + oc, 2.8 * s + oc, 1.9 * s + oc], 20)
        prom = {"op": "smooth", "k": 1.0 * s, "children": [prom, cover], **({"mat": "body_wall"} if window else {})}
    # miembros: base ancha en la pared ventrolateral → placa aplanada, dirigidos ventrocaudalmente
    def limb(th, base_r, plate, fwd, length):
        t = math.radians(th); inward = np.array([-math.cos(t), -math.sin(t), 0.0]); caudal = np.array([math.sin(t), -math.cos(t), 0.0])
        rr = _interp(list(zip(ths[::-1], rad[::-1])), th)
        dv = caudal * fwd + inward * (1 - fwd); dv /= np.linalg.norm(dv)
        base = _arc(th, R - rr * 0.35) + np.array([0, 0, rr * 0.62])
        tip = base + dv * length + np.array([0, 0, plate * 0.7])
        stalk = {"prim": "cone", "a": base.tolist(), "b": tip.tolist(), "ra": base_r, "rb": plate * 0.62}
        ang = math.degrees(math.atan2(dv[1], dv[0]))
        pc = tip + dv * plate * 0.55
        pl = _ell(pc, [plate * 1.0, plate * 1.05, plate * 0.36], ang)
        return [stalk, pl], pc
    arm, hand = limb(50, 2.5 * s, 2.5 * s, 0.62, 3.6 * s)  # nivel cervicotorácico, a la altura del corazón
    leg, foot = limb(-70, 2.1 * s, 1.95 * s, 0.65, 2.6 * s)
    # cordón umbilical: corto, grueso, sale ventral y caudal a la prominencia hepática
    um = np.array(S([-0.6, -11.2, 0.0]))
    cord = {"prim": "chain", "pts": [um.tolist(), (um + S([-2.6, -2.6, 0.3])).tolist(), (um + S([-4.6, -4.8, 0.6])).tolist()],
            "radii": S([3.3, 3.1, 3.0]), "k": 1.0 * s}
    body = {"op": "smooth", "k": 2.2 * s, "children": [trunk, ridge, neck, _ell(liver_c, liver_r, 0), cord] + arm + leg}
    headn = {"op": "smooth", "k": 2.6 * s, "children": head}
    facen = {"op": "smooth", "k": 1.0 * s, "children": face}
    outer = {"op": "smooth", "k": 2.0 * s, "children": [body, headn]}
    outer = {"op": "smooth", "k": 1.1 * s, "children": [outer, facen]}
    outer = {"op": "smooth", "k": 1.4 * s, "children": [outer, prom]}
    # depresiones: techo del IV ventrículo, seno cervical, surco faríngeo 1 (entre arcos 1 y 2), fositas nasales
    # surco faríngeo 1 (entre arcos 1 y 2) y seno cervical (caudal al arco 2, donde se hunden 3-4)
    g0, g1 = (np.array(ARCH[1][0]) + ARCH[2][0]) / 2, (np.array(ARCH[1][1]) + ARCH[2][1]) / 2
    dents = [{"prim": "sphere", "c": SH([-0.4, 18.4, 0]), "r": 2.6 * s * hs}]  # techo del IV ventrículo
    for sg in (1, -1):
        dents += [{"prim": "capsule", "a": [g0[0], g0[1] + 1.0 * s, sg * (g0[2] + 0.9 * s)], "b": [g1[0], g1[1], sg * (g1[2] + 0.9 * s)], "r": 0.38 * s * fs},
                  {"prim": "sphere", "c": SF([-2.0, 4.6, sg * (4.9 + cfg["sinus_dz"])]), "r": 1.35 * s * fs}]
    _nxy = SF([-14.6, 0.6, 0]); nz = _surf_z(fn_c, fn_r, _nxy[0], _nxy[1], 0.2 * s * fs)
    nasal = [[_nxy[0], _nxy[1], nz], [_nxy[0], _nxy[1], -nz]]
    dents += [{"prim": "sphere", "c": c, "r": 1.05 * s * fs} for c in nasal]
    outer = {"op": "subtract", "k": 0.6 * s, "children": [outer] + dents}
    # rebordes nasales (medial y lateral) y montículos auriculares (3 + 3 alrededor del surco 1)
    rims = []
    for sg in (1, -1):
        _a, _b = SF([-15.6, 0.4, 0]), SF([-13.5, 0.9, 0])
        rims += [_ell([_a[0], _a[1], sg * (nz - 0.3 * s * fs)], SRF([0.7, 1.3, 0.7]), 10 + hrot * fk),
                 _ell([_b[0], _b[1], sg * (nz - 0.1 * s * fs)], SRF([0.7, 1.4, 0.7]), -10 + hrot * fk)]
    hill = []  # 3 en el borde caudal del arco 1 y 3 en el craneal del arco 2, junto al extremo dorsal del surco 1
    for sg in (1, -1):
        for k, side in ((1, 0.55), (2, -0.55)):
            v, d, r = ARCH[k]
            for f in (0.6, 0.74, 0.88):
                c = np.array(v) + (np.array(d) - v) * f + (g1 - ARCH[k][1]) * 0.35
                hill.append({"prim": "sphere", "c": [c[0], c[1], sg * (c[2] + r * 0.55)], "r": 0.5 * s * fs})
    outer = {"op": "smooth", "k": 0.45 * s, "children": [outer] + rims + hill}
    outer = {"op": "displace", "amp": 0.03 * s, "freq": 0.35 / s, "children": [outer]}  # superficie lisa, sin moteado
    # ------------------------------------------------------------------ corazón interno (cavidades con latido)
    ch = [("atria", hcen + S([2.0, 2.2, 0]), S([3.6, 3.0, 4.6]), 0.0),
          ("ventricle", hcen + S([-0.8, -0.8, 0]), S([4.6, 4.2, 4.8]), 0.12),
          ("outflow", hcen + S([-2.4, 2.8, 0.4]), S([1.9, 2.8, 1.9]), 0.20)]
    chambers = []
    for name, c, r, off in ch:
        e = _ell(c, r, 20, "myocardium")
        chambers.append({"op": "beat", "c": c.tolist(), "bpm": bpm, "amp": amp, "offset": off, "time_scale": ts,
                         **({"rise": rise} if rise else {}), "children": [e]} if beat else e)
    heart = {"op": "smooth", "k": 0.8 * s, "children": chambers, "mat": "myocardium"}
    # ------------------------------------------------------------------ interior para cortes (topografía del tronco)
    def along(off, rr, z=0.0, th0=96, th1=-100, n=9):
        P, Rr = [], []
        for th in np.linspace(th0, th1, n):
            r = _interp(list(zip(ths[::-1], rad[::-1])), th)
            P.append((_arc(th, R + r * off) + [0, 0, z * r]).tolist()); Rr.append(max(0.22 * s, r * rr))
        return P, Rr
    nt, ntr = along(0.56, 0.2); lum, lumr = along(0.56, 0.06)
    no, nor = along(0.3, 0.06)
    ao, aor = along(0.12, 0.1, 0.0, 50, -84, 7)                    # aorta dorsal (tramo fusionado, ventral a la notocorda)
    gu, gur = along(-0.42, 0.14, 0, 40, -100); gl, glr = along(-0.42, 0.06, 0, 40, -100)
    me, mer = along(-0.16, 0.05, 0, 40, -88, 7)                    # mesenterio dorsal: une intestino y pared dorsal
    mn_l, mnr = along(0.06, 0.15, 0.46, 30, -80, 6); mn_r, _ = along(0.06, 0.15, -0.46, 30, -80, 6)
    gr_l, grr = along(-0.1, 0.08, 0.26, 10, -60, 5); gr_r, _ = along(-0.1, 0.08, -0.26, 10, -60, 5)  # medial al mesonefros
    co_l, cor = along(-0.36, 0.17, 0.36, 50, -88, 7); co_r, _ = along(-0.36, 0.17, -0.36, 50, -88, 7)
    cav = {"op": "union", "children": [
        {"prim": "chain", "pts": lum, "radii": lumr}, {"prim": "chain", "pts": gl, "radii": glr},
        {"prim": "chain", "pts": co_l, "radii": cor}, {"prim": "chain", "pts": co_r, "radii": cor},
        {"prim": "chain", "pts": ao, "radii": [r * 0.55 for r in aor]}]}
    outer_analytic = outer
    hv = p.get("head_volume")
    if hv:  # Fase A.2 · prototipo híbrido: la región cefálica procede de una SDF precalculada desde malla
        lo, hi = np.array(HEAD_BOX[0]) * s, np.array(HEAD_BOX[1]) * s
        box = {"prim": "box", "c": ((lo + hi) / 2).tolist(), "b": ((hi - lo) / 2).tolist(), "round": 0.0}
        outer = {"op": "union", "children": [{"op": "subtract", "children": [outer, box]},
                                             {"op": "intersect", "children": [{"prim": "volume", "name": hv}, box]}]}
    detail = bool(p.get("cut_detail"))
    if detail:  # EP00 · túbulos mesonéfricos (luz) como cavidades del corte
        for z in (0.46, -0.46):
            for dz in (-0.07, 0.07):
                tl, tlr = along(0.06 + dz * 0.6, 0.035, z + dz, 30, -80, 6)
                cav["children"].append({"prim": "chain", "pts": tl, "radii": tlr})
    shape = {"op": "subtract", "children": [outer, cav]}
    pre = []
    if detail:  # EP00 · capas que deben quedar DEBAJO (en `nest` el hijo posterior prevalece)
        for z in (0.36, -0.36):
            cl, clr = along(-0.36, 0.17 * 1.22, z, 50, -88, 7)
            pre.append({"prim": "chain", "pts": cl, "radii": clr, "mat": "epithelium"})        # epitelio celómico
        sc_, scr = along(0.3, 0.15); pre.append({"prim": "chain", "pts": sc_, "radii": scr, "mat": "mesen_cell"})  # esclerotomo
        for z in (0.44, -0.44):
            dm, dmr = along(0.5, 0.09, z, 90, -96, 9); pre.append({"prim": "chain", "pts": dm, "radii": dmr, "mat": "somite"})  # dermomiotomo
        for z in (0.36, -0.36):
            pc, pcr = along(0.22, 0.06, z, 30, -80, 6); pre.append({"prim": "chain", "pts": pc, "radii": pcr, "mat": "endothelium"})  # v. cardinal posterior
    tissues = pre + [
        {"prim": "chain", "pts": nt, "radii": ntr, "mat": "neural"},
        {"prim": "chain", "pts": no, "radii": nor, "mat": "notochord"},
        {"prim": "chain", "pts": ao, "radii": aor, "mat": "vessel"},
        {"prim": "chain", "pts": me, "radii": mer, "mat": "mesen_cell"},
        {"prim": "chain", "pts": gu, "radii": gur, "mat": "gut"},
        {"prim": "chain", "pts": mn_l, "radii": mnr, "mat": "epithelium"}, {"prim": "chain", "pts": mn_r, "radii": mnr, "mat": "epithelium"},
        {"prim": "chain", "pts": gr_l, "radii": grr, "mat": "ridge"}, {"prim": "chain", "pts": gr_r, "radii": grr, "mat": "ridge"},
    ]
    # ------------------------------------------------------------------ región óptica (sobre la piel; ligeramente elevada)
    eye_xy = tuple(SH([-10.6, 6.0, 0])[:2])
    ez = _surf_z(fore_c, fore_r, *eye_xy) + 0.15 * s * hs
    eyes = []
    for sg in (1, -1):
        c = np.array([eye_xy[0], eye_xy[1], sg * ez])
        cup = _ell(c, SR([1.7, 1.7, 0.5]), hrot, "retina_pigment")                       # copa óptica pigmentada
        lens = _ell(c + [0, 0.1 * s * hs, sg * 0.22 * s * hs], SR([0.62, 0.62, 0.38]), hrot, "lens")  # vesícula del cristalino
        fis = {"prim": "capsule", "a": (c + SR([0.2, -0.4, 0])).tolist(), "b": (c + SR([0.5, -1.9, 0])).tolist(), "r": 0.28 * s * hs}
        eyes.append({"op": "subtract", "k": 0.15 * s, "children": [{"op": "union", "children": [cup, lens]}, fis]})
    skin_mat = "embryo_skin"
    # el corazón es una superficie propia FUERA de `nest` (en `nest` los hijos internos sólo asignan material):
    # queda oculto bajo la pared corporal y se ve sólo a través de la ventana o en un corte
    node = {"op": "union", "children": [{"op": "nest", "children": [shape] + tissues, "mat": skin_mat}, heart] + eyes}
    # Fase A.4 · evaluación (opt-in): sólo la superficie externa, con un único material, para comparar con la
    # reconstrucción NIH 3D en condiciones equivalentes. body_volume sustituye la superficie por un volumen horneado
    # (malla externa alineada a este marco); NO añade órganos internos ni ojos (procedencia separada).
    if p.get("body_volume"):
        node = {"op": "nest", "children": [{"prim": "volume", "name": p["body_volume"]}], "mat": skin_mat}
    elif p.get("surface_only"):
        node = {"op": "nest", "children": [shape], "mat": skin_mat}
    if window:  # la pared de la prominencia es translúcida; el corazón queda dentro (no se expone)
        node = {"op": "union", "children": [node]}
    # ------------------------------------------------------------------ escala y anclas
    ext = [np.array(c) + np.array(d) * r for c, r in zip(pts, rad) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0))]
    for c, r in ((mes_c, mes_r), (hind_c, hind_r), (fore_c, fore_r), (tel_c, tel_r), (fn_c, fn_r), (liver_c, liver_r), (list(hcen), prom_r)):
        ext += [np.array(c) + np.array([dx * r[0], dy * r[1], 0]) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7))]
    ext = np.array(ext)[:, :2]
    gl_u = max(float(np.linalg.norm(a - b)) for a in ext for b in ext)
    mpu = float(p.get("greatest_length_mm", 10.0)) / gl_u
    th = -30.0; rc = _interp(list(zip(ths[::-1], rad[::-1])), th)
    def at(off, z=0.0): return _arc(th, R + rc * off) + np.array([0, 0, z * rc])
    A = {"head": np.array(mes_c) * 0.5 + np.array(fore_c) * 0.5, "mesencephalon": np.array(mes_c) + [0, 0, mes_r[2]],
         "forebrain": np.array(fore_c) + [0, 0, fore_r[2] * 0.8], "hindbrain": np.array(hind_c) + [0, 0, hind_r[2] * 0.8],
         "eye": np.array([eye_xy[0], eye_xy[1], ez]), "nasal_pit": np.array(nasal[0]),
         "maxillary": np.array(max_c) + [0, 0, max_r[2] * 0.9], "mandibular": np.array(man_c) + [0, 0, man_r[2] * 0.9],
         "hyoid_arch": np.array(hy_c) + [0, 0, hy_r[2] * 0.9], "auricular_hillocks": np.array([g1[0], g1[1] - 1.2 * s, g1[2] + 1.3 * s]),
         "cervical_sinus": np.array(SF([-2.0, 4.6, 3.8])),
         "heart": hcen + [0, 0, prom_r[2]], "heart_center": hcen, "liver": np.array(liver_c) + [0, 0, liver_r[2]],
         "hand_plate": hand, "foot_plate": foot, "umbilicus": um, "cord": um + S([-4.6, -4.8, 0.6]), "tail": np.array(pts[-1]),
         "dorsum": _arc(20, R + 6 * s), "center": np.array([*(ext.min(0) + ext.max(0)) / 2, 0.0]), "R": R,
         "face": np.array(fn_c) + [0, 0, 0.0],
         "gonadal_ridge": np.array(gr_l[2]), "gonadal_ridge_l": np.array(gr_l[2]), "gonadal_ridge_r": np.array(gr_r[2]),
         "dorsal_mesentery": np.array(me[3]), "hindgut": np.array(gu[-2]), "aorta": np.array(ao[3]),
         "aorta_path": [np.array(q) for q in ao], "neural_tube": np.array(nt[4]),
         "mm_per_unit": mpu, "greatest_length_units": gl_u, "cut_trunk": {"theta": th},
         "cut_center": at(0.0), "cut_neural_tube": at(0.56), "cut_notochord": at(0.3), "cut_aorta": at(0.12),
         "cut_gut": at(-0.42), "cut_mesentery": at(-0.16), "cut_gonadal_ridge": at(-0.1, 0.26),
         "cut_gonadal_ridge_r": at(-0.1, -0.26), "cut_mesonephros": at(0.06, 0.46), "cut_coelom": at(-0.36, 0.36),
         "cut_cardinal_vein": at(0.22, 0.36), "cut_dermomyotome": at(0.5, 0.44), "cut_sclerotome": at(0.3, 0.12),
         "cut_coelomic_epithelium": at(-0.36, 0.56)}
    A["outer_node"] = outer_analytic  # superficie externa analítica (para hornear volúmenes)
    return node, A
