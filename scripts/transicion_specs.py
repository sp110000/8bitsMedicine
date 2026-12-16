"""Prueba de continuidad multiescala (decisión del director, 16-12-2026): tejido → espacio intercelular → membrana →
interior celular → núcleo → cromatina → ADN. Cada tramo es un plano 3D con su propio mundo y su cámara 3D; los
cambios de representación (nivel de detalle) ocurren en el punto de foco y se rotulan con el campo de visión real.

  T1  hindgut_tissue_v2   la cámara cruza el gel hasta la membrana del frente de avance de la CGP (≈ 30 µm → 4 µm de campo)
  T2  cell_landscape      membrana plasmática → citosol abarrotado → envoltura nuclear (≈ 1 µm → 0,18 µm)
  M4  chromatin_nucleus   fibra de 10 nm → nucleosoma → doble hélice que se despega (≈ 22 nm → 8 nm; ya renderizado)

    python3 scripts/transicion_specs.py   → projects/bysp/transicion/*.shot.json
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from scripts.tejido3d_specs import ENV2  # noqa: E402
from studio.render.shot import _interp_keys  # noqa: E402
from studio.worlds.tissue_organic import TissueOrganicWorld  # noqa: E402

OUT = ROOT / "projects/bysp/transicion"
SIZE = [720, 1280]          # render interno; el montaje escala a 1080×1920 (declarado en medidas.json)


def t1():
    w = TissueOrganicWorld(seed=3); t0 = 4.0
    # cámara relativa a la CGP (follow): el techo del mesénquima está ≈ 1,4 µm bajo la membrana basal (y = 0) y la CGP
    # en y ≈ −15. Plano general con epitelio, membrana basal, mesénquima y CGP → descenso por el gel hasta su membrana.
    keys = [{"t": 0.0, "eye": [-22, 6, 18], "target": [1, 3, 0], "fov": 50},
            {"t": 1.2, "eye": [2, 5, 12], "target": [6, 0, 0], "fov": 44},
            # final: frente de avance de la CGP, dentro de su camino de migración (la membrana queda expuesta; por encima
            # y a los lados la envuelven células mesenquimatosas en contacto estrecho), ≈ 5,6 µm del objetivo
            {"t": 2.5, "eye": [13.09, -2.15, 3.37], "target": [8.1, -0.5, 1.46], "fov": 40}]
    path = []
    for t in np.linspace(0, 2.5, 6):
        st = w.state(t0 + t); path.append([round(float(x), 2) for x in w.anchors(st)["cgp"] + _interp_keys(keys, t, "eye")])
    s = {"id": "TR-1-tejido-membrana", "title": "Transición · tejido → espacio intercelular → membrana de la CGP",
         "profile": "cinematic", "fps": 24, "size": SIZE, "ss": 1, "steps": 220, "far": 220, "prepass": 4, "t0": t0,
         "world": {"type": "hindgut_tissue_v2", "params": {"seed": 3, "clear_path": path, "clear_r": 3.0}},
         "duration": 2.5, "camera": {"up": [0, 1, 0], "follow": "cgp", "keys": keys},
         "lens": {"focal_mm": 50, "fstop": 2.8, "subject_mm": 2000, "focus_on": "target"},
         "env": ENV2, "grade": {"exposure": 1.05, "saturation": 1.0, "contrast": 1.12},
         "material_override": {"pgc_peach": {"roughness": 0.5, "specular": 0.4}, "mesen_cell": {"roughness": 0.72, "specular": 0.22}},
         "transparency": {"ecm": 0.0, "ecm_hidratada": 0.0, "basement_membrane": 0.35},
         "notes": {"science": "CGP en el mesénquima del intestino posterior (4–5 sem). Microvellosidades ≈ 100 nm (pollo, MEB; por homología).",
                   "limits": "Ver CLASSIFICATION de hindgut_tissue_v2: contraste óptico realzado, tiempo acelerado."}}
    s["labels"] = [{"anchor": "cgp", "text": "CGP (color convencional)", "t": [0.2, 1.2], "mat": ["pgc_peach"]},
                   {"anchor": "matriz_extracelular", "text": "espacio intercelular: gel y fibras", "t": [0.5, 1.6]}]
    return s


def t2():
    from studio import worlds
    w = worlds.build("cell_landscape", {"seed": 3}); A = w.anchors(w.state(0))
    ym, yn = float(A["membrana_plasmatica"][1]), float(A["envoltura_nuclear"][1])
    keys = [{"t": 0.0, "eye": [-380, ym - 85, 2300], "target": [-380, ym - 85, -40], "fov": 40},
            {"t": 1.6, "eye": [-250, 0.0, 1450], "target": [-200, -60, -40], "fov": 40},
            {"t": 3.5, "eye": [-20, yn - 30, 420], "target": [0, yn - 70, -40], "fov": 38}]
    s = {"id": "TR-2-membrana-nucleo", "title": "Transición · membrana plasmática → citosol → envoltura nuclear",
         "profile": "cinematic", "fps": 24, "size": SIZE, "ss": 1, "steps": 240, "far": 9000, "prepass": 4,
         "world": {"type": "cell_landscape", "params": {"seed": 3}}, "duration": 3.5,
         "camera": {"up": [0, 1, 0], "keys": keys},
         "lens": {"focal_mm": 60, "fstop": 11, "subject_mm": 3000, "focus_on": "target"},
         "env": {"fog_density": 9e-05, "fog_rgb": [0.03, 0.03, 0.06], "bg": [0.012, 0.012, 0.03], "sun": [-0.45, 0.65, 0.6],
                 "sun_rgb": [3.4, 3.2, 3.0], "sky_top": [0.3, 0.3, 0.36], "sky_bot": [0.1, 0.09, 0.1], "fill_rgb": [0.55, 0.55, 0.65],
                 "rim": [0.3, 0.4, -0.85], "rim_rgb": [0.5, 0.5, 0.6], "cam_clear": 20, "omega": 1.3},
         "grade": {"exposure": 1.15, "saturation": 1.12},
         "notes": {"science": "Convención de paisaje molecular (Goodsell). Tamaños: Milo y Phillips 2015. Tubulina: PDB 4HNA.",
                   "limits": "Región celular genérica e ilustrativa (no una CGP reconstruida); proteínas solubles como arquetipos; "
                             "sección de ≈ 150 nm de grosor."}}
    s["labels"] = [{"anchor": "membrana_plasmatica", "text": "membrana plasmática (bicapa ≈ 5 nm)", "t": [0.1, 1.3]},
                   {"anchor": "citosol", "text": "citosol abarrotado (≈ 20 % de ocupación)", "t": [1.1, 2.5]},
                   {"anchor": "envoltura_nuclear", "text": "envoltura nuclear", "t": [2.4, 3.5]}]
    return s


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for n, s in (("T1_tejido_membrana", t1()), ("T2_membrana_nucleo", t2())):
        (OUT / f"{n}.shot.json").write_text(json.dumps(s, ensure_ascii=False, indent=1))
    print(sorted(p.name for p in OUT.glob("*.json")))
