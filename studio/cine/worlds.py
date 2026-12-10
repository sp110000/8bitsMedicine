"""Mundos anatómicos procedurales reutilizables (biblioteca inicial de Embriología).

Cada mundo declara: entidades (con id persistente), anclas con nombre, mecanismos soportados, y cómo se dibuja
en función del tiempo y de su estado (p. ej., `fold` 0→1 del plegamiento). Un proyecto que pida un mecanismo o
una entidad que el mundo no tiene recibe un error de «capacidad faltante»; nunca se sustituye en silencio.
Geometría esquemática (no a escala real); la morfología sigue los esquemas clásicos de Langman/Moore.
"""
from __future__ import annotations
import json
import math
import numpy as np
from . import geom as G
from . import entities as E
from . import sim as S
from .camera import smooth_track


def lerp_pts(a, b, u):
    return (1 - u) * np.asarray(a, float) + u * np.asarray(b, float)


def _sstep(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


class World:
    id = "base"
    entities: dict = {}
    mechanisms: dict = {}

    def __init__(self, mech=None, fps=30, state=None):
        self.mech = mech or []; self.fps = fps; self.init_state = state or {}

    def m(self, typ):
        return [x for x in self.mech if x["type"] == typ]

    @classmethod
    def describe(cls):
        return {"id": cls.id, "title": cls.title, "entities": cls.entities, "mechanisms": cls.mechanisms,
                "routes": getattr(cls, "routes", []),
                "anchors": sorted(cls.entities)}


# ============================================================================ sagital
class SagittalEmbryo(World):
    """Embrión en corte sagital medio, semanas 3–5: disco trilaminar plano → embrión plegado.
    Craneal a la izquierda, caudal a la derecha, dorsal arriba."""
    id = "embrion_sagital"
    title = "Embrión, corte sagital (semanas 3–5) con plegamiento continuo"
    entities = {
        "epiblast": "epiblasto (ectodermo en el plegado)", "endoderm": "endodermo / intestino primitivo",
        "amnion": "amnios", "yolk_sac": "saco vitelino", "blood_islands": "islotes sanguíneos (pared del saco)",
        "allantois": "alantoides", "connecting_stalk": "pedículo de fijación / cordón",
        "hindgut": "intestino posterior", "dorsal_mesentery": "mesenterio dorsal (raíz)",
        "pgc": "células germinales primordiales", "pgc_origin": "zona de origen discutida (amnios/epiblasto posterior)",
        "caudal_midline": "región sacrococcígea (línea media caudal)", "embryo": "cuerpo embrionario",
        "neural_tube": "tubo neural (dorsal, tras el plegamiento)", "notochord": "notocorda", "somites": "somitas",
        "heart": "prominencia cardíaca", "chorion": "corion con vellosidades (cavidad coriónica)",
    }
    mechanisms = {
        "specification": "células del epiblasto posterior adquieren identidad germinal (cambio de estado, esquemático)",
        "migration": "CGP: epiblasto/amnios → pared del saco vitelino junto a la alantoides; y por la pared del intestino posterior (aproximada)",
        "folding": "plegamiento cefalocaudal y lateral: el disco se curva, se forma el intestino posterior (morfología interpolada, esquemática)",
        "blood_flow": "eritrocitos en los islotes sanguíneos del saco vitelino (esquemático)",
        "ectopic": "CGP extraviadas en la línea media caudal (esquemático, origen en estudio)",
    }

    routes = ["epiblast_to_yolk_sac", "hindgut_wall"]

    # puntos de control: estado plano (fold=0) y plegado (fold=1), mismos tamaños
    BODY0 = [(-160, -14), (-80, -20), (0, -20), (80, -20), (160, -14), (168, 8), (160, 26), (80, 30), (0, 30), (-80, 30), (-160, 26), (-168, 8)]
    BODY1 = [(-128, 0), (-96, -104), (10, -134), (112, -84), (130, 0), (116, 50), (90, 30), (60, -8), (10, 10), (-50, 8), (-96, 34), (-122, 38)]
    ECTO0 = [(-160, -14), (-80, -20), (0, -20), (80, -20), (160, -14)]
    ECTO1 = [(-128, 10), (-100, -100), (10, -130), (110, -80), (122, 20)]
    GUT0 = [(-150, 22), (-75, 24), (0, 24), (75, 24), (150, 22)]
    GUT1 = [(-90, -14), (-40, -28), (0, -26), (50, -32), (96, -20)]
    AMN0 = [(-160, -14), (-120, -80), (0, -110), (120, -80), (160, -14)]
    AMN1 = [(-128, 10), (-160, -150), (20, -196), (176, -120), (122, 20)]
    SAC0 = (0, 135, 118)    # cx, cy, r
    SAC1 = (-10, 172, 62)
    ALL0 = [(120, 40), (160, 30), (200, 6), (232, -30)]
    ALL1 = [(94, -18), (112, 10), (126, 50), (134, 96)]
    STALK0 = [(150, 0), (210, -20), (262, -70)]
    STALK1 = [(108, 30), (126, 90), (140, 160)]

    def state(self, t):
        f = 0.0
        for m in self.m("folding"):
            f = _sstep((t - m["_t0"]) / max(0.1, m["_t1"] - m["_t0"])) * (m.get("to", 1) - m.get("from", 0)) + m.get("from", 0) \
                if t >= m["_t0"] else max(f, m.get("from", 0))
        if any(m.get("from", 0) >= 1 for m in self.m("folding")) or self.init_state.get("fold") == 1:
            f = 1.0
        return {"fold": f}

    def geom(self, t):
        f = self.state(t)["fold"]
        sc = lerp_pts(self.SAC0, self.SAC1, f)
        return {"f": f, "body": lerp_pts(self.BODY0, self.BODY1, f), "ecto": lerp_pts(self.ECTO0, self.ECTO1, f),
                "gut": lerp_pts(self.GUT0, self.GUT1, f), "amn": lerp_pts(self.AMN0, self.AMN1, f), "sac": sc,
                "all": lerp_pts(self.ALL0, self.ALL1, f), "stalk": lerp_pts(self.STALK0, self.STALK1, f)}

    def anchors(self, t):
        g = self.geom(t); cx, cy, r = g["sac"]
        A = {"embryo": g["body"].mean(0), "epiblast": g["ecto"][2], "endoderm": g["gut"][2], "amnion": g["amn"][2],
             "yolk_sac": np.array([cx, cy]), "blood_islands": np.array([cx + r * 0.7, cy + r * 0.72]),
             "allantois": g["all"][2], "connecting_stalk": g["stalk"][1],
             "hindgut": G.point_at(G.catmull(g["gut"], 16), 0.86)[0],
             "dorsal_mesentery": G.point_at(G.catmull(g["gut"], 16), 0.8)[0] + [0, -26 * g["f"]],
             "pgc_origin": np.array(g["ecto"][4]) + [-14, -4], "caudal_midline": np.array(g["body"][5]) + [0, -6],
             "neural_tube": G.point_at(self._offset(g["ecto"], 14), 0.5)[0],
             "notochord": G.point_at(self._offset(g["ecto"], 26), 0.5)[0],
             "somites": G.point_at(self._offset(g["ecto"], 38), 0.45)[0],
             "heart": lerp_pts((-60, 60), (-80, 20), g["f"]), "chorion": np.array([10.0, -310.0])}
        p = self.pgc_positions(t)
        if len(p):
            A["pgc"] = p.mean(0)
            for i, q in enumerate(p):
                A[f"pgc:{i}"] = q
        return A

    # --- CGP: trayectorias ligadas a la geometría que se deforma (continuidad durante el plegamiento)
    def pgc_positions(self, t, with_state=False):
        g = self.geom(t); n = 7
        out, st = [], []
        spec = self.m("specification"); mig = self.m("migration"); ect = self.m("ectopic")
        sac_x, sac_y, sac_r = g["sac"]
        wall = np.array([sac_x + sac_r * math.cos(-0.55), sac_y + sac_r * math.sin(-0.55)])  # pared caudal, junto a la alantoides
        for i in range(n):
            rnd = G.hash1(i, 11)
            src = np.array(g["ecto"][4]) + [-10 - 12 * (i % 3), 6 + 4 * (i // 3)]
            u = 0.0
            for m in mig:
                if m.get("route") == "epiblast_to_yolk_sac":
                    u = _sstep((t - m["_t0"] - rnd * 0.8) / max(0.5, m["_t1"] - m["_t0"]))
            if self.init_state.get("pgc_at") == "yolk_sac_wall":
                u = 1.0
            if any(m.get("route") == "epiblast_to_yolk_sac" for m in mig) or g["f"] > 0 or u >= 1:
                tgt = wall + [math.cos(i * 1.7) * 10, math.sin(i * 2.3) * 10]
                # en el plegado: la pared del saco junto a la alantoides queda incorporada al intestino posterior
                if g["f"] > 0:
                    gut = G.catmull(g["gut"], 16)
                    base_frac = 0.80 + 0.025 * i
                    hg = self._hindgut_route(t, i, gut)
                    tgt = (1 - g["f"]) * tgt + g["f"] * hg
                p = (1 - u) * src + u * tgt if g["f"] == 0 else tgt
            else:
                p = src
            mot = 0.7 if (0 < u < 1) or self._moving_in_gut(t) else 0.15
            out.append(p); st.append({"mot": mot, "head": math.atan2(*(np.array([1, 0]))[::-1]) + i, "spec": self._spec(t, i)})
        P = np.array(out)
        return (P, st) if with_state else P

    def _moving_in_gut(self, t):
        return any(m.get("route") == "hindgut_wall" and m["_t0"] <= t <= m["_t1"] for m in self.m("migration"))

    def _hindgut_route(self, t, i, gut):
        frac = 0.93 - 0.02 * i
        for m in self.m("migration"):
            if m.get("route") == "hindgut_wall":
                u = _sstep((t - m["_t0"] - 0.3 * (i % 3)) / max(0.5, m["_t1"] - m["_t0"]))
                frac = frac - 0.16 * u
        p, tg = G.point_at(gut, frac)
        nrm = np.array([tg[1], -tg[0]])  # lado dorsal de la pared
        wig = math.sin(t * 2.0 + i * 1.3) * 2.0
        return p + nrm * (6 + wig)

    def _spec(self, t, i):
        for m in self.m("specification"):
            return _sstep((t - m["_t0"] - 0.25 * i) / 1.2)
        return 1.0

    def _offset(self, curve, d, n=16):
        """Curva paralela hacia el interior del cuerpo (normal izquierda de la tangente)."""
        C = G.catmull(curve, n)
        tg = np.gradient(C, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
        return C + np.stack([-tg[:, 1], tg[:, 0]], 1) * d

    def _chorion(self, cv, view, t):
        """Corion: anillo de mesodermo extraembrionario con vellosidades ramificadas (entorno lejano, parallax)."""
        R, c = 330.0, np.array([10.0, 20.0])
        ring = [c + R * np.array([math.cos(a), math.sin(a)]) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
        E.epithelium(cv, view, ring, 14, "mesenchyme", z=-5, cell_w=10, seed=41, closed=True, eid="chorion")
        for k in range(26):
            a = k * 2 * math.pi / 26 + G.hash1(k, 3) * 0.12
            base = c + (R + 6) * np.array([math.cos(a), math.sin(a)])
            L = 34 + 22 * G.hash1(k, 5); u = np.array([math.cos(a), math.sin(a)]); v = np.array([-u[1], u[0]])
            sway = math.sin(t * 0.6 + k) * 3
            E.tube(cv, view, [base, base + u * L * 0.5 + v * sway, base + u * L + v * (sway * 2 + 6 * (G.hash1(k, 7) - .5))],
                   0.1, 5, "mesenchyme", "mesenchyme", z=-5.1, seed=50 + k, cell_w=8)

    def draw(self, cv, view, t):
        g = self.geom(t); f = g["f"]
        E.background(cv, view, t, seed=4)
        if view.z < 1.6:
            self._chorion(cv, view, t)
        cx, cy, r = g["sac"]
        # pedículo / cordón (mesénquima) y alantoides dentro
        E.tube(cv, view, g["stalk"], 0.1, 22 - 4 * f, "mesenchyme", "mesenchyme", z=0.5, seed=2, cell_w=9, eid="connecting_stalk")
        # amnios (cavidad amniótica + epitelio)
        amn = np.vstack([g["amn"], g["ecto"][::-1]])
        E.tissue(cv, view, amn, "amniotic", z=0.2, seed=7, cells=False, bevel=2, shadow=0, wob=None, level=0.45)
        E.epithelium(cv, view, g["amn"], 5, "amnion", z=0.9, cell_w=9, seed=3, eid="amnion")
        # saco vitelino: mesodermo extraembrionario + endodermo + islotes sanguíneos
        ring = [(cx + (r + 6) * math.cos(a), cy + (r + 6) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]
        E.tissue(cv, view, ring, "mesenchyme", z=0.8, seed=5, cell_size=12, eid="yolk_sac")
        inner = [(cx + (r - 6) * math.cos(a), cy + (r - 6) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]
        E.tissue(cv, view, inner, "vitelline", z=0.85, seed=6, cells=True, cell_size=9, texture=0.35, bevel=8,
                 wob=(2, 30), level=0.62)
        circ = [(cx + (r - 3) * math.cos(a), cy + (r - 3) * math.sin(a)) for a in np.linspace(-2.6, 2.6 + 0.0, 20)]
        E.epithelium(cv, view, circ, 7, "endoderm", z=1.0, cell_w=7, seed=8, apical=-1)
        for k in range(6):  # islotes sanguíneos en la pared ventral/caudal
            a = 0.6 + k * 0.32; ix, iy = cx + (r + 5) * math.cos(a), cy + (r + 5) * math.sin(a)
            for j in range(5):
                E.rbc(cv, view, ix + math.cos(j * 2.1 + t) * 3.5, iy + math.sin(j * 1.7 + t) * 3.5, 2.2, angle=j + t * 0.6, z=1.1)
        # conducto vitelino (plegado)
        if f > 0.05:
            gut = G.catmull(g["gut"], 16); mid = G.point_at(gut, 0.5)[0]
            E.tube(cv, view, [mid, (mid + [cx, cy - r]) / 2, (cx, cy - r + 4)], 4 * f, 6, "endoderm", "vitelline", z=1.05, seed=9)
        # cuerpo embrionario (mesodermo) + ectodermo + intestino
        E.tissue(cv, view, g["body"], "mesenchyme", z=1.2, seed=12, cell_size=11, eid="embryo")
        E.epithelium(cv, view, g["ecto"], 12 - 4 * f, "epiblast", z=1.4, cell_w=6.5, seed=13, eid="epiblast",
                     cells_highlight=None)
        E.tube(cv, view, g["gut"], 5.5 * f, 6 + 2 * f, "endoderm", "coelom", z=1.35, seed=14, cell_w=6.5, eid="hindgut")
        # estructuras axiales que aparecen con el plegamiento (esquemáticas, semanas 4–5)
        if f > 0.3:
            k = _sstep((f - 0.3) / 0.6)
            E.tube(cv, view, self._offset(g["ecto"], 13 + 2 * k)[2:-2:6], 2.5 * k, 3 + 2 * k, "neural", "neural", z=1.45,
                   seed=17, cell_w=6, eid="neural_tube")
            E.tube(cv, view, self._offset(g["ecto"], 25 + 3 * k)[6:-6:6], 0.1, 2.2 * k + 0.5, "notochord", "notochord",
                   z=1.44, seed=18, cell_w=5, eid="notochord")
            arc = self._offset(g["ecto"], 36 + 3 * k)
            for j in range(13):
                p, tg = G.point_at(arc, 0.14 + j * 0.055)
                a = math.atan2(tg[1], tg[0]); rr = 5.5 * k
                blob = [p + rr * np.array([math.cos(q) * 1.0 * math.cos(a) - math.sin(q) * 0.75 * math.sin(a),
                                           math.cos(q) * 1.0 * math.sin(a) + math.sin(q) * 0.75 * math.cos(a)])
                        for q in np.linspace(0, 2 * math.pi, 8, endpoint=False)]
                E.tissue(cv, view, blob, "mesen_cell", z=1.43, seed=60 + j, cells=False, bevel=3, shadow=1, wob=None,
                         eid=f"somite:{j}")
            hc = lerp_pts((-60, 60), (-80, 20), f); hr = 20 * k
            heart = [hc + hr * np.array([math.cos(q) * 1.1, math.sin(q) * 0.9]) for q in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
            E.tissue(cv, view, heart, "vessel_wall", z=1.25, seed=19, cell_size=7, bevel=6, eid="heart")
            E.tube(cv, view, [hc + [-hr * .5, -hr * .2], hc + [0, hr * .3], hc + [hr * .5, -hr * .1]], 3 * k, 2, "vessel_wall",
                   "blood", z=1.26, seed=20, blood=4, t=t, flow=8)
        # alantoides (divertículo endodérmico hacia el pedículo)
        E.tube(cv, view, g["all"], 2.5, 4, "endoderm", "coelom", z=1.3, seed=15, cell_w=6, eid="allantois")
        # raíz del mesenterio dorsal (plegado)
        if f > 0.5:
            gut = G.catmull(g["gut"], 16); p, tg = G.point_at(gut, 0.8); nrm = np.array([tg[1], -tg[0]])
            E.tube(cv, view, [p + nrm * 8, p + nrm * 20, p + nrm * 34], 0.1, 5, "mesen_cell", "mesen_cell", z=1.32, seed=16,
                   eid="dorsal_mesentery")
        # CGP
        P, st = self.pgc_positions(t, with_state=True)
        ect = self.m("ectopic")
        for i, (p, s_) in enumerate(zip(P, st)):
            sh = E.CellShape(5.2, "pgc" if s_["spec"] > 0.5 else "epiblast", "pgc_nucleus" if s_["spec"] > 0.5 else "nucleus", 0.52, seed=i + 1)
            heading = (math.atan2(*(np.array([0.3, -1.0]))) if g["f"] > 0 else -0.9) + math.sin(t + i) * 0.3
            sh.draw(cv, view, p[0], p[1], t, z=2.0 + i * 0.001, heading=heading, motility=s_["mot"], phase=i * 1.7,
                    eid=f"pgc:{i}", glow=0.3 if s_["spec"] > 0.5 else 0.0)
        for m in ect:  # CGP ectópicas en la línea media caudal (esquemático)
            a = _sstep((t - m["_t0"]) / 1.5)
            if a > 0:
                c = np.array(g["body"][5]) + [-8, -10]
                for j in range(3):
                    E.CellShape(4.6, "alert", "pgc_nucleus", 0.5, seed=30 + j).draw(
                        cv, view, c[0] + j * 7 - 7, c[1] + (j % 2) * 6, t, z=2.2, motility=0.2, glow=0.8 * a, eid=f"ectopic:{j}")


# ============================================================================ transversal
class TransverseSection(World):
    """Corte transversal del embrión (semanas 5–6) a la altura de las crestas gonadales. Dorsal arriba."""
    id = "corte_transversal"
    title = "Corte transversal, semanas 5–6 (nivel gonadal)"
    entities = {"neural_tube": "tubo neural", "notochord": "notocorda", "dorsal_aorta": "aorta dorsal",
                "mesonephros_l": "mesonefros izquierdo", "mesonephros_r": "mesonefros derecho",
                "gonadal_ridge_l": "cresta gonadal izquierda", "gonadal_ridge_r": "cresta gonadal derecha",
                "dorsal_mesentery": "mesenterio dorsal", "hindgut": "intestino posterior", "coelom": "celoma",
                "pgc": "células germinales primordiales", "scf": "ligando SCF (modelos animales)", "kit": "receptor KIT"}
    mechanisms = {"migration": "CGP: pared del intestino posterior → mesenterio dorsal → crestas gonadales (agentes, aproximada)",
                  "chemotaxis": "orientación por gradiente de ligando (cualitativa; SCF/KIT en modelos animales)",
                  "ligand_receptor": "unión ligando-receptor en la membrana (esquemático)",
                  "proliferation": "división de CGP al llegar a las crestas (esquemático, conserva células)",
                  "apoptosis": "CGP extraviadas: condensación, burbujas y fragmentación (esquemático)",
                  "blood_flow": "flujo en la aorta dorsal (esquemático)"}
    RIDGE = {"l": (-58, 18), "r": (58, 18)}
    routes = ["hindgut_to_ridges"]

    def __init__(self, mech=None, fps=30, state=None):
        super().__init__(mech, fps, state)
        self.sims = {}
        mig = self.m("migration")
        if mig:
            m = mig[0]
            for side, sgn in (("l", -1), ("r", 1)):
                rx, ry = self.RIDGE[side]
                spec = dict(n=m.get("count", 8) // 2, seed=7 + (sgn > 0), t0=m["_t0"], t1=m.get("_end", m["_t1"] + 20),
                            arrive_by=m["_t1"], corridor=[[0, 118], [0, 80], [0, 40], [sgn * 10, 4], [sgn * 32, 6], [rx, ry]],
                            width=8, sources=[[rx, ry]], sigma=70, divide_at_goal=bool(self.m("proliferation")),
                            goal=[rx, ry], goal_radius=16, r=5.0, start_range=[0.0, 0.18],
                            strays=[m.get("count", 8) // 2 - 1] if (self.m("apoptosis") and sgn > 0) else [],
                            stray_die_after=(self.m("apoptosis")[0]["_t0"] - m["_t0"]) if self.m("apoptosis") else 99)
                self.sims[side] = S.simulate(json.dumps(spec), self.fps)

    def cells(self, t):
        out = []
        for side, sm in self.sims.items():
            f = S.at(sm, t)
            for i in range(sm["n"]):
                if sm["alive"][f, i] or sm["apo"][f, i] > 0:
                    if not sm["alive"][f, i] and sm["apo"][f, i] >= 1:
                        continue
                    out.append(dict(id=f"pgc:{side}{i}", x=sm["pos"][f, i, 0], y=sm["pos"][f, i, 1], head=sm["head"][f, i],
                                    mot=sm["mot"][f, i], div=sm["div"][f, i], apo=sm["apo"][f, i], stray=i in sm["strays"]))
        return out

    def anchors(self, t):
        A = {"neural_tube": np.array([0, -150.0]), "notochord": np.array([0, -100.0]), "dorsal_aorta": np.array([0, -62.0]),
             "mesonephros_l": np.array([-100, -22.0]), "mesonephros_r": np.array([100, -22.0]),
             "gonadal_ridge_l": np.array(self.RIDGE["l"], float), "gonadal_ridge_r": np.array(self.RIDGE["r"], float),
             "dorsal_mesentery": np.array([0, 60.0]), "hindgut": np.array([0, 140.0]), "coelom": np.array([-90, 110.0]),
             "scf": np.array([-58, 18.0]), "kit": np.array([0, 60.0])}
        cs = self.cells(t)
        if cs:
            P = np.array([[c["x"], c["y"]] for c in cs if not c["stray"]] or [[0, 60]])
            A["pgc"] = P.mean(0)
            for c in cs:
                A[c["id"]] = np.array([c["x"], c["y"]])
            st = [c for c in cs if c["stray"]]
            if st:
                A["pgc_stray"] = np.array([st[0]["x"], st[0]["y"]])
            if self.sims:
                A["kit"] = np.array([cs[0]["x"], cs[0]["y"]])
        return A

    def draw(self, cv, view, t):
        E.background(cv, view, t, seed=9)
        body = [(-150, -200), (0, -226), (150, -200), (196, -60), (188, 120), (120, 220), (0, 246), (-120, 220), (-188, 120), (-196, -60)]
        E.tissue(cv, view, body, "mesenchyme", z=0.5, seed=21, cell_size=11, eid="body")
        E.epithelium(cv, view, body + [body[0]], 6, "skin", z=0.6, cell_w=7, seed=22, closed=False)
        # celoma (cavidad) a ambos lados del mesenterio
        for sgn in (-1, 1):
            cav = [(sgn * 14, 46), (sgn * 70, 52), (sgn * 140, 70), (sgn * 160, 140), (sgn * 120, 200), (sgn * 40, 214), (sgn * 14, 170), (sgn * 12, 110)]
            E.tissue(cv, view, cav, "coelom", z=0.7, seed=23 + sgn, cells=False, bevel=5, wob=(2, 30), level=0.4, eid="coelom")
        # tubo neural, notocorda, aorta
        nt = [(40 * math.cos(a), -150 + 46 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
        E.tissue(cv, view, nt, "neural", z=0.9, seed=24, cell_size=6, eid="neural_tube", texture=0.25)
        E.tissue(cv, view, [(5 * math.cos(a), -150 + 26 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)],
                 "coelom", z=0.95, seed=25, cells=False, bevel=2, wob=None, level=0.3)
        E.tissue(cv, view, [(10 * math.cos(a), -100 + 10 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)],
                 "notochord", z=0.9, seed=26, cells=False, bevel=4, wob=None, eid="notochord")
        ao = [(-0.1, -62), (0.1, -62)]
        E.tissue(cv, view, [(22 * math.cos(a), -62 + 18 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)],
                 "aorta", z=0.9, seed=27, cells=False, bevel=3, wob=None, eid="dorsal_aorta")
        E.tissue(cv, view, [(17 * math.cos(a), -62 + 13 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)],
                 "vitelline", z=0.92, seed=28, cells=False, bevel=2, wob=None, level=0.25)
        for j in range(9):  # eritrocitos en sección (atraviesan el plano: aparecen y desaparecen)
            ph = (t * 0.9 + j * 0.37) % 1.0
            E.rbc(cv, view, -11 + (j % 3) * 11 + math.sin(t + j) * 2, -68 + (j // 3) * 6, 2.6 * math.sin(math.pi * ph) + 0.3,
                  angle=j * 0.7 + t, z=0.95)
        # mesonefros con túbulos
        for sgn, side in ((-1, "l"), (1, "r")):
            mx = sgn * 100
            E.tissue(cv, view, [(mx + 40 * math.cos(a), -22 + 34 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)],
                     "mesonephros", z=0.9, seed=30 + sgn, cell_size=8, eid=f"mesonephros_{side}")
            for k in range(4):
                tx, ty = mx + (k % 2) * 18 - 9, -36 + (k // 2) * 26
                E.tube(cv, view, [(tx - 8, ty), (tx, ty + 3), (tx + 8, ty)], 2.2, 3.2, "kidney" if False else "vessel_wall", "coelom", z=0.95, seed=40 + k)
            # cresta gonadal: epitelio celómico engrosado medial al mesonefros
            rx, ry = self.RIDGE[side]
            E.tissue(cv, view, [(rx + 26 * math.cos(a), ry + 20 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)],
                     "ridge", z=1.0, seed=50 + sgn, cell_size=6, eid=f"gonadal_ridge_{side}", texture=0.25)
            arc = [(rx + 27 * math.cos(a), ry + 21 * math.sin(a)) for a in np.linspace(0.2, math.pi - 0.2, 9)]
            E.epithelium(cv, view, arc, 6, "ridge", z=1.05, cell_w=5, seed=60 + sgn, apical=-1)
        # mesenterio dorsal + intestino posterior (en sección: anillo)
        E.tube(cv, view, [(0, -40), (0, 20), (0, 80), (0, 124)], 0.1, 7, "mesen_cell", "mesen_cell", z=1.0, seed=70, eid="dorsal_mesentery")
        E.tissue(cv, view, [(30 * math.cos(a), 146 + 28 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)],
                 "mesenchyme", z=1.05, seed=71, cell_size=7)
        ring = [(17 * math.cos(a), 146 + 15 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 20)]
        E.epithelium(cv, view, ring, 9, "endoderm", z=1.1, cell_w=5.5, seed=72, eid="hindgut", apical=-1)
        # ligando (SCF) difundiendo desde las crestas; se une a KIT de las CGP cercanas
        lr = self.m("ligand_receptor") or self.m("chemotaxis")
        cells = self.cells(t)
        if lr:
            m0 = lr[0]; a = _sstep((t - m0["_t0"]) / 1.0)
            rng = np.random.default_rng(3)
            for side in ("l", "r"):
                rx, ry = self.RIDGE[side]
                for j in range(26):
                    life = 3.0; ph = ((t - m0["_t0"]) / life + rng.random()) % 1.0
                    ang = rng.uniform(0, 2 * math.pi); dist = 6 + ph * 70
                    x, y = rx + math.cos(ang) * dist * (1 if side == "r" else 1), ry + math.sin(ang) * dist * 0.8 + ph * 18
                    if a > 0 and t >= m0["_t0"]:
                        sx, sy = view.s(x, y); R = max(1, int(view.px(1.0)))
                        if 0 <= sx < cv.w - R and 0 <= sy < cv.h - R and ph < 0.9:
                            cv.mat[int(sy):int(sy) + R, int(sx):int(sx) + R] = 0
                            from .materials import INDEX
                            cv.mat[int(sy):int(sy) + R, int(sx):int(sx) + R] = INDEX["signal"]
                            cv.lev[int(sy):int(sy) + R, int(sx):int(sx) + R] = 0.9 - ph * 0.5
                            cv.emit[int(sy):int(sy) + R, int(sx):int(sx) + R] = 0.8
        for i, c in enumerate(cells):
            bound = 0.0
            if lr and t >= lr[0]["_t0"] and not c["stray"]:
                near = min(math.hypot(c["x"] - self.RIDGE[s][0], c["y"] - self.RIDGE[s][1]) for s in self.RIDGE)
                bound = float(np.clip(1.3 - near / 90, 0, 1))
            sh = E.CellShape(5.0, "pgc", "pgc_nucleus", 0.52, seed=i + 3)
            sh.draw(cv, view, c["x"], c["y"], t, z=2.0 + i * 0.001, heading=c["head"], motility=c["mot"], phase=i * 1.3,
                    divide=c["div"], apoptosis=c["apo"], eid=c["id"], receptors=8 if lr else 0, bound=bound, glow=0.25)


# ============================================================================ gónada
class GonadFate(World):
    """Primer plano esquemático de la gónada indiferenciada colonizada: el entorno somático decide el destino.
    Panel izquierdo: entorno ovárico (nidos con células somáticas). Derecho: entorno testicular (cordones con Sertoli)."""
    id = "gonada_destino"
    title = "Gónada colonizada: destino ovogonia / espermatogonia (esquemático)"
    entities = {"ovary_env": "entorno ovárico (esquemático)", "testis_env": "entorno testicular (esquemático)",
                "oogonia": "ovogonias", "spermatogonia": "espermatogonias", "pgc": "CGP", "somatic": "células somáticas de soporte",
                "sertoli": "células de Sertoli"}
    mechanisms = {"differentiation": "CGP → ovogonia / espermatogonia según el entorno (cambio de estado, esquemático)",
                  "proliferation": "división (esquemático)"}

    def anchors(self, t):
        return {"ovary_env": np.array([-80, -20.0]), "testis_env": np.array([80, -20.0]), "oogonia": np.array([-80, 10.0]),
                "spermatogonia": np.array([80, 10.0]), "pgc": np.array([0, 0.0]), "somatic": np.array([-110, 40.0]),
                "sertoli": np.array([60, 40.0])}

    def draw(self, cv, view, t):
        E.background(cv, view, t, seed=13)
        d = self.m("differentiation"); u = _sstep((t - d[0]["_t0"]) / max(0.5, d[0]["_t1"] - d[0]["_t0"])) if d else 0
        for sgn, env in ((-1, "ovo"), (1, "esperma")):
            cx = sgn * 82
            outline = [(cx + 70 * math.cos(a), -10 + 120 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]
            E.tissue(cv, view, outline, "ridge", z=0.5, seed=80 + sgn, cell_size=7, eid="ovary_env" if sgn < 0 else "testis_env")
            E.epithelium(cv, view, outline + [outline[0]], 6, "ridge", z=0.6, cell_w=5, seed=81 + sgn)
            for k in range(5):
                yy = -80 + k * 38
                if sgn > 0:  # cordón: tubo con células de Sertoli rodeando a la célula germinal
                    E.tube(cv, view, [(cx - 46, yy), (cx, yy + 6), (cx + 46, yy)], 6, 7, "sertoli", "sertoli", z=0.8, seed=90 + k, cell_w=6)
                for j in range(3 if sgn < 0 else 2):
                    x = cx - 30 + j * (30 if sgn < 0 else 46) + (8 if k % 2 else 0)
                    y = yy + (6 if sgn > 0 else 0)
                    if sgn < 0:  # nido: células somáticas aplanadas alrededor
                        for q in range(6):
                            a = q * math.pi / 3 + k
                            E.CellShape(3.0, "sertoli", "nucleus", 0.5, seed=q + k).draw(cv, view, x + math.cos(a) * 9, y + math.sin(a) * 9, t, z=0.9)
                    mat = "pgc" if u < 0.5 else env
                    E.CellShape(5.2, mat, "pgc_nucleus", 0.5, seed=k * 3 + j).draw(cv, view, x, y, t, z=1.0, motility=0.1,
                                                                                  glow=0.4 * math.sin(math.pi * u), eid=f"germ:{sgn}{k}{j}")


WORLDS = {w.id: w for w in (SagittalEmbryo, TransverseSection, GonadFate)}


def catalog():
    return {k: w.describe() for k, w in WORLDS.items()}
