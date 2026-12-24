"""Mundos de las pruebas piloto de originalidad (directiva V7, capítulo 01): un mecanismo propio por episodio.

  · «migracion_adhesion» (EP07): ciclo de locomoción de una CGP sobre fibrillas de matriz — protrusión anterior,
    formación de adhesiones (integrinas, color convencional), contracción del cuerpo, desprendimiento posterior con
    fibra de retracción. Vista lateral a ras de la matriz y vista desde debajo de las fibrillas.
  · «quimiotaxis_gradiente» (EP08): gradiente de CXCL12 (densidad creciente hacia el tejido fuente), receptores CXCR4
    repartidos por la membrana, ocupación asimétrica, polarización (protrusión hacia la fuente) y avance dirigido.
  · «teratoma_seccion» (EP13): CGP extraviadas en el mesénquima caudal que mueren por apoptosis salvo una (HIPÓTESIS
    de la célula germinal), crecimiento de una masa encapsulada y sección progresiva que descubre tejidos de varias
    capas germinales (quistes con epitelio, cartílago, tejido neural, vacuolas adiposas).

Unidades: µm (METERS_PER_UNIT = 1e-6). Todos los mecanismos son ilustrativos con tiempo acelerado (declarado).
"""
from __future__ import annotations

import math

import numpy as np

LEJOS = np.array([0.0, -5000.0, 0.0])


def _M(c):
    M = np.eye(4); M[:3, 3] = c
    return M


def _ocultar(R, slot):
    R.set_seg(slot, LEJOS, 0.01, LEJOS + [0.3, 0, 0], 0.01)


def _suave(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


# ════════════════════════════════════════════════════════════════════ EP07 · migración por adhesión
CLASS_MIGRACION = {
    "geometry": "ilustrativa: CGP ≈ 13 µm sobre fibrillas de matriz (fibronectina/colágeno) del mesénquima",
    "motion": "ciclo protrusión–adhesión–contracción–desprendimiento (modelo general de la migración celular; en CGP "
              "de ratón: protrusiones e integrina beta1 necesarias para salir del intestino, Anderson 1999). Dinámica humana "
              "no observada directamente",
    "exaggerated": ["fibrillas ≈ 3–5× más gruesas", "adhesiones ≈ 3× mayores", "tiempo acelerado ≈ 100×"],
    "conventions": ["CGP melocotón (convención BySP)", "adhesiones de integrina en turquesa (color convencional)"],
    "sources": ["Anderson R et al. 1999, Development 126:1655 (integrina beta1 en CGP de ratón)",
                "Ridley AJ et al. 2003, Science 302:1704 (ciclo de la migración celular)",
                "Molyneaux KA et al. 2001, Dev Biol 240:488"],
}
PASO, CICLO, NADH = 5.5, 4.0, 10
S_REAR, S_BODY, S_FRONT, S_LAM, S_FIL, S_RETR = 0, 1, 2, 3, 4, 5
S_ADH0 = 6


class MigracionAdhesion:
    FEATURE = 1.5
    METERS_PER_UNIT = 1e-6

    def __init__(self, **p):
        self.p = dict({"seed": 7, "t_max": 24.0, "x0": -12.0}, **p)
        rng = np.random.default_rng(int(self.p["seed"]))
        self.fibras = []
        for i in range(16):                                    # fibrillas casi paralelas, onduladas, de grosor variable
            z = -9.0 + i * 1.2 + rng.uniform(-0.35, 0.35); y = -0.55 - rng.uniform(0, 0.9)
            ang = rng.uniform(-0.12, 0.12) if i % 4 else rng.uniform(-0.6, 0.6); pts, rad = [], []
            for k in range(9):
                x = -45 + k * 13.0
                pts.append([x, y + 0.35 * math.sin(k * 1.3 + i), z + ang * x + 0.5 * math.sin(k * 0.9 + 2 * i)])
                rad.append(round(float(rng.uniform(0.08, 0.42)), 3))
            self.fibras.append((pts, rad))
        # adhesiones: se forman en el frente al final de cada protrusión y se liberan cuando las alcanza la cola
        self.adh = []
        for n in range(int(self.p["t_max"] / CICLO) + 2):
            t_on = n * CICLO + 1.3
            xf = self._x(t_on) + 9.5
            z = (-1.5 if n % 2 else 1.4) + 0.4 * math.sin(n)
            self.adh.append({"t_on": t_on, "p": np.array([xf, self._ytop(xf, z), z])})

    def _ytop(self, x, z):
        best = -0.6
        for pts, rad in self.fibras:
            zz = np.interp(x, [q[0] for q in pts], [q[2] for q in pts])
            if abs(zz - z) < 0.9:
                best = max(best, float(np.interp(x, [q[0] for q in pts], [q[1] for q in pts])) + 0.25)
        return best

    def _x(self, t):
        n, f = divmod(t, CICLO)                       # el cuerpo sólo avanza durante la contracción (1,6–3,2 s)
        return float(self.p["x0"]) + PASO * (n + _suave((f - 1.6) / 1.6))

    def scene(self):
        fib = {"op": "displace", "amp": 0.13, "freq": 1.3, "children": [{"op": "union", "children": [
            {"prim": "chain", "pts": pts, "radii": rad, "k": 0.0, "mat": "ecm"} for pts, rad in self.fibras]}]}
        fondo = {"op": "union", "children": [
            {"prim": "ellipsoid", "c": [x, -3.0 + 2 * math.sin(x), -26 + 3 * math.cos(x)], "r": [5.5, 3.5, 4.5], "mat": "mesen_cell"}
            for x in range(-40, 50, 11)]}
        cel = {"op": "displace", "amp": 0.14, "freq": 0.8, "speed": 0.15, "children": [{"op": "smooth", "k": 2.2, "children": [
            {"prim": "seg", "slot": s, "mat": "pgc_peach"} for s in (S_REAR, S_BODY, S_FRONT, S_LAM, S_FIL)]}]}
        adh = {"op": "union", "children": [{"prim": "seg", "slot": S_ADH0 + i, "mat": "mol_teal"} for i in range(NADH)]
               + [{"prim": "seg", "slot": S_RETR, "mat": "pgc_peach"}]}
        return {"op": "union", "children": [fib, fondo, cel, adh]}

    def state(self, t):
        t = t + float(self.p.get("t0", 0.0))
        n, f = divmod(t, CICLO)
        x = self._x(t)
        ext = _suave(f / 1.3) * (1 - _suave((f - 1.6) / 1.6))      # el frente se extiende y luego el cuerpo lo alcanza
        cola = -_suave((f - 3.0) / 0.8) * 0.0
        c = np.array([x, 4.6, 0.0])
        return {"t": t, "events": [], "c": c, "ext": ext, "f": f, "cola": cola}

    def apply(self, R, st):
        c, e, f, t = st["c"], st["ext"], st["f"], st["t"]
        rear_tir = _suave((f - 1.6) / 1.4) * (1 - _suave((f - 3.0) / 0.5))   # urópodo estirado mientras sigue anclado
        R.set_seg(S_REAR, c + [-5.2 - 2.2 * rear_tir, -2.6, 0.2], 1.9 - 0.5 * rear_tir, c + [-1.0, -0.4, 0.0], 4.2)
        R.set_seg(S_BODY, c + [-0.5, 0.0, 0.0], 5.0, c + [2.0, -0.6, 0.0], 4.6)
        R.set_seg(S_FRONT, c + [2.5, -1.6, 0.0], 3.2, c + [6.0 + 3.5 * e, -3.4, 0.3], 1.4 + 0.3 * e)
        R.set_seg(S_LAM, c + [5.0, -3.6, -1.8], 0.9, c + [8.0 + 3.8 * e, -4.0, -2.6 + 0.8 * math.sin(t)], 0.55)
        R.set_seg(S_FIL, c + [6.0, -3.2, 1.6], 0.5, c + [9.5 + 4.5 * e, -3.9, 2.8], 0.18)
        rear_x = c[0] - 6.5 - 2.2 * rear_tir
        retr = None
        for i in range(NADH):
            slot = S_ADH0 + i
            act = [a for a in self.adh if a["t_on"] <= t and a["p"][0] > rear_x - 1.0]
            if i < len(act):
                a = act[i]; k = _suave((t - a["t_on"]) / 0.5)
                R.set_seg(slot, a["p"] - [0.4, 0, 0], 0.35 + 0.55 * k, a["p"] + [0.6, 0, 0], 0.3 + 0.45 * k)
            else:
                _ocultar(R, slot)
        # fibra de retracción: la cola se separa de la adhesión más posterior recién liberada
        sueltas = [a for a in self.adh if a["t_on"] <= t and a["p"][0] <= rear_x - 1.0]
        if sueltas and 3.0 <= f <= 3.9:
            a = sueltas[-1]; k = (f - 3.0) / 0.9
            R.set_seg(S_RETR, a["p"] + [0, 0.2, 0], 0.22 * (1 - k), c + [-5.0, -2.4, 0.2], 0.6 * (1 - k) + 0.02)
        else:
            _ocultar(R, S_RETR)

    def anchors(self, st):
        c = st["c"]
        act = [a["p"] for a in self.adh if a["t_on"] <= st["t"]]
        return {k: np.asarray(v, float) for k, v in {
            "cgp": c, "centro": c, "frente": c + [9.0 + 3 * st["ext"], -3.6, 0.0], "cola": c + [-6.0, -2.5, 0],
            "adhesion": act[-1] if act else c + [8, -4, 0], "matriz_extracelular": c + [4.0, -4.8, 6.0]}.items()}


# ════════════════════════════════════════════════════════════════════ EP08 · quimiotaxis
CLASS_QUIMIO = {
    "geometry": "ilustrativa: CGP ≈ 13 µm; quimiocina y receptores representados como partículas muy aumentadas",
    "motion": "polarización y avance hacia la fuente de CXCL12 (ratón: Molyneaux 2003; CGP humanas in vitro expresan "
              "CXCR4 y responden a CXCL12). La geometría del gradiente in vivo no está medida: ilustrativa",
    "exaggerated": ["CXCL12 (≈ 8 kDa, ≈ 3 nm) ≈ 100× mayor", "receptores ≈ 100× mayores y muy escasos",
                    "gradiente en escalones de densidad", "tiempo acelerado"],
    "conventions": ["CXCL12 en dorado y CXCR4 en azul (colores convencionales)", "CGP melocotón (convención BySP)"],
    "sources": ["Molyneaux KA et al. 2003, Development 130:4279", "Doitsidou M et al. 2002, Cell 111:647",
                "Kanamori M et al. 2019 / Mamsen LS et al. 2012 (CGP humanas y CXCR4)"],
}
NREC = 14
Q_BODY, Q_FRONT, Q_REAR = 0, 1, 2


class QuimiotaxisGradiente:
    FEATURE = 2.0
    METERS_PER_UNIT = 1e-6

    def __init__(self, **p):
        self.p = dict({"seed": 11, "t_max": 22.0}, **p)
        rng = np.random.default_rng(int(self.p["seed"]))
        g = rng.normal(size=(NREC, 3)); self.dirs = g / np.linalg.norm(g, axis=1, keepdims=True)
        self.dirs[:, 1] = np.abs(self.dirs[:, 1]) * 0.6 + 0.1; self.dirs /= np.linalg.norm(self.dirs, axis=1, keepdims=True)
        self.dock = np.argsort(-self.dirs[:, 0])            # los receptores que miran a la fuente se ocupan primero

    def _c(self, t):
        return np.array([-6.0 + 9.0 * _suave((t - 11.0) / 11.0), 5.5, 0.0])

    def scene(self):
        campos = []
        for i in range(6):                                 # escalones de densidad creciente hacia +x (fuente)
            x0 = -40 + i * 12
            for j, cel in enumerate((1.7, 2.3)):           # dos rejillas de paso distinto: sin patrón regular visible
                campos.append({"prim": "molfield", "cell": cel, "rmin": 0.2, "rmax": round(0.22 * cel, 2),
                               "density": round(0.04 + 0.1 * i, 2), "seed": 3 + i + 17 * j, "jitter": 1.0,
                               "kinds": {"globular": 1.0, "complex": 0.0, "ribosome": 0.0}, "palette": ["mol_gold"],
                               "masks": [{"shape": "box", "c": [x0 + 6 + 0.37 * j, 6.0 + 0.53 * j, 0.71 * j], "b": [6.0, 7.0, 24.0], "keep": "inside"}]})
        suelo = {"op": "displace", "amp": 0.6, "freq": 0.12, "children": [
            {"prim": "box", "c": [0, -1.5, 0], "b": [70, 1.5, 60], "mat": "ecm_hidratada"}]}
        fuente = {"op": "smooth", "k": 2.5, "children": [
            {"prim": "ellipsoid", "c": [34 + 3 * (j % 2), 5.0, -20 + j * 6.5], "r": [6.0, 6.0, 3.6], "mat": "mesonephros"}
            for j in range(7)]}
        cel = {"op": "displace", "amp": 0.12, "freq": 0.9, "speed": 0.1, "children": [{"op": "smooth", "k": 2.0, "children": [
            {"prim": "seg", "slot": s, "mat": "pgc_peach"} for s in (Q_BODY, Q_FRONT, Q_REAR)]}]}
        rec = [{"op": "rigid", "slot": i, "bound": 0.9, "children": [{"prim": "capsule", "a": [0, 0, 0], "b": [0, 0.7, 0], "r": 0.42,
                                                                       "mat": "mol_blue"}]} for i in range(NREC)]
        lig = [{"op": "rigid", "slot": NREC + i, "bound": 0.6, "children": [{"prim": "sphere", "c": [0, 0, 0], "r": 0.5,
                                                                              "mat": "mol_gold"}]} for i in range(8)]
        return {"op": "union", "children": [suelo, fuente, cel, *campos, *rec, *lig]}

    def state(self, t):
        t = t + float(self.p.get("t0", 0.0))
        pol = _suave((t - 7.0) / 4.0)                     # polarización tras la ocupación asimétrica
        return {"t": t, "events": [], "c": self._c(t), "pol": pol, "ocup": _suave((t - 3.0) / 5.0)}

    def _rec_pos(self, st, i):
        c, pol = st["c"], st["pol"]
        d = self.dirs[i]; r = 6.0 + 2.0 * pol * max(d[0], 0)       # el frente se adelanta: los receptores le siguen
        return c + d * r, d

    def apply(self, R, st):
        c, pol, t = st["c"], st["pol"], st["t"]
        R.set_seg(Q_BODY, c + [-1.0 - 1.5 * pol, 0, 0], 5.6 - 0.6 * pol, c + [1.0, 0, 0], 5.6 - 0.4 * pol)
        R.set_seg(Q_FRONT, c + [2.5, -1.0, 0], 2.5, c + [3.0 + 7.0 * pol, -2.6, 0.8 * math.sin(t * 0.8)], 1.0 + 1.6 * pol)
        R.set_seg(Q_REAR, c + [-3.0, -1.0, 0], 2.6, c + [-3.5 - 4.0 * pol, -3.2, 0], 1.0 + 0.6 * pol)
        for i in range(NREC):
            q, d = self._rec_pos(st, i)
            y = np.array([0, 1.0, 0]); z = np.cross(d, y); z = z / (np.linalg.norm(z) + 1e-9); x = np.cross(d, z)
            M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, d, z, q
            R.set_rigid(i, M)
        nocc = int(round(8 * st["ocup"]))
        for k in range(8):
            if k < nocc:
                q, d = self._rec_pos(st, int(self.dock[k]))
                R.set_rigid(NREC + k, _M(q + d * 1.35))
            else:
                R.set_rigid(NREC + k, _M(LEJOS), visible=False)

    def anchors(self, st):
        c = st["c"]
        q, _ = self._rec_pos(st, int(self.dock[0]))
        return {k: np.asarray(v, float) for k, v in {
            "cgp": c, "centro": c, "receptor": q, "fuente": [33.0, 6.0, 0.0], "gradiente": [-10.0, 9.0, -8.0],
            "frente": c + [8.0 + 6 * st["pol"], -2.0, 0]}.items()}


# ════════════════════════════════════════════════════════════════════ EP13 · tumor germinal (hipótesis)
CLASS_TERATOMA = {
    "geometry": "ilustrativa y esquemática: mesénquima caudal; masa encapsulada con tejidos de varias capas germinales "
                "(quistes revestidos de epitelio, cartílago, tejido neural, vacuolas adiposas) como en el teratoma maduro",
    "motion": "apoptosis de CGP extraviadas (ratón: Runyan 2006, Stallock 2003); supervivencia y transformación de una CGP "
              "= HIPÓTESIS de la célula germinal, no demostrada en humanos; crecimiento acelerado (meses → segundos)",
    "exaggerated": ["escala de la masa comprimida respecto de las células", "tiempo acelerado ≈ 10^6×"],
    "conventions": ["CGP melocotón (convención BySP)", "colores de los tejidos convencionales, no tinción real"],
    "sources": ["Oosterhuis JW, Looijenga LHJ 2019, Nat Rev Cancer 19:522 (tipos I–V)",
                "Runyan C et al. 2006, Development 133:4861", "Stallock J et al. 2003, Development 130:6589"],
}
T_DIE = [(np.array([-9.0, 2.0, 4.0]), 1.0), (np.array([8.0, 3.0, -5.0]), 2.2), (np.array([-4.0, 4.0, -9.0]), 3.4)]
SURV = np.array([1.0, 3.0, 2.0])
G_CAP, G_SURV, G_CUT = 0, 1, 0          # seg 0 = esfera de crecimiento; seg 1 = superviviente; rígido 0 = plano de corte
G_FRAG = 2


class TeratomaSeccion:
    FEATURE = 2.0
    METERS_PER_UNIT = 1e-6

    def __init__(self, **p):
        self.p = dict({"seed": 5, "t_max": 24.0, "R": 13.0}, **p)

    def _radio(self, t):
        return 0.5 + (float(self.p["R"]) - 0.5) * _suave((t - 7.0) / 7.0)

    def scene(self):
        rng = np.random.default_rng(int(self.p["seed"])); C = SURV
        paredes, luces, cart, neural, grasa = [], [], [], [], []
        for k in range(12):                            # quistes: pared epitelial + luz con líquido
            q = (C + rng.uniform(-9, 9, 3)).round(2).tolist(); r = float(rng.uniform(1.8, 3.6))
            paredes.append({"prim": "sphere", "c": q, "r": r, "mat": "epithelium"})
            luces.append({"prim": "sphere", "c": q, "r": r - 0.8, "mat": "amnion"})
        for k in range(8):
            cart.append({"prim": "ellipsoid", "c": (C + rng.uniform(-9, 9, 3)).round(2).tolist(),
                         "r": rng.uniform(2.0, 3.6, 3).round(2).tolist(), "mat": "notochord"})
        for k in range(10):
            neural.append({"prim": "ellipsoid", "c": (C + rng.uniform(-9, 9, 3)).round(2).tolist(),
                           "r": rng.uniform(1.6, 3.0, 3).round(2).tolist(), "mat": "neural"})
        for k in range(30):
            grasa.append({"prim": "sphere", "c": (C + rng.uniform(-11, 11, 3)).round(2).tolist(), "r": float(rng.uniform(0.6, 1.3)),
                          "mat": "ecm_hidratada"})
        pigmento = [{"prim": "ellipsoid", "c": (C + rng.uniform(-8, 8, 3)).round(2).tolist(), "r": [2.6, 0.6, 2.0],
                     "rot": rng.uniform(0, 3.1, 3).round(2).tolist(), "mat": "retina_pigment"} for _ in range(5)]
        # «nest»: la forma es la del estroma; el material es el del tejido más interno que contiene el punto (visible en el corte)
        tejido = {"op": "nest", "children": [{"prim": "sphere", "c": C.tolist(), "r": 40.0, "mat": "mesenchyme"},
                                             *grasa, *cart, *neural, *paredes, *luces, *pigmento]}
        masa = {"op": "intersect", "children": [tejido, {"prim": "seg", "slot": G_CAP, "mat": "mesenchyme"}]}
        capsula = {"op": "shell", "t": 0.6, "children": [{"prim": "seg", "slot": G_CAP, "mat": "body_wall"}]}
        corte = {"op": "rigid", "slot": G_CUT, "bound": 80.0, "children": [{"prim": "box", "c": [0, 0, 40], "b": [60, 60, 40], "mat": "mesenchyme"}]}
        tumor = {"op": "displace", "amp": 0.18, "freq": 0.7, "children": [
            {"op": "subtract", "children": [{"op": "union", "children": [masa, capsula]}, corte]}]}
        rng2 = np.random.default_rng(int(self.p["seed"]) + 1); vec = []
        for k in range(34):                            # mesénquima caudal: células estrelladas alrededor (no delante de la cámara)
            while True:
                q = SURV + rng2.uniform([-70, -40, -70], [70, 40, 12])
                if np.linalg.norm(q - SURV) > 28:
                    break
            vec.append({"prim": "ellipsoid", "c": q.round(2).tolist(), "r": rng2.uniform(3.5, 6.0, 3).round(2).tolist(), "mat": "mesen_cell"})
        entorno = {"op": "displace", "amp": 0.6, "freq": 0.15, "children": [{"op": "smooth", "k": 2.0, "children": vec}]}
        cels = [{"prim": "seg", "slot": G_SURV, "mat": "pgc_peach"}] + [
            {"prim": "seg", "slot": G_FRAG + i, "mat": "pgc_peach"} for i in range(12)]
        return {"op": "union", "children": [entorno, tumor, {"op": "displace", "amp": 0.1, "freq": 1.0, "children": [
            {"op": "union", "children": cels}]}]}

    def state(self, t):
        t = t + float(self.p.get("t0", 0.0))
        return {"t": t, "events": [], "R": self._radio(t), "corte": _suave((t - 15.0) / 6.0)}

    def apply(self, R, st):
        t, rad = st["t"], st["R"]
        R.set_seg(G_CAP, SURV - [0.15, 0, 0], rad, SURV + [0.15, 0, 0], rad)
        # superviviente visible hasta que la masa la engloba
        if rad < 4.0:
            R.set_seg(G_SURV, SURV, 3.0 + 0.2 * math.sin(t * 3), SURV + [0.6, 0, 0], 2.8)
        else:
            _ocultar(R, G_SURV)
        for j, (c0, t0) in enumerate(T_DIE):            # apoptosis: retracción y fragmentación en cuerpos apoptóticos
            k = _suave((t - t0) / 2.0); gone = _suave((t - t0 - 2.5) / 1.5)
            for i in range(4):
                s = G_FRAG + 4 * j + i
                if gone >= 1.0:
                    _ocultar(R, s); continue
                ang = i * math.pi / 2 + j
                off = np.array([math.cos(ang), 0.6 * math.sin(2 * ang), math.sin(ang)]) * (2.6 * k)
                r = (3.0 * (1 - k) + 1.1 * k) * (1 - gone) + 0.001
                R.set_seg(s, c0 + off - [0.1, 0, 0], r, c0 + off + [0.1, 0, 0], r)
        # plano de corte: avanza desde delante (z+) hacia el centro de la masa
        R.set_rigid(G_CUT, _M(SURV + [0, 0, 16.0 - 16.0 * st["corte"]]))

    def anchors(self, st):
        return {k: np.asarray(v, float) for k, v in {
            "centro": SURV, "cgp": SURV, "masa": SURV, "apoptosis": T_DIE[0][0], "corte": SURV + [0, 0, 2.0]}.items()}


def registrar(register):
    register("migracion_adhesion", lambda **p: MigracionAdhesion(**p), "celular (migración)",
             "Ciclo protrusión–adhesión–contracción–desprendimiento de una CGP sobre fibrillas de matriz (piloto EP07).",
             CLASS_MIGRACION, MigracionAdhesion.FEATURE, 1e-6)
    register("quimiotaxis_gradiente", lambda **p: QuimiotaxisGradiente(**p), "celular-molecular (señalización)",
             "Gradiente de CXCL12, ocupación de CXCR4 y polarización de una CGP (piloto EP08).",
             CLASS_QUIMIO, QuimiotaxisGradiente.FEATURE, 1e-6)
    register("teratoma_seccion", lambda **p: TeratomaSeccion(**p), "tisular (histopatología)",
             "Apoptosis de CGP extraviadas, masa encapsulada y sección de un teratoma (piloto EP13; hipótesis germinal).",
             CLASS_TERATOMA, TeratomaSeccion.FEATURE, 1e-6)
