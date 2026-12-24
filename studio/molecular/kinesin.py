"""Mundo molecular reutilizable: kinesina-1 transportando una mitocondria sobre un microtúbulo.

Clasificación científica (se copia al informe de cada plano):
  · microtúbulo y dominios motores: superficies de estructuras experimentales (PDB 4HNA, CC0);
  · red del microtúbulo: 13 protofilamentos, red B con costura, parámetros ajustados por contacto estérico;
  · ciclo mecanoquímico: MODELO MECANÍSTICO SIMPLIFICADO (mano sobre mano asimétrico) — no es una simulación
    biofísica cuantitativa. Paso de 8,2 nm por ATP; cada cabeza avanza 16,4 nm alternando el lado de paso;
  · conector del cuello, hélice superenrollada, TRAK/Miro y membrana mitocondrial: modelos ilustrativos;
  · tiempo: ralentizado (kinesina in vitro ≈ 100 pasos/s; aquí 1 paso cada `step_s` segundos);
  · posiciones del ATP/ADP/Pi: trayectorias ilustrativas (la difusión real es aleatoria y mucho más rápida).

Cadena de unión a la carga (mecanísticamente defendible): cola de KIF5 → TRAK1/2 (Milton) → Miro1/2 (RHOT) anclada
en la membrana mitocondrial externa (Stowers et al. 2002, Neuron 36:1063; Glater et al. 2006, J Cell Biol 173:545;
Fransson et al. 2006, Biochem Biophys Res Commun 344:500; van Spronsen et al. 2013, Neuron 77:485).
Las cadenas ligeras (KLC) no se representan (TRAK puede unirse a la cadena pesada sin KLC: Glater 2006).
"""
from __future__ import annotations

import math

import numpy as np

from .assets import KINESIN, MT
from .surface import card

CLASSIFICATION = {
    "structures": "experimental (PDB 4HNA: α/β-tubulina y dominio motor de KIF5B)",
    "lattice": "modelo geométrico con parámetros ajustados (13 PF, red B, costura)",
    "mechanism": "modelo mecanístico simplificado (no simulación cuantitativa)",
    "adaptors": "modelos ilustrativos (hélice superenrollada, TRAK, Miro, membrana mitocondrial)",
    "time": "ralentizado",
    "colors": "convención de identificación molecular (las proteínas no tienen color a esta escala)",
}

SLOTS = {"head_a": 0, "head_b": 1, "cargo": 2, "atp": 3, "adp": 4, "pi": 5}
SEGS = {"nl_a0": 0, "nl_a1": 1, "nl_b0": 2, "nl_b1": 3, "coil0": 4, "coil1": 5, "trak": 6}

DEFAULTS = {"step_s": 2.2, "start_site": 0, "mito_radius": 250.0, "mito_half_length": 350.0, "gap": 58.0,
            "mt_x0": -160.0, "mt_x1": 260.0, "crowd": True, "crowd_z0": 30.0, "background_mt": True, "seed": 3}


def _Rx(a):
    c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def _Ry(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def _Rz(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def _M(R, t):
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = t; return M


def _ss(x, a, b):
    u = np.clip((x - a) / (b - a), 0.0, 1.0); return u * u * (3 - 2 * u)


def _slerp(R0, R1, u):
    from scipy.spatial.transform import Rotation, Slerp
    return Slerp([0, 1], Rotation.from_matrix([R0, R1]))([u]).as_matrix()[0]


def _bez(p0, p1, p2, p3, u):
    a = 1 - u; return a ** 3 * p0 + 3 * a * a * u * p1 + 3 * a * u * u * p2 + u ** 3 * p3


def _noise(t, seed, f=0.7):
    """Fluctuación suave determinista (suma de senos): ilustra la agitación térmica, no la reproduce."""
    r = np.random.default_rng(seed); ph = r.uniform(0, 6.28, (3, 3)); fr = r.uniform(0.6, 1.4, (3, 3)) * f
    return np.array([sum(math.sin(fr[i, k] * t + ph[i, k]) / (k + 1) for k in range(3)) for i in range(3)]) / 1.8


class KinesinWorld:
    def __init__(self, **params):
        self.p = dict(DEFAULTS, **params)
        hc = card("kinesin_head_4hna")
        self.bc = np.array(hc["bound_center_in_dimer_frame_nm"])
        A = hc["anchors_nm"]
        self.nl0, self.nl1, self.pocket = np.array(A["nl_start"]), np.array(A["nl_end_docked"]), np.array(A["nucleotide_pocket"])
        self.R, self.per, self.rise, self.npf, self.seam = MT["radius_nm"], MT["period_nm"], MT["rise_per_pf_nm"], MT["n_pf"], 6
        self.shift0 = ((0 + self.seam) % self.npf) * self.rise          # protofilamento k = 0 (arriba, +y)
        self.y0 = self.site(0)[1]
        self.step_s = float(self.p["step_s"])

    # ------------------------------------------------------------------------------------------- geometría
    def site(self, n):
        """Centro del dominio motor unido al dímero n del protofilamento superior (marco del mundo, nm)."""
        return np.array([n * self.per + self.shift0 + self.bc[0], self.R + self.bc[1], self.bc[2]])

    def scene(self):
        p = self.p; Rm, Lm = p["mito_radius"], p["mito_half_length"]
        head = {"op": "rigid", "slot": None, "bound": 5.5, "children": [{"prim": "mvol", "name": "kinesin_head_4hna", "mats": ["kinesin_motor"]}]}
        hA = dict(head, slot=SLOTS["head_a"]); hB = dict(head, slot=SLOTS["head_b"])
        miro = {"op": "smooth", "k": 0.6, "mat": "miro", "children": [
            {"prim": "ellipsoid", "c": [0, -Rm - 2.4, 0], "r": [2.6, 2.0, 2.2]},
            {"prim": "ellipsoid", "c": [2.4, -Rm - 4.4, 0.8], "r": [2.0, 1.7, 1.8]},
            {"prim": "ellipsoid", "c": [-1.8, -Rm - 5.2, -0.6], "r": [2.3, 1.9, 2.0]}]}
        omm = {"op": "displace", "amp": 0.9, "freq": 0.16, "children": [
            {"prim": "capsule", "a": [-Lm, 0, 0], "b": [Lm, 0, 0], "r": Rm, "mat": "mito_outer_membrane"}]}
        cargo = {"op": "rigid", "slot": SLOTS["cargo"], "bound": Lm + Rm + 10, "children": [{"op": "union", "children": [omm, miro]}]}
        nuc = lambda s, m: {"op": "rigid", "slot": SLOTS[s], "bound": 1.2, "children": [{"prim": "mvol", "name": "atp_pubchem_5957", "mats": [m]}]}
        pi = {"op": "rigid", "slot": SLOTS["pi"], "bound": 0.6, "children": [{"prim": "sphere", "r": 0.32, "mat": "adp_pi"}]}
        kids = [{"prim": "mt_lattice", "x0": p["mt_x0"], "x1": p["mt_x1"]}, hA, hB, cargo, nuc("atp", "atp"), nuc("adp", "adp_pi"), pi,
                {"prim": "seg", "slot": SEGS["nl_a0"], "mat": "kinesin_neck"}, {"prim": "seg", "slot": SEGS["nl_a1"], "mat": "kinesin_neck"},
                {"prim": "seg", "slot": SEGS["nl_b0"], "mat": "kinesin_neck"}, {"prim": "seg", "slot": SEGS["nl_b1"], "mat": "kinesin_neck"},
                {"prim": "coil", "slot": SEGS["coil0"], "pitch": 14.0, "rh": 0.48, "mat": "kinesin_stalk"},
                {"prim": "coil", "slot": SEGS["coil1"], "pitch": 14.0, "rh": 0.48, "mat": "kinesin_stalk"},
                {"prim": "coil", "slot": SEGS["trak"], "pitch": 14.0, "rh": 0.48, "mat": "trak_adaptor"}]
        if p["background_mt"]:
            kids.append({"prim": "mt_lattice", "x0": -600, "x1": 600, "c": [40, -30, 110], "rot": [0, 18, 0]})
        if p["crowd"]:
            kids.append({"prim": "crowd", "cell": 26.0, "rmin": 2.2, "rmax": 6.5, "density": 0.32, "seed": p["seed"], "mat": "cytosol_crowder",
                         "exclude_x_cyl": [[0, 0, 26.0], [40, 18, 34.0]], "box": [0, 0, p["crowd_z0"] + 300, 900, 260, 300]})
        return {"op": "union", "children": kids}

    # ------------------------------------------------------------------------------------------- mecanismo
    def _tether(self, s, side):
        """Pose de la cabeza libre (ADP) detrás de la cabeza unida en el sitio s."""
        c = self.site(s) + np.array([-6.2, 3.8, 2.3 * side])
        return c, _Rz(math.radians(28)) @ _Rx(math.radians(18 * side))

    def _wpos(self, pose, local):
        c, R = pose; return c + R @ local

    def state(self, t):
        """Estado del mecanismo en el tiempo t (s): poses, segmentos y eventos para rótulos y narración."""
        T = self.step_s; i = int(math.floor(t / T)); u = t / T - i
        s = self.p["start_site"] + i
        side = 1.0 if i % 2 == 0 else -1.0
        heads = ("head_a", "head_b") if i % 2 == 0 else ("head_b", "head_a")
        X, Y = heads                                          # X: unida (delante al empezar); Y: libre, detrás
        I = np.eye(3)
        bound_s = (self.site(s), I); bound_n = (self.site(s + 1), I)
        teth = self._tether(s, side)
        # cabeza X: unida al sitio s; al final del ciclo (u > 0.85) se suelta y queda detrás de la nueva cabeza unida
        if u < 0.85:
            px = bound_s
        else:
            k = _ss(u, 0.85, 1.0); tc, tR = self._tether(s + 1, -side)
            lift = np.array([0, 1.2, 0]) * math.sin(math.pi * k)
            px = ((1 - k) * bound_s[0] + k * tc + lift, _slerp(I, tR, k))
        # cabeza Y: espera (u < 0.2), se balancea al acoplarse el conector de X (0.2–0.48), aterriza (0.48–0.56)
        jig = _noise(t, 11 + i) * 0.35
        if u < 0.2:
            py = (teth[0] + jig, teth[1])
        elif u < 0.48:
            k = _ss(u, 0.2, 0.48)
            apex = self.site(s) + np.array([1.0, 6.8, 4.2 * side]); land = self.site(s + 1) + np.array([0.0, 1.4, 0.7 * side])
            c = _bez(teth[0], teth[0] + np.array([2.0, 3.0, 2.0 * side]), apex, land, k)
            py = (c + jig * (1 - k), _slerp(teth[1], I, k))
        elif u < 0.56:
            k = _ss(u, 0.48, 0.56); land = self.site(s + 1) + np.array([0.0, 1.4, 0.7 * side])
            py = ((1 - k) * land + k * bound_n[0], I)
        else:
            py = bound_n
        # acoplamiento del conector del cuello de X (tras unir ATP) y desacoplamiento al soltarse
        dX = _ss(u, 0.2, 0.4) * (1 - _ss(u, 0.85, 0.95))
        J_free = lambda pose: self._wpos(pose, self.nl0) + pose[1] @ np.array([-1.6, 3.0, 0.4])
        J_dock = self._wpos(px, self.nl1)
        J = (1 - dX) * J_free(px) + dX * J_dock
        if u >= 0.85:
            k = _ss(u, 0.85, 1.0); J = (1 - k) * J + k * J_free(bound_n)
        # carga: movimiento amortiguado (el centro de masa avanza 8,2 nm por paso)
        prog = t / T
        p = self.p; Rm = p["mito_radius"]
        cx = self.site(self.p["start_site"])[0] + self.per * (prog - 0.6) - 26.0
        cy = self.y0 + p["gap"] + Rm
        sway = _noise(t, 5) * np.array([1.2, 0.8, 1.6])
        cargo = (np.array([cx, cy, 0.0]) + sway * 0.6, _Rz(math.radians(0.6 * math.sin(0.4 * t))))
        M_attach = cargo[0] + cargo[1] @ np.array([0.0, -Rm - 6.4, 0.0])
        C1 = J + np.array([-3.2, 13.5, 0.6]) + _noise(t, 21) * 0.9
        C2 = C1 + 0.58 * (M_attach - C1) + _noise(t, 31) * 1.4
        # nucleótidos
        atp_on = 0.02 < u < 0.2; atp_k = _ss(u, 0.02, 0.2)
        pocketX = self._wpos(px, self.pocket)
        a0 = pocketX + np.array([-14.0, 16.0, 10.0 * side])
        atp = _bez(a0, a0 + np.array([6, -8, -4 * side]), pocketX + np.array([-3, 4, 3 * side]), pocketX, atp_k) + _noise(t, 41) * 0.8 * (1 - atp_k)
        adp_on = 0.52 < u < 0.7; adp_k = _ss(u, 0.52, 0.7); pocketY = self._wpos(py, self.pocket)
        adp = pocketY + np.array([3.0, 9.0, 8.0 * side]) * adp_k + _noise(t, 43) * 0.6 * adp_k
        pi_on = 0.68 < u < 0.86; pi_k = _ss(u, 0.68, 0.86)
        pi = pocketX + np.array([-2.0, 7.0, -7.0 * side]) * pi_k + _noise(t, 47) * 0.5 * pi_k
        rot_nuc = _Ry(t * 0.9) @ _Rx(t * 0.6)
        def linker(pose, J, d):
            a = self._wpos(pose, self.nl0)
            mid_d = self._wpos(pose, 0.5 * (self.nl0 + self.nl1) + np.array([0, 0.35, 0]))
            mid_u = 0.5 * (a + J) + np.array([0, 0.7, 0])
            return a, (1 - d) * mid_u + d * mid_d
        aX, mX = linker(px, J, dX); aY, mY = linker(py, J, 0.0)
        poses = {X: px, Y: py}
        nl = {X: (aX, mX), Y: (aY, mY)}
        events = []
        if atp_on: events.append("atp_binding")
        if 0.2 <= u < 0.4: events.append("neck_linker_docking")
        if 0.2 <= u < 0.56: events.append("power_stroke_swing")
        if adp_on: events.append("adp_release")
        if 0.56 <= u < 0.85: events.append("two_heads_bound")
        if pi_on: events.append("pi_release")
        if u >= 0.85: events.append("rear_head_detach")
        return {"t": t, "step": i, "phase": u, "site": s, "side": side, "poses": poses, "J": J, "C1": C1, "C2": C2, "M": M_attach,
                "cargo": cargo, "nl": nl, "atp": (atp_on, atp, rot_nuc), "adp": (adp_on, adp, rot_nuc), "pi": (pi_on, pi),
                "events": events, "com_nm": float((poses[X][0][0] + poses[Y][0][0]) / 2)}

    def com_smooth(self, t):
        """Centro de masa promedio (avance uniforme de 8,2 nm por paso): referencia suave para la cámara."""
        return float(self.site(self.p["start_site"])[0] + self.per * (t / self.step_s) - self.per * 0.5)

    def apply(self, R, st):
        for name in ("head_a", "head_b"):
            c, Rm = st["poses"][name]; R.set_rigid(SLOTS[name], _M(Rm, c))
        c, Rm = st["cargo"]; R.set_rigid(SLOTS["cargo"], _M(Rm, c))
        on, pos, rot = st["atp"]; R.set_rigid(SLOTS["atp"], _M(rot, pos), visible=on)
        on, pos, rot = st["adp"]; R.set_rigid(SLOTS["adp"], _M(rot, pos), visible=on)
        on, pos = st["pi"]; R.set_rigid(SLOTS["pi"], _M(np.eye(3), pos), visible=on)
        J = st["J"]; rr = 0.42
        for name, (s0, s1) in (("head_a", ("nl_a0", "nl_a1")), ("head_b", ("nl_b0", "nl_b1"))):
            a, m = st["nl"][name]
            R.set_seg(SEGS[s0], a, rr, m, rr); R.set_seg(SEGS[s1], m, rr, J, rr)
        # hélices superenrolladas: radio de tubo 0,5 nm (hélice α ≈ 1 nm de diámetro); fase continua entre tramos
        L0 = np.linalg.norm(st["C1"] - J); L1 = np.linalg.norm(st["C2"] - st["C1"])
        R.set_seg(SEGS["coil0"], J, 0.5, st["C1"], 0.0)
        R.set_seg(SEGS["coil1"], st["C1"], 0.5, st["C2"], -2 * math.pi * L0 / 14.0)
        R.set_seg(SEGS["trak"], st["C2"], 0.5, st["M"], -2 * math.pi * (L0 + L1) / 14.0)

    def anchors(self, st):
        """Puntos con nombre para rótulos (proyectados con la misma cámara)."""
        X = "head_a" if st["step"] % 2 == 0 else "head_b"; Y = "head_b" if X == "head_a" else "head_a"
        return {"cabeza_unida": st["poses"][X][0], "cabeza_libre": st["poses"][Y][0], "conector_cuello": st["J"],
                "tallo": 0.5 * (st["J"] + st["C1"]), "trak_miro": st["M"], "atp": st["atp"][1],
                "microtubulo": np.array([st["com_nm"] - 30, 0, self.R + 2]),
                "membrana_mitocondrial": st["M"] + np.array([-40, 8, 0]), **self._lattice_anchors()}

    def _lattice_anchors(self):
        """Anclas fijas de la red (protofilamento superior, por delante del motor): monómeros α y β de un mismo
        dímero (centroides separados 4,18 nm en PDB 4HNA; β hacia el extremo +) y los dos extremos del segmento."""
        n = self.p["start_site"] + int(self.p.get("label_dimer_ahead", 10))
        xc = n * self.per + self.shift0; d = MT.get("ab_centroid_sep_nm", 4.18) / 2; top = self.R + 2.2
        return {"tubulina_alfa": np.array([xc - d, top, 0.0]), "tubulina_beta": np.array([xc + d, top, 0.0]),
                "extremo_mas": np.array([self.p["mt_x1"], self.R + 1.0, 0.0]),
                "extremo_menos": np.array([self.p["mt_x0"], self.R + 1.0, 0.0])}
