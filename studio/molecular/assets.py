"""Recetas reproducibles de activos moleculares (PDB/PubChem → SDF etiquetada) y constantes de la red del microtúbulo.

Todas las cifras llevan su fuente. Los parámetros de red (radio y giro del dímero) se AJUSTAN por contacto estérico
lateral entre protofilamentos vecinos con los átomos de 4HNA (ver `fit_lattice`); no se copian de un dibujo.
"""
from __future__ import annotations

import json
import os
import time
import urllib.request
from pathlib import Path

import numpy as np

from . import pdb as P
from . import surface as S

# ── Red del microtúbulo (13 protofilamentos, red B con costura, hélice de 3 inicios levógira) ─────────────────────
# 13 PF, red B y costura: Kikkawa et al. 1994 (Nature 368:869); Mandelkow et al. 1986 (J Cell Biol 102:1067).
# Ascenso de 3 monómeros (≈12,3 nm) en una vuelta → 0,946 nm por protofilamento; periodo del dímero ≈ 8,2 nm.
MT = {
    "n_pf": 13,
    "period_nm": 8.2,
    "rise_per_pf_nm": -0.946,   # signo negativo = hélice levógira en nuestro marco (ángulo +y→+z, eje +x = extremo +)
    "radius_nm": 11.2,          # ajustado (fit_lattice): 3 pares < 3 Å, 291 pares < 6 Å, luz ≈ 16,8 nm de diámetro
    "roll_deg": -16.0,          # giro del dímero alrededor del eje del protofilamento (ajustado)
    "ab_centroid_sep_nm": 4.18, # distancia entre centroides de α y β (PDB 4HNA, cadenas A y B; medida)
    "sources": ["PDB 4HNA (Gigant et al. 2013, Nat Struct Mol Biol 20:1001)",
                "Kikkawa et al. 1994, Nature 368:869", "Nogales et al. 1999, Cell 96:79",
                "ajuste estérico propio (studio/molecular/assets.py: fit_lattice)"],
    "notes": ("La quiralidad levógira procede de la literatura: el ajuste estérico simple no la discrimina. "
              "Las colas C-terminales desordenadas (E-hooks) no están resueltas en 4HNA y no se representan."),
}

# ── Kinesina-1 (KIF5B humana, UniProt P33176) ─────────────────────────────────────────────────────────────────────
# Paso de 8,2 nm por ATP del centro de masa (16,4 nm por cabeza, mano sobre mano):
#   Svoboda et al. 1993 (Nature 365:721); Yildiz et al. 2004 (Science 303:676); Asbury et al. 2003 (Science 302:2130).
# Conector del cuello (neck linker, res. ~324–337) que se acopla al núcleo motor al unir ATP: Rice et al. 1999 (Nature 402:778).
# Velocidad típica in vitro ~0,8 µm/s (≈100 pasos/s): Block 2007 (Biophys J 92:2986), revisión.
KINESIN = {
    "step_nm": 8.2,
    "speed_nm_s_in_vitro": 800.0,
    "neck_linker": [324, 337],
    "motor_core_max_res": 323,
    "uniprot": "P33176",
    "sources": ["PDB 4HNA", "Rice et al. 1999, Nature 402:778", "Yildiz et al. 2004, Science 303:676",
                "Asbury et al. 2003, Science 302:2130", "Block 2007, Biophys J 92:2986"],
}

RECIPES = {
    "nucleosome_1kx5": {"kind": "ncp", "pdb": "1KX5", "spacing": 0.13, "sigma": 0.18,
                        "label_names": ["H3", "H4", "H2A", "H2B", "ADN esqueleto", "ADN bases"],
                        "fidelity": "estructura experimental (rayos X, 1,9 Å), superficie a ~4 Å; ADN |n| ≤ 62 pb"},
    "tubulin_ab_4hna": {"kind": "pdb", "pdb": "4HNA", "chains": "AB", "labels": {"A": 0, "B": 1},
                        "label_names": ["alfa-tubulina", "beta-tubulina"], "spacing": 0.15, "sigma": 0.2,
                        "fidelity": "estructura experimental (cristalografía de rayos X, 3,19 Å), superficie a ~5 Å",
                        "entity": "heterodímero αβ-tubulina (GTP/GDP); orientación en la red ajustada"},
    "kinesin_head_4hna": {"kind": "pdb", "pdb": "4HNA", "chains": "K", "max_res": 323, "labels": {"K": 0},
                          "label_names": ["núcleo motor"], "spacing": 0.12, "sigma": 0.2,
                          "fidelity": "estructura experimental (4HNA, estado ADP·AlFx ≈ transición de la hidrólisis); "
                                      "el conector del cuello se modela aparte para poder animar su acoplamiento",
                          "entity": "dominio motor de kinesina-1 humana (KIF5B 5–323)"},
    # Perfiles de representación del MISMO nucleosoma (decisión del director, 16-12-2026): cambia el suavizado de la
    # superficie y el etiquetado, nunca las coordenadas. Atómico ≈ esferas de van der Waals (σ pequeño, volumen físico).
    "nucleosome_1kx5_atomico": {"kind": "ncp", "pdb": "1KX5", "spacing": 0.05, "sigma": 0.055, "labels": "elementos",
                                "label_names": ["carbono", "nitrógeno", "oxígeno", "azufre", "fósforo"],
                                "fidelity": "estructura experimental (1,9 Å); superficie de volumen físico con σ = 0,055 nm "
                                            "(aprox. esferas de van der Waals; sin hidrógenos)"},
    "nucleosome_1kx5_organico": {"kind": "ncp", "pdb": "1KX5", "spacing": 0.15, "sigma": 0.34,
                                 "label_names": ["histona H3", "histona H4", "histona H2A", "histona H2B",
                                                 "ADN: esqueleto azúcar-fosfato", "ADN: bases"],
                                 "fidelity": "estructura experimental (1,9 Å) suavizada a ~7 Å (forma global; sin detalle atómico)"},
    "atp_pubchem_5957": {"kind": "pubchem", "cid": 5957, "spacing": 0.05, "sigma": 0.08, "label_names": ["ATP"],
                         "fidelity": "conformación 3D calculada por PubChem (no experimental)", "entity": "ATP"},
}


def _lattice_frame(A):
    """Marco del dímero en la red: x = α→β (hacia el extremo +), y = exterior (hacia la kinesina), girado `roll_deg`."""
    c = lambda ch: A["xyz"][A["chain"] == ch].mean(0)
    ca, cb, ck = c("A"), c("B"), c("K")
    R, o = S.frame_from(cb - ca, ck - (ca + cb) / 2, (ca + cb) / 2)
    a = np.radians(MT["roll_deg"]); cr, sr = np.cos(a), np.sin(a)
    Rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    return Rx @ R, o


def _pubchem_sdf(cid):
    f = P.CACHE / f"pubchem_{cid}_3d.sdf"
    if not f.exists():
        P.CACHE.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/record/SDF?record_type=3d", f)
    lines = f.read_text().splitlines()
    na = int(lines[3][:3])
    xyz, el = [], []
    for l in lines[4:4 + na]:
        x, y, z, e = float(l[0:10]), float(l[10:20]), float(l[20:30]), l[31:34].strip().upper()
        if e != "H":
            xyz.append((x, y, z)); el.append(e)
    return f, np.array(xyz), el


def build(name):
    r = RECIPES[name]
    if r["kind"] == "ncp":                       # nucleosoma (PDB 1KX5): receta propia en chromatin.py
        from .chromatin import build_asset
        return build_asset(name, spacing=r["spacing"], sigma=r["sigma"], labels=r.get("labels", "histonas"))
    if r["kind"] == "pdb":
        f = P.fetch(r["pdb"])
        A = P.atoms(f, chains="ABK")
        R, o = _lattice_frame(A)
        m = np.isin(A["chain"], list(r["chains"]))
        if "max_res" in r:
            m &= A["resseq"] <= r["max_res"]
        xyz = S.to_local(A["xyz"][m], R, o)
        extra = {}
        if name == "kinesin_head_4hna":
            center = xyz.mean(0)
            mk = A["chain"] == "K"
            ca = lambda res: S.to_local(A["xyz"][mk & (A["resseq"] == res) & (A["name"] == "CA")], R, o)[0] - center
            extra = {"bound_center_in_dimer_frame_nm": [round(float(v), 4) for v in center],
                     "anchors_nm": {"nl_start": ca(KINESIN["neck_linker"][0]).round(4).tolist(),
                                    "nl_end_docked": ca(KINESIN["neck_linker"][1]).round(4).tolist(),
                                    "nucleotide_pocket": (S.to_local(A["xyz"][(A["chain"] == "K") & A["het"]], R, o).mean(0) - center).round(4).tolist()
                                    if False else None}}
            # bolsillo de nucleótido: centro de los HETATM de la cadena K (ADP·Mg·AlFx)
            Ah = P.atoms(f, chains="K", hetero=True)
            het = Ah["het"] & (Ah["resname"] != "HOH")
            extra["anchors_nm"]["nucleotide_pocket"] = (S.to_local(Ah["xyz"][het], R, o).mean(0) - center).round(4).tolist()
            xyz = xyz - center
        lab = np.array([r["labels"][c] for c in A["chain"][m]])
        G, lo, hi, info = S.bake(xyz, A["element"][m], lab, spacing=r["spacing"], sigma=r["sigma"])
        hdr = P.header(f)
        card = {"source": {"database": "RCSB PDB", "id": r["pdb"], "chains": r["chains"], "file_sha256": P.sha256(f),
                           "title": hdr["title"], "method": hdr["method"], "resolution_A": hdr["resolution_A"],
                           "license": P.LICENSE},
                "frame": {"definition": "x = centroide α→β (extremo +); y = hacia la kinesina, girado roll_deg alrededor de x",
                          "roll_deg": MT["roll_deg"], "units": "nm"},
                **extra}
    else:
        f, xyz_A, el = _pubchem_sdf(r["cid"])
        xyz = (xyz_A - xyz_A.mean(0)) / 10.0
        G, lo, hi, info = S.bake(xyz, el, np.zeros(len(el)), spacing=r["spacing"], sigma=r["sigma"], pad=0.4)
        card = {"source": {"database": "PubChem", "cid": r["cid"], "file_sha256": P.sha256(f),
                           "license": {"id": "dominio público (NCBI)", "policy": "https://www.ncbi.nlm.nih.gov/home/about/policies/"}}}
    card.update({"recipe": {k: v for k, v in r.items() if k not in ("fidelity", "entity")}, "bake": info,
                 "fidelity": r["fidelity"], "entity": r["entity"], "label_names": r["label_names"],
                 "classification": "estructura experimental" if r["kind"] == "pdb" else "modelo calculado",
                 "built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    return S.save(name, G, lo, hi, card)


def fit_lattice(radii=np.arange(10.0, 12.01, 0.2), rolls=range(-40, 41, 4)):
    """Reproduce el ajuste de radio y giro (pares de átomos pesados entre protofilamentos vecinos)."""
    from scipy.spatial import cKDTree
    f = P.fetch("4HNA"); A = P.atoms(f, chains="ABK")
    c = lambda ch: A["xyz"][A["chain"] == ch].mean(0)
    ca, cb, ck = c("A"), c("B"), c("K")
    R, o = S.frame_from(cb - ca, ck - (ca + cb) / 2, (ca + cb) / 2)
    D0 = S.to_local(A["xyz"], R, o)[np.isin(A["chain"], ["A", "B"])]
    out = []
    for rl in rolls:
        a = np.radians(rl); D = D0 @ np.array([[1, 0, 0], [0, np.cos(a), np.sin(a)], [0, -np.sin(a), np.cos(a)]])
        for Rad in radii:
            def place(k, n):
                ang = 2 * np.pi * k / 13; y = D[:, 1] + Rad; z = D[:, 2]
                return np.stack([D[:, 0] + k * MT["rise_per_pf_nm"] + n * MT["period_nm"], y * np.cos(ang) - z * np.sin(ang),
                                 y * np.sin(ang) + z * np.cos(ang)], 1)
            P0 = np.concatenate([place(0, n) for n in (-1, 0, 1)]); P1 = np.concatenate([place(1, n) for n in (-1, 0, 1)])
            d, _ = cKDTree(P0).query(P1)
            out.append({"roll": rl, "R": round(float(Rad), 2), "clash_lt_3A": int((d < 0.3).sum()), "contacts_lt_6A": int((d < 0.6).sum())})
    return out


if __name__ == "__main__":
    import sys
    for n in (sys.argv[1:] or RECIPES):
        c = build(n); print(n, c["bake"])
