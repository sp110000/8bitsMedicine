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


ENV2 = dict(ENV, bg=[0.06, 0.035, 0.042], sky_top=[0.17, 0.12, 0.13], sky_bot=[0.045, 0.026, 0.03], fog_rgb=[0.42, 0.26, 0.27],
            rim_rgb=[1.1, 0.8, 0.85], fill_rgb=[0.26, 0.2, 0.26], omega=1.4,
            gel={"density": 0.012, "contrast": 1.2, "scale": 0.14, "ceil": 0.0, "n": 10, "max": 50.0, "rgb": [0.5, 0.3, 0.3]},
            cell_vol={"n": 26, "gain": 2.5, "memb": 0.28, "amb": 0.5, "ls": 0.06, "frp": 2.5, "shx": 0.4},
            # luz difusa del tejido: penumbras amplias (el gel dispersa la luz) y la sombra de las vecinas sólo atenúa
            # en parte el interior translúcido de la CGP (antes dejaba «manchas» oscuras de borde duro). shadow_step:
            # paso de sombra denso cerca → sin bandas de penumbra («vetas»); comprobado con variantes del fotograma 0
            shadow_k=6.0, shadow_step=0.1)


def organica():
    """Escena orgánica v2 (decisión del director, 16-12-2026): la cámara se acerca por el gel intersticial al frente
    de la CGP; foco que sigue al objetivo. Misma semilla y trayectoria de la CGP que T3D-A (comparación antes/después)."""
    from studio.worlds.tissue_organic import TissueOrganicWorld
    w = TissueOrganicWorld(**PARAMS)
    keys = [{"t": 0.0, "eye": [-22, 5, 18], "target": [2, 0, 0], "fov": 48},
            {"t": 3.0, "eye": [-10, 4.5, 15], "target": [3, 0, 0], "fov": 44},
            {"t": 6.0, "eye": [2, 5, 12], "target": [6, 0, 0], "fov": 38},
            {"t": 8.0, "eye": [8, 4, 9.5], "target": [8.5, 0, 0], "fov": 34}]
    spec = dict(BASE, id="T3D-A2", title="Escena orgánica v2: CGP migrando en el mesénquima del intestino posterior (célula y matriz v2)",
                world={"type": "hindgut_tissue_v2", "params": dict(PARAMS)}, duration=8.0, env=ENV2, ss=1,
                grade={"exposure": 1.05, "saturation": 1.0, "contrast": 1.12},
                camera={"up": [0, 1, 0], "follow": "cgp", "keys": keys},
                lens={"focal_mm": 50, "fstop": 2.8, "subject_mm": 2000, "focus_on": "target"},
                material_override={"pgc_peach": {"roughness": 0.5, "specular": 0.4}, "mesen_cell": {"roughness": 0.72, "specular": 0.22}},
                transparency={"ecm": 0.0, "ecm_hidratada": 0.0, "basement_membrane": 0.35})
    spec["notes"] = dict(BASE["notes"], limits="Ver CLASSIFICATION del mundo hindgut_tissue_v2: escalas exageradas, contraste "
                         "óptico realzado (célula y gel) y tiempo acelerado declarados.")
    spec["labels"] = [{"anchor": "cgp", "text": "CGP (color convencional)", "t": [0.4, 3.2]},
                      {"anchor": "matriz_extracelular", "text": "matriz hidratada (contraste realzado)", "t": [1.4, 4.4]},
                      {"anchor": "nucleo", "text": "núcleo con nucléolos", "t": [3.6, 6.0]},
                      {"anchor": "filopodio", "text": "filopodios (modelo animal)", "t": [5.6, 7.9]}]
    spec["captions"] = [{"text": "Escena orgánica v2 · intestino posterior, 4–5 semanas", "t": [0, 8], "pos": [0.06, 0.035], "size": 0.022},
                        {"text": "Tiempo acelerado aprox. 150× · contraste óptico realzado", "t": [0, 8], "pos": [0.06, 0.915], "size": 0.02},
                        {"text": "Prolongaciones y ampollas: modelos animales (hipótesis en humanos)", "t": [0, 8], "pos": [0.06, 0.945], "size": 0.02}]
    path = []
    for t in np.linspace(0, 8, 9):
        st = w.state(t); eye = w.anchors(st)["cgp"] + _interp_keys(keys, t, "eye"); path.append([round(float(x), 2) for x in eye])
    # corredor de visión: una célula mesenquimatosa abrazaba la cara de la CGP que mira a la cámara (contacto estrecho,
    # plausible) y tapaba a la protagonista en los primeros 4 s. Se despeja la línea de visión de t ≈ 2 s hasta 8,5 µm
    # del centro de la CGP (mismo mecanismo declarado que el camino de cámara; las fibras sólo se apartan 2 µm del eje).
    st = w.state(2.0); c = w.anchors(st)["cgp"]; e = c + _interp_keys(keys, 2.0, "eye")
    v = c + (e - c) / np.linalg.norm(e - c) * 8.5
    spec["world"]["params"]["clear_path"] = [[round(float(x), 2) for x in v]] + path
    spec["world"]["params"]["clear_r"] = 4.5
    spec["world"]["params"]["medium"] = {"cyto": [0.1, 0.88, 0.62, 0.46]}   # citoplasma algo más denso: el núcleo se insinúa
    return spec


# Paleta v3 (petición del director, 17-12-2026): menos saturada y menos dependiente del rojo/marrón. Medio frío y
# neutro (gris azulado), células en tonos marfil/rosa grisáceo, CGP con su durazno de identidad desaturado. Todos los
# colores son convención declarada (a escala µm las células son casi transparentes e incoloras).
ENV3 = dict(ENV2, bg=[0.030, 0.040, 0.050], sky_top=[0.15, 0.18, 0.20], sky_bot=[0.030, 0.036, 0.042],
            fog_rgb=[0.22, 0.27, 0.30], sun_rgb=[3.7, 3.5, 3.2], fill_rgb=[0.20, 0.24, 0.29], rim_rgb=[0.70, 0.85, 1.0],
            gel=dict(ENV2["gel"], rgb=[0.34, 0.40, 0.44]), shadow_k=5.0, shadow_step=0.06)
MAT3 = {"pgc_peach": {"albedo": "#e6c3a6", "sss_color": "#f2c2a0", "roughness": 0.5, "specular": 0.4},
        "mesen_cell": {"albedo": "#d6c6c2", "sss_color": "#ebc3b8", "roughness": 0.66, "specular": 0.26},
        "ecm_hidratada": {"albedo": "#9ea6aa", "sss_color": "#d6dde0", "roughness": 0.45, "specular": 0.25},
        "epithelium": {"albedo": "#cdb3b0", "sss_color": "#e9bfb5"},
        "basement_membrane": {"albedo": "#e2e0da"}}
MEDIUM3 = {"cyto": [0.1, 0.90, 0.80, 0.70], "nuc": [0.9, 0.46, 0.38, 0.42], "nucleolus": [3.0, 0.36, 0.26, 0.30]}


def organica_v3():
    """Escena orgánica v3: misma CGP, trayectoria y cámara que A2, con paleta v3, filopodios de punta roma y render
    interno a 0,5 (internal_scale; medido: 3,5× más rápido, SSIM 0,95)."""
    s = organica()
    s.update(id="T3D-A3", title="Escena orgánica v3: paleta cinematográfica neutra, render interno adaptativo",
             env=ENV3, material_override=MAT3, internal_scale=0.5)
    s["world"]["params"].update(medium=MEDIUM3, fiber_thickness=0.6, mv_density=0.18, mv_r=0.04, mv_len=[0.08, 0.24])
    # fibras más finas (fibrillas de 30–100 nm agrupadas en haces finos, no cables) y microvellos cortos y escasos
    s["grade"] = {"exposure": 1.08, "saturation": 0.92, "contrast": 1.1}
    return s


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "A_migracion.shot.json").write_text(json.dumps(anim(), ensure_ascii=False, indent=1))
    (OUT / "A2_organica.shot.json").write_text(json.dumps(organica(), ensure_ascii=False, indent=1))
    (OUT / "A3_organica.shot.json").write_text(json.dumps(organica_v3(), ensure_ascii=False, indent=1))
    for n, s in views():
        (OUT / f"{n}.shot.json").write_text(json.dumps(s, ensure_ascii=False, indent=1))
    print(sorted(p.name for p in OUT.glob("*.json")))
