"""Mundo «hindgut_tissue_v2»: el microambiente del intestino posterior con CÉLULA ORGÁNICA v2 y MATRIZ en red.
Conserva intacto «hindgut_tissue» (v1) para compatibilidad y comparativas antes/después con la misma cámara.

Cambios respecto a v1 (fundamentos en docs/v11/ESTANDAR_VISUAL_BYSP.md):
  · CGP: lobulación amebiana que fluye, seudópodo anterior y lamela (segmentos), FILOPODIOS que se extienden y
    retraen desde el frente, AMPOLLAS que brotan y se reabsorben, MICROVELLOSIDADES con nivel de detalle, e interior
    VOLUMÉTRICO (núcleo grande con nucléolos prominentes, glucógeno, gotas lipídicas, mitocondrias) visto a través de
    un citoplasma translúcido (contraste realzado, declarado);
  · matriz: RED conectada y ramificada de haces (80–190 nm mostrados) y filamentos finos con nivel de detalle,
    horneada en textura 3D (studio/render/ecm_bake.py), más densa junto a las células, bajo la membrana basal y en los
    contactos de la CGP (fibronectina en los contactos de sus prolongaciones);
  · contacto estrecho con las células somáticas (envolvente ajustada: Fujimoto 1977).
"""
from __future__ import annotations

import math

import numpy as np

from .tissue_micro import AMP, HALF, PGC_R, Y0, TissueMicroWorld, _M  # noqa: F401

SEG_REAR, SEG_FRONT, SEG_RUFFLE, ENV_BODY, ENV_FRONT, SEG_NUC = 0, 1, 2, 3, 4, 5
FILO = (6, 7, 8, 9)
BLEB = (10, 11)
ENV_FILO = (12, 13)
ENV_PAD = 0.45                                          # holgura de la envolvente de contacto sobre el soma (µm)

CLASSIFICATION = {
    "geometry": "célula orgánica v2 y matriz en red (tamaños del orden real: CGP ≈ 13 µm, núcleo ≈ 8 µm)",
    "motion": "ilustrativo: protrusión–tracción, filopodios y ampollas (ratón y pollo; en humanos por homología)",
    "exaggerated": ["membrana basal ≈ 5× más gruesa", "filamentos finos de matriz ≈ 2–3× más gruesos (resolución)",
                    "contraste óptico interior realzado (Δn real ≈ 0,01–0,04)", "tiempo acelerado ≈ 100–200×"],
    "conventions": ["CGP en color melocotón (convención BySP)", "complejo de unión apical en violeta (convención)"],
    "omitted": ["moléculas individuales y glicocáliz (escala nm)", "vasos del plexo vitelino"],
    "human_evidence": "forma irregular con seudópodos y núcleo grande con nucléolos (ME humana: Fujimoto 1977)",
    "sources": ["Fujimoto T, Miyayama Y, Fuyuta M 1977, Anat Rec 188:315", "Gomperts M et al. 1994, Development 120:135",
                "Lansky Z et al. 2019, J Struct Biol X 1:100002", "García-Castro MI et al. 1997, J Cell Biol 138:471",
                "Toole BP 2001, Semin Cell Dev Biol 12:79", "Mamsen LS et al. 2012, Int J Dev Biol 56:771"],
}


class TissueOrganicWorld(TissueMicroWorld):
    def scene(self):
        root = super().scene()
        epi, bm, mes, _pgc, _nuc = root["children"]
        env = [ENV_BODY, ENV_FRONT, *ENV_FILO]
        mes.update(push=env, push_r=3.0, env_gap=0.3)
        mes["fiber"] = {"kind": "mesh", "dir": list(self.p["fiber_dir"]), "density": float(self.p.get("mesh_density", 0.32)),
                        "anisotropy": 1.3, "contact": 1.2, "seed": float(self.p["seed"]) + 9, "warp": 1.2, "mat": "ecm_hidratada",
                        "anchor": ENV_PAD - 0.05,           # las fibrillas llegan a la membrana real (no a la envolvente)
                        "preset": str(self.p.get("mesh_preset", "haces_ralos")),
                        "thickness": float(self.p.get("fiber_thickness", 1.0)),   # v3: 0,6 → fibrillas, no cables
                        "box": [0, -22, 0, 55, 22, 40]}
        cell = {"prim": "organic_cell", "segs": [SEG_REAR, SEG_FRONT, SEG_RUFFLE], "k": 2.6, "filo": list(FILO),
                "blebs": list(BLEB), "nuc": SEG_NUC, "mat": "pgc_peach", "lobe": 0.55, "seed": float(self.p["seed"]) + 2,
                "mv": {"spacing": 0.55, "density": float(self.p.get("mv_density", 0.3)), "r": float(self.p.get("mv_r", 0.05)),
                       "len": list(self.p.get("mv_len", [0.12, 0.42]))},
                "medium": dict(self.p.get("medium") or {})}     # σ_t/albedo por compartimento (cell_glsl.MEDIUM; validado)
        return {"op": "union", "children": [epi, bm, mes, cell]}

    def state(self, t):
        st = super().state(t)
        c, D, S, N = st["c"], self.D, self.S, self.N
        ph = t * 2 * math.pi / 3.0; ext = st["ext"]
        a, ra, b, rb = st["front"]
        filo = []
        for j in range(4):                                  # filopodios del frente: extensión y retracción desfasadas
            ang = (j - 1.5) * 0.55 + 0.15 * math.sin(ph * 0.6 + j)
            el = 0.35 * math.sin(j * 2.1 + 0.4)
            d = D * math.cos(ang) + S * math.sin(ang) + N * el; d /= np.linalg.norm(d)
            base = b + d * (rb * 0.6)
            L = 1.2 + 2.6 * (0.5 + 0.5 * math.sin(ph * 0.8 + j * 1.7))
            filo.append((base, 0.15, base + d * L, 0.11))   # casi cilíndricos, punta roma (no espinas): filopodios ≈ 0,1–0,3 µm de diámetro
        blebs = []
        for j in range(2):                                  # ampollas: expansión rápida, retracción lenta (ciclo ≈ 4 s)
            u = (t / 4.0 + j * 0.5) % 1.0
            r = 1.15 * (math.sin(u / 0.3 * math.pi / 2) if u < 0.3 else max(0.0, 1.0 - (u - 0.3) / 0.6))
            d = -D * 0.35 + (S if j == 0 else -S) * 0.8 + N * (0.45 if j == 0 else -0.25); d /= np.linalg.norm(d)
            blebs.append((c + d * (PGC_R * 0.86), r))
        st.update(filo=filo, blebs=blebs, nuc_r=3.9)
        return st

    def anchors(self, st):
        a = super().anchors(st)
        a["nucleo"] = np.asarray(st["nuc"], float)
        a["filopodio"] = np.asarray(st["filo"][1][2], float)              # punta de un filopodio central
        a["ampolla"] = np.asarray(st["blebs"][0][0], float)
        return a

    def apply(self, R, st):
        for slot, key in ((SEG_REAR, "rear"), (SEG_FRONT, "front"), (SEG_RUFFLE, "ruffle")):
            a, ra, b, rb = st[key]; R.set_seg(slot, a, ra, b, rb)
        a, ra, b, rb = st["rear"]; R.set_seg(ENV_BODY, a, ra + ENV_PAD, b, rb + ENV_PAD)        # envolvente ajustada (contacto estrecho)
        a, ra, b, rb = st["front"]; R.set_seg(ENV_FRONT, a, ra + ENV_PAD, b, rb + ENV_PAD)
        R.set_seg(SEG_NUC, st["nuc"], st["nuc_r"], st["nuc"] + self.D * 0.1, 0.0)
        for j, (a, ra, b, rb) in enumerate(st["filo"]):
            R.set_seg(FILO[j], a, ra, b, rb)
        for j in range(2):                                  # los dos filopodios centrales también apartan a las vecinas
            a, ra, b, rb = st["filo"][j + 1]; R.set_seg(ENV_FILO[j], a, ra + 0.25, b, rb + 0.25)
        for j, (cc, r) in enumerate(st["blebs"]):
            R.set_seg(BLEB[j], cc, r, cc, r)
