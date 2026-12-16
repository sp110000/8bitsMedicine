"""Genera los planos de validación del microambiente 3D (directiva 9): prueba animada con cámara dentro del tejido y
tres vistas fijas del mismo instante (evidencia de geometría 3D). El camino de la cámara se vacía de células
(`clear_path`) para que la cámara nunca atraviese tejido; se calcula aquí a partir de las llaves de cámara."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.worlds.tissue_micro import TissueMicroWorld  # noqa: E402
from studio.render.shot import _interp_keys  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "projects/bysp/tejido3d"
ENV = {"sun": [0.25, 0.9, 0.35], "sun_rgb": [4.3, 3.9, 3.5], "fill": [-0.6, -0.2, 0.7], "fill_rgb": [0.40, 0.30, 0.34],
       "rim": [0.3, -0.3, -1.0], "rim_rgb": [0.7, 0.55, 0.6], "sky_top": [0.30, 0.22, 0.22], "sky_bot": [0.10, 0.06, 0.07],
       "fog_rgb": [0.36, 0.22, 0.23], "fog_density": 0.008, "fog_g": 0.5, "bg": [0.24, 0.15, 0.155],
       "bump": 0.05, "bump_freq": 1.3, "shadow_k": 40.0, "shadow_far": 10.0, "shadow_translucent": 0.0}
PARAMS = {"seed": 3}
BASE = {"profile": "cinematic", "fps": 24, "size": [1080, 1920], "ss": 2, "steps": 220, "far": 220, "prepass": 4,
        "env": ENV, "grade": {"exposure": 1.25, "saturation": 0.95, "contrast": 1.08},
        "material_override": {"pgc_peach": {"roughness": 0.62, "specular": 0.28}, "ecm": {"roughness": 0.8}},
        "transparency": {"ecm": 0.0, "basement_membrane": 0.35, "pgc_peach": 0.0},
        "notes": {"science": "Intestino posterior humano ≈ 4–5 semanas: CGP en el mesénquima esplácnico bajo el epitelio "
                             "endodérmico y su membrana basal (Mamsen 2012). Dinámica de migración: modelo de ratón.",
                  "limits": "Ver CLASSIFICATION del mundo hindgut_tissue: escalas exageradas y tiempo acelerado declarados."}}


def anim():
    w = TissueMicroWorld(**PARAMS)
    keys = [{"t": 0.0, "eye": [-26, 6, 26], "target": [2, 1, 0], "fov": 46},
            {"t": 4.0, "eye": [-4, -8, 27], "target": [3, 0, 0], "fov": 44},
            {"t": 8.0, "eye": [19, -3, 20], "target": [2, 2, 0], "fov": 42}]
    spec = dict(BASE, id="T3D-A", title="Validación 3D: CGP migrando en el mesénquima del intestino posterior",
                world={"type": "hindgut_tissue", "params": dict(PARAMS)}, duration=8.0,
                camera={"up": [0, 1, 0], "follow": "cgp", "keys": keys},
                lens={"focal_mm": 50, "fstop": 4.0, "subject_mm": 2000, "focus_on": "cgp"}, ss=1)
    spec["labels"] = [{"anchor": "cgp", "text": "CGP (color convencional)", "t": [0.4, 3.6]},
                      {"anchor": "membrana_basal", "text": "membrana basal (5× más gruesa)", "t": [1.2, 4.6]},
                      {"anchor": "epitelio", "text": "epitelio del intestino posterior", "t": [2.2, 5.4]},
                      {"anchor": "protrusion", "text": "protrusión anterior", "t": [4.8, 7.8]}]
    spec["captions"] = [{"text": "Prueba de validación 3D · intestino posterior, 4–5 semanas", "t": [0, 8], "pos": [0.06, 0.035], "size": 0.022},
                        {"text": "Tiempo acelerado aprox. 150× · grosores exagerados", "t": [0, 8], "pos": [0.06, 0.915], "size": 0.02},
                        {"text": "Locomoción: modelo de ratón (hipótesis en humanos)", "t": [0, 8], "pos": [0.06, 0.945], "size": 0.02}]
    path = []
    for t in np.linspace(0, 8, 9):
        st = w.state(t); eye = w.anchors(st)["cgp"] + _interp_keys(keys, t, "eye"); path.append([round(float(x), 2) for x in eye])
    spec["world"]["params"]["clear_path"] = path
    return spec


def views():
    """Mismo instante (t = 4 s) desde tres puntos de vista: lateral, desde abajo (mesénquima profundo) y cenital oblicua."""
    out = []
    for vid, eye, tgt in (("lateral", [-4, -4, 36], [3, 0, 0]), ("inferior", [8, -34, 14], [0, 2, 0]), ("posterior", [-34, 6, -14], [2, 0, 0])):
        w = TissueMicroWorld(**PARAMS); c = w.anchors(w.state(4.0))["cgp"]
        e = (c + np.asarray(eye, float)).tolist()
        sp = dict(BASE, id=f"T3D-V-{vid}", title=f"Validación 3D: vista {vid}", world={"type": "hindgut_tissue", "params": dict(PARAMS)},
                  duration=1 / 24, t0=4.0, camera={"up": [0, 1, 0], "follow": "cgp", "keys": [{"t": 0, "eye": eye, "target": tgt, "fov": 44}]},
                  lens={"focal_mm": 50, "fstop": 5.6, "subject_mm": 2000, "focus_on": "cgp"})
        sp["world"]["params"]["clear_path"] = [[round(x, 2) for x in e], [round(x, 2) for x in (c + 0.35 * (np.asarray(e) - c)).tolist()]]
        out.append((f"V_{vid}", sp))
    return out


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "A_migracion.shot.json").write_text(json.dumps(anim(), ensure_ascii=False, indent=1))
    for n, s in views():
        (OUT / f"{n}.shot.json").write_text(json.dumps(s, ensure_ascii=False, indent=1))
    print(sorted(p.name for p in OUT.glob("*.json")))
