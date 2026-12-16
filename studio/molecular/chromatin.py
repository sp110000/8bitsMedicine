"""Cromatina desde estructuras experimentales: nucleosoma (PDB 1KX5, 1,9 Å) + ADN conector B continuo.

Qué es dato y qué es modelo (también en la ficha del activo y en CLASSIFICATION del mundo):
  · Nucleosoma: superficie molecular de 1KX5 (octámero de histonas Xenopus + 147 pb), con etiquetas por átomo:
    H3, H4, H2A, H2B, esqueleto azúcar-fosfato y bases. El ADN de la partícula se incluye hasta ±CORE_BP pb.
  · ADN fuera de la partícula (extremos ±CORE_BP…±73 y conector): modelo de doble hélice B. Sigue el eje medido
    en 1KX5 para los extremos y una curva de Bézier entre partículas, con fase medida en el cristal en la unión.
    Parámetros: 10,5 pb/vuelta, 0,334 nm/pb, fosfatos a 0,95 nm del eje y surco menor de 145°, medidos o
    comprobados en 1KX5 (`measure()`).
  · Disposición de la fibra: irregular («10 nm»; Ou et al. 2017, Science 357:eaag0025, ChromEMT), con conectores de
    25–50 pb (longitud de repetición ≈ 172–197 pb). No es la fibra regular de 30 nm, hoy discutida in vivo.
"""
from __future__ import annotations

import math
import time

import numpy as np

from . import pdb as P
from . import surface as S

PDB_ID = "1KX5"
CORE_BP = 62                     # pb de cada lado del eje diádico incluidos en el volumen de la partícula
TWIST = 2 * math.pi / 10.5       # rad/pb
RISE = 0.334                     # nm/pb
OMEGA = TWIST / RISE             # rad/nm
R_P = 0.95                       # nm, radio de los fosfatos (medido en 1KX5: 0,954 ± 0,08)
GROOVE = math.radians(145.0)     # desfase angular entre hebras al mismo nivel (surco menor)
HISTONES = {"A": 0, "E": 0, "B": 1, "F": 1, "C": 2, "G": 2, "D": 3, "H": 3}     # H3, H4, H2A, H2B
LABELS = ["histona H3", "histona H4", "histona H2A", "histona H2B", "ADN: esqueleto azúcar-fosfato", "ADN: bases"]
BACKBONE = {"P", "OP1", "OP2", "OP3", "O5'", "C5'", "C4'", "O4'", "C3'", "O3'", "C2'", "C1'"}
VBAR_DNA = 0.913                 # Å³/Da (volumen específico parcial del ADN ≈ 0,55 cm³/g)


def _atoms():
    f = P.fetch(PDB_ID)
    return f, P.atoms(f)


def _atom(A, xyz, ch, res, name):
    m = (A["chain"] == ch) & (A["resseq"] == res) & (A["name"] == name)
    return xyz[m][0] if m.any() else None


def measure():
    """Marco de la partícula y eje/fase del ADN por pb (n = −73…73), en nm y en el marco local.
    Marco: z = eje superhelicoidal (menor varianza), y = eje diádico (hacia el pb 0), origen = centroide del octámero."""
    from scipy.ndimage import uniform_filter1d
    f, A = _atoms(); xyz = A["xyz"] / 10.0
    prot = ~np.isin(A["chain"], ["I", "J"])
    c = xyz[prot].mean(0)
    ev, evec = np.linalg.eigh(np.cov((xyz - c).T)); z = evec[:, 0]
    bp = np.array([(_atom(A, xyz, "I", n, "C1'") + _atom(A, xyz, "J", -n, "C1'")) / 2 for n in range(-73, 74)])
    d0 = bp[73] - c; y = d0 - z * (d0 @ z); y /= np.linalg.norm(y); x = np.cross(y, z)
    if np.cross(x, y) @ z < 0:
        z = -z; x = np.cross(y, z)
    R = np.stack([x, y, z])
    ax = uniform_filter1d(bp, size=7, axis=0, mode="nearest")
    L = (ax - c) @ R.T
    t = np.gradient(L, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    u = np.cross(t[0], [0, 0, 1.0]); u /= np.linalg.norm(u); U = [u]
    for i in range(1, len(t)):                                   # transporte paralelo
        u = U[-1] - t[i] * (U[-1] @ t[i]); u /= np.linalg.norm(u); U.append(u)
    U = np.array(U); V = np.cross(t, U)
    ph = []
    for i, n in enumerate(range(-73, 74)):
        p = _atom(A, xyz, "I", n, "P")
        if p is None:
            ph.append(np.nan); continue
        q = (p - c) @ R.T - L[i]; q -= t[i] * (q @ t[i])
        ph.append(math.atan2(q @ V[i], q @ U[i]))
    ph = np.array(ph); ok = ~np.isnan(ph)
    ph[~ok] = np.interp(np.flatnonzero(~ok), np.flatnonzero(ok), np.unwrap(ph[ok]))
    ph = np.unwrap(ph)
    return {"R": R, "c": c, "axis": L, "t": t, "U": U, "phase": ph, "file": f}


def build_asset(name="nucleosome_1kx5", spacing=0.13, sigma=0.18):
    """Bake del nucleosoma con etiquetas por átomo → data/molecular/<name>.json + caché .npz."""
    g = measure(); f, A = _atoms(); xyz = A["xyz"] / 10.0
    dna = np.isin(A["chain"], ["I", "J"])
    keep = ~dna | (np.abs(A["resseq"]) <= CORE_BP)
    lab = np.where(dna, np.where(np.isin(A["name"], list(BACKBONE)), 4, 5),
                   np.array([HISTONES.get(ch, 0) for ch in A["chain"]]))
    loc = (xyz - g["c"]) @ g["R"].T
    el = A["element"][keep]
    w = np.array([S.MASS.get(e, 12.0) for e in el]); isd = dna[keep]
    vbar = float((w[~isd].sum() * S.VBAR_A3_PER_DA + w[isd].sum() * VBAR_DNA) / w.sum())
    G, lo, hi, info = S.bake(loc[keep], el, lab[keep], spacing=spacing, sigma=sigma, vbar=vbar)
    hdr = P.header(f)
    card = {"source": {"database": "RCSB PDB", "id": PDB_ID, "chains": "ABCDEFGHIJ", "file_sha256": P.sha256(f),
                       "title": hdr["title"], "method": hdr["method"], "resolution_A": hdr["resolution_A"], "license": P.LICENSE},
            "frame": {"definition": "z = eje superhelicoidal; y = eje diádico (hacia el pb 0); origen = centroide del octámero",
                      "units": "nm"},
            "dna_model": {"core_bp": CORE_BP, "twist_deg_per_bp": round(math.degrees(TWIST), 3), "rise_nm": RISE,
                          "phosphate_radius_nm": R_P, "groove_deg": round(math.degrees(GROOVE), 1)},
            "dna_axis_local_nm": g["axis"].round(4).tolist(), "dna_U_local": g["U"].round(5).tolist(),
            "dna_phase_rad": g["phase"].round(5).tolist(),
            "recipe": {"kind": "ncp", "pdb": PDB_ID, "spacing": spacing, "sigma": sigma, "vbar_mix_A3_per_Da": round(vbar, 4)},
            "bake": info, "label_names": LABELS,
            "fidelity": "estructura experimental (rayos X, 1,9 Å), superficie a ~4 Å; ADN de la partícula hasta ±62 pb",
            "entity": "partícula núcleo del nucleosoma (octámero H3-H4-H2A-H2B de Xenopus laevis + 147 pb)",
            "classification": "estructura experimental", "built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    return S.save(name, G, lo, hi, card)


# ------------------------------------------------------------------------------------------------ fibra
def _rot(rng):
    q = rng.normal(size=4); q /= np.linalg.norm(q); a, b, c, d = q
    return np.array([[a*a+b*b-c*c-d*d, 2*(b*c-a*d), 2*(b*d+a*c)], [2*(b*c+a*d), a*a-b*b+c*c-d*d, 2*(c*d-a*b)],
                     [2*(b*d-a*c), 2*(c*d+a*b), a*a-b*b-c*c+d*d]])


def _bezier(p0, t0, p1, t1, n):
    L = np.linalg.norm(p1 - p0); a = p0 + t0 * L * 0.38; b = p1 - t1 * L * 0.38
    u = np.linspace(0, 1, n)[:, None]
    return (1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * a + 3 * (1 - u) * u ** 2 * b + u ** 3 * p1


def layout(card, n=12, seed=1, linker_bp=(25, 50), start=(0.0, 0.0, 0.0), heading=(1.0, 0.0, 0.0), spread=0.55, tries=4000):
    """Disposición irregular de n nucleosomas unidos por conectores. → [(Rw (3×3: local→mundo), cw)], conectores (bp)."""
    rng = np.random.default_rng(seed)
    ax = np.asarray(card["dna_axis_local_nm"]); tl = np.gradient(ax, axis=0); tl /= np.linalg.norm(tl, axis=1)[:, None]
    e_in, t_in, e_out, t_out = ax[0], tl[0], ax[-1], tl[-1]
    poses = []; links = []
    R0 = _rot(rng); h = np.asarray(heading, float); h /= np.linalg.norm(h)
    poses.append((R0, np.asarray(start, float)))
    for k in range(1, n):
        Rk, ck = poses[-1]; pout = ck + Rk @ e_out; tout = Rk @ t_out
        for _ in range(tries):
            lb = int(rng.integers(linker_bp[0], linker_bp[1] + 1)); d = lb * RISE * 0.82
            dirv = tout + rng.normal(size=3) * spread + h * 0.35; dirv /= np.linalg.norm(dirv)
            pin = pout + dirv * d; Rn = _rot(rng); tin = Rn @ t_in
            if tin @ dirv < 0.35:
                continue
            cn = pin - Rn @ e_in
            if any(np.linalg.norm(cn - c) < 11.5 for _, c in poses):
                continue
            curve = _bezier(pout, tout, pin, tin, 24)
            if any(np.min(np.linalg.norm(curve[3:-3] - c, axis=1)) < 6.2 for _, c in poses + [(Rn, cn)]):
                continue
            poses.append((Rn, cn)); links.append(lb); break
        else:
            raise RuntimeError("fibra: no se encontró una posición sin choques")
    return poses, links


def dna_path(card, poses, links, step_bp=2, peel=None):
    """Polilínea del ADN fuera de las partículas, en mundo: [(x, y, z, fase)], [(ux, uy, uz, válido)].
    Cada conector: extremo +CORE_BP…+73 del nucleosoma k (eje medido) → Bézier → −73…−CORE_BP del k+1. La fase se
    transporta con giro B y se corrige en el conector para coincidir con la fase medida en la llegada.
    peel = {k: w}: «respiración» del nucleosoma k (exposición de sitio, Li & Widom 2004): con w ∈ [0, 1] los pb
    +CORE_BP…+73 de su extremo de salida se despegan del octámero y siguen la tangente en +CORE_BP."""
    ax = np.asarray(card["dna_axis_local_nm"]); Ul = np.asarray(card["dna_U_local"]); ph = np.asarray(card["dna_phase_rad"])
    i_out = np.arange(73 + CORE_BP - 2, 147, step_bp); i_out[-1] = 146
    i_in = np.arange(0, 73 - CORE_BP + 3, step_bp)
    Pts, Us = [], []
    for k, lb in enumerate(links):
        (Ra, ca), (Rb, cb) = poses[k], poses[k + 1]
        loc_out = ax[i_out].copy(); w = float((peel or {}).get(k, 0.0))
        t62 = ax[i_out[1]] - ax[i_out[0]]; t62 /= np.linalg.norm(t62)
        s_out = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(loc_out, axis=0), axis=1))])
        if w > 0:
            straight = loc_out[0] + t62[None] * s_out[:, None]
            loc_out = loc_out + (straight - loc_out) * (w * np.clip(s_out / max(s_out[-1], 1e-6) * 1.6, 0, 1))[:, None]
        A_pts = ca + loc_out @ Ra.T; B_pts = cb + ax[i_in] @ Rb.T
        ta = Ra @ (loc_out[-1] - loc_out[-2]); ta /= np.linalg.norm(ta); tb = Rb @ (ax[2] - ax[0]); tb /= np.linalg.norm(tb)
        mid = _bezier(A_pts[-1], ta, B_pts[0], tb, max(6, int(lb * RISE / 1.6)))[1:-1]
        pts = np.concatenate([A_pts, mid, B_pts])
        # marco transportado desde el U medido en la salida; fase acumulada por longitud de arco
        U0 = Ra @ Ul[i_out[0]]
        T = np.gradient(pts, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
        U = [U0 - T[0] * (U0 @ T[0])]; U[0] /= np.linalg.norm(U[0])
        for i in range(1, len(pts)):
            u = U[-1] - T[i] * (U[-1] @ T[i]); U.append(u / np.linalg.norm(u))
        U = np.array(U)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        phi = ph[i_out[0]] + OMEGA * s
        # llegada: fase medida en el marco medido del nucleosoma k+1, expresada en el marco transportado
        Ub = Rb @ Ul[i_in[-1]]; Vb = np.cross(T[-1], U[-1])
        target = ph[i_in[-1]] + math.atan2(Ub @ Vb, Ub @ U[-1])
        err = (target - phi[-1] + math.pi) % (2 * math.pi) - math.pi
        na = len(A_pts); nb = len(B_pts)
        ramp = np.clip((np.arange(len(pts)) - (na - 1)) / max(1, len(pts) - nb - na + 1), 0, 1)
        phi = phi + err * ramp                                           # ajuste de giro repartido en el conector
        for i in range(len(pts)):
            Pts.append([*pts[i], phi[i]]); Us.append([*U[i], 1.0 if i < len(pts) - 1 else 0.0])
    return np.asarray(Pts, np.float32), np.asarray(Us, np.float32)
