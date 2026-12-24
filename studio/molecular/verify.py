"""Verificación de las estructuras experimentales usadas en pantalla (decisión del director, 16-12-2026):
¿la estructura corresponde realmente a la entidad representada (organismo, proteína, cobertura)?

Para cada cadena usada: organismo de origen (registro SOURCE del PDB), secuencia depositada (SEQRES), residuos
realmente resueltos (con Cα), identidad de secuencia con el ortólogo HUMANO canónico de UniProt (alineamiento local
propio, sin dependencias) y lo que el estudio reconstruye o simplifica. Resultado: data/molecular/verificacion_estructuras.json

Uso: python3 -m studio.molecular.verify            (descarga UniProt a ~/bysp_cache/uniprot; gratuito, sin clave)
"""
from __future__ import annotations

import json
import os
import time
import urllib.request
from pathlib import Path

from . import pdb as P

CACHE = Path(os.environ.get("BYSP_CACHE", Path.home() / "bysp_cache")) / "uniprot"
OUT = Path(__file__).resolve().parents[2] / "data/molecular/verificacion_estructuras.json"
AA3 = {"ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C", "GLN": "Q", "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I",
       "LEU": "L", "LYS": "K", "MET": "M", "PHE": "F", "PRO": "P", "SER": "S", "THR": "T", "TRP": "W", "TYR": "Y", "VAL": "V",
       "MSE": "M", "SEP": "S", "TPO": "T"}

# Entidades representadas → cadenas usadas y ortólogos humanos candidatos (UniProt, entrada revisada).
ENTRIES = [
    {"asset": "tubulin_ab_4hna", "pdb": "4HNA", "chain": "A", "entidad": "α-tubulina (red del microtúbulo)",
     "humanos": {"TUBA1A": "Q71U36", "TUBA1B": "P68363"},
     "reconstruido": ["colas C-terminales desordenadas (E-hooks): no resueltas, no representadas",
                      "red de 13 protofilamentos: modelo geométrico ajustado por contacto estérico (assets.fit_lattice)"]},
    {"asset": "tubulin_ab_4hna", "pdb": "4HNA", "chain": "B", "entidad": "β-tubulina (red del microtúbulo)",
     "humanos": {"TUBB": "P07437", "TUBB2B": "Q9BVA1", "TUBB3": "Q13509", "TUBB4A": "P04350"},
     "reconstruido": ["colas C-terminales desordenadas (E-hooks): no resueltas, no representadas",
                      "el tejido cerebral contiene varios isotipos de β-tubulina: la secuencia depositada es un modelo"]},
    {"asset": "kinesin_head_4hna", "pdb": "4HNA", "chain": "K", "entidad": "dominio motor de kinesina-1 (KIF5B)",
     "humanos": {"KIF5B": "P33176"},
     "reconstruido": ["conector del cuello (res. 324–337): modelado aparte para animar su acoplamiento",
                      "hélice superenrollada, cola, TRAK y Miro: modelos ilustrativos (sin estructura experimental completa)"]},
    {"asset": "nucleosome_1kx5", "pdb": "1KX5", "chain": "A", "entidad": "histona H3",
     "humanos": {"H3.1 (H3C1)": "P68431", "H3.3 (H3-3A)": "P84243"},
     "reconstruido": ["colas N-terminales parcialmente resueltas: se muestran solo los residuos con coordenadas"]},
    {"asset": "nucleosome_1kx5", "pdb": "1KX5", "chain": "B", "entidad": "histona H4",
     "humanos": {"H4": "P62805"}, "reconstruido": ["cola N-terminal parcialmente resuelta"]},
    {"asset": "nucleosome_1kx5", "pdb": "1KX5", "chain": "C", "entidad": "histona H2A",
     "humanos": {"H2A tipo 1 (H2AC…)": "P0C0S8", "H2A tipo 1-B/E": "P04908"}, "reconstruido": ["colas parcialmente resueltas"]},
    {"asset": "nucleosome_1kx5", "pdb": "1KX5", "chain": "D", "entidad": "histona H2B",
     "humanos": {"H2B tipo 1-C/E/F/G/I": "P62807", "H2B tipo 1-J": "P06899"}, "reconstruido": ["colas parcialmente resueltas"]},
]
DNA_NOTE = {"asset": "nucleosome_1kx5", "pdb": "1KX5", "chains": "I, J",
            "entidad": "ADN nucleosómico (147 pb)",
            "nota": "secuencia palindrómica derivada del α-satélite humano (registro SOURCE: HOMO SAPIENS, sintetizada); "
                    "el ADN conector entre nucleosomas es un modelo (studio/molecular/chromatin.py), no una estructura experimental"}


def uniprot(acc):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{acc}.fasta"
    if not f.exists():
        url = f"https://rest.uniprot.org/uniprotkb/{acc}.fasta"
        tmp = f.with_suffix(".part"); urllib.request.urlretrieve(url, tmp); tmp.replace(f)
        (CACHE / f"{acc}.fetch.json").write_text(json.dumps({"url": url, "fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}))
    lines = f.read_text().splitlines()
    return lines[0], "".join(lines[1:])


def pdb_chain(path, chain):
    """→ (organismo, secuencia SEQRES, nº de residuos con Cα)."""
    txt = Path(path).read_text(errors="replace").splitlines()
    seq, ca = [], set()
    mol_of, org_of, cur_mol, src_mol = {}, {}, None, None
    for ln in txt:
        if ln.startswith("COMPND") and "MOL_ID:" in ln:
            cur_mol = ln.split("MOL_ID:")[1].strip(" ;")
        elif ln.startswith("COMPND") and "CHAIN:" in ln:
            for c in ln.split("CHAIN:")[1].replace(";", "").split(","):
                mol_of[c.strip()] = cur_mol
        elif ln.startswith("SOURCE") and "MOL_ID:" in ln:
            src_mol = ln.split("MOL_ID:")[1].strip(" ;")
        elif ln.startswith("SOURCE") and "ORGANISM_SCIENTIFIC:" in ln:
            org_of[src_mol] = ln.split("ORGANISM_SCIENTIFIC:")[1].strip(" ;").capitalize()
        elif ln.startswith("SEQRES") and ln[11] == chain:
            seq += [AA3.get(r, "X") for r in ln[19:].split()]
        elif ln.startswith("ATOM") and ln[21] == chain and ln[12:16].strip() == "CA":
            ca.add(ln[22:27])
    return org_of.get(mol_of.get(chain)), "".join(seq), len(ca)


def local_identity(a, b, match=2, mis=-1, gap=-3):
    """Smith–Waterman (lineal) → (identidad sobre las columnas alineadas, columnas, cobertura de a)."""
    n, m = len(a), len(b)
    H = [[0] * (m + 1) for _ in range(n + 1)]; best, bi, bj = 0, 0, 0
    for i in range(1, n + 1):
        ai, Hi, Hp = a[i - 1], H[i], H[i - 1]
        for j in range(1, m + 1):
            v = max(0, Hp[j - 1] + (match if ai == b[j - 1] else mis), Hp[j] + gap, Hi[j - 1] + gap)
            Hi[j] = v
            if v > best:
                best, bi, bj = v, i, j
    i, j, same, cols, used_a = bi, bj, 0, 0, 0
    while i > 0 and j > 0 and H[i][j] > 0:
        if H[i][j] == H[i - 1][j - 1] + (match if a[i - 1] == b[j - 1] else mis):
            same += a[i - 1] == b[j - 1]; i -= 1; j -= 1; used_a += 1
        elif H[i][j] == H[i - 1][j] + gap:
            i -= 1; used_a += 1
        else:
            j -= 1
        cols += 1
    return same / max(cols, 1), cols, used_a / max(n, 1)


def run():
    out = {"fecha": time.strftime("%Y-%m-%d"), "metodo": "SEQRES del PDB vs. UniProt humano (entrada revisada); alineamiento "
           "local Smith–Waterman propio (+2/−1/−3); identidad = idénticos / columnas alineadas", "cadenas": [], "adn": DNA_NOTE}
    for e in ENTRIES:
        f = P.fetch(e["pdb"]); org, seq, nca = pdb_chain(f, e["chain"])
        best = None
        for gene, acc in e["humanos"].items():
            hdr, hs = uniprot(acc); ident, cols, cov = local_identity(seq, hs)
            r = {"gen": gene, "uniprot": acc, "identidad_pct": round(100 * ident, 1), "columnas": cols,
                 "cobertura_pdb_pct": round(100 * cov, 1), "longitud_humana": len(hs)}
            if best is None or r["identidad_pct"] > best["identidad_pct"]:
                best = r
            e.setdefault("_todos", []).append(r)
        hd = P.header(f)
        out["cadenas"].append({"asset": e["asset"], "pdb": e["pdb"], "cadena": e["chain"], "entidad": e["entidad"],
                               "organismo_estructura": org, "metodo": hd["method"], "resolucion_A": hd["resolution_A"],
                               "residuos_seqres": len(seq), "residuos_resueltos": nca,
                               "ortologo_humano": best, "comparados": e.pop("_todos"),
                               "humana": (org or "").lower().startswith("homo sapiens"),
                               "reconstruido_o_simplificado": e["reconstruido"]})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    return out


if __name__ == "__main__":
    r = run()
    for c in r["cadenas"]:
        b = c["ortologo_humano"]
        print(f"{c['pdb']}:{c['cadena']} {c['entidad']:<40} {c['organismo_estructura']:<16} res {c['residuos_resueltos']}/{c['residuos_seqres']}"
              f"  → {b['gen']} {b['uniprot']} {b['identidad_pct']} % ({b['columnas']} col.)")
