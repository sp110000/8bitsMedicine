"""Planos de las pruebas piloto de originalidad V7 (EP07 migración · EP08 quimiotaxis · EP13 tumor germinal).

Cada piloto tiene mundo, mecanismo, cámara, iluminación y paleta propios. Rótulos: uno o dos a la vez, anclados a la
entidad (con control de oclusión) y sólo mientras se explica. Escribe projects/bysp/pilotos_v7/<P>/0_<P>.shot.json.
"""
import copy, json, os, sys

import numpy as np

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
from studio.worlds import cap01_pilotos as W  # noqa: E402

BASE = {"profile": "cinematic", "fps": 24, "size": [1080, 1920], "ss": 1, "steps": 220, "far": 260, "prepass": 4}
PIE = [0.07, 0.905]


def cam(fn, dur, paso=1.0):
    return {"up": [0, 1, 0], "keys": [dict(t=round(float(t), 3), **fn(float(t))) for t in np.arange(0, dur + 1e-6, paso)]}


def lerp(a, b, k):
    return (np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k).round(3).tolist()


def tramo(t, a, b):
    return W._suave((t - a) / (b - a))


def p07():
    w = W.MigracionAdhesion(); dur = 22.0
    def f(t):
        x = w._x(t)
        lat_e, lat_t = [x + 4, 3.0, 36], [x + 3, 1.5, 0]           # lateral a ras de la matriz (macro)
        baj_e, baj_t = [x + 12, -9.5, 16], [x + 5, 0.5, 0]            # desde debajo de las fibrillas
        tra_e, tra_t = [x - 22, 15, 22], [x, 1.5, 0]            # tres cuartos posterior: desprendimiento
        k1, k2 = tramo(t, 6.5, 9.0), tramo(t, 13.5, 16.0)
        e = lerp(lerp(lat_e, baj_e, k1), tra_e, k2); g = lerp(lerp(lat_t, baj_t, k1), tra_t, k2)
        return {"eye": e, "target": g, "fov": round(34 + 6 * k2, 2)}
    return dict(BASE, id="V7-P07", title="Piloto EP07 · migración por adhesión", duration=dur,
                world={"type": "migracion_adhesion", "params": {"seed": 7}},
                env={"sun": [0.3, 0.85, 0.4], "sun_rgb": [4.0, 3.5, 2.9], "fill": [-0.6, -0.3, 0.7], "fill_rgb": [0.35, 0.25, 0.22],
                     "rim": [-0.4, -0.2, -1.0], "rim_rgb": [0.9, 0.6, 0.45], "sky_top": [0.28, 0.18, 0.12], "sky_bot": [0.08, 0.05, 0.04],
                     "fog_rgb": [0.3, 0.19, 0.13], "fog_density": 0.012, "fog_g": 0.5, "bg": [0.2, 0.12, 0.08],
                     "bump": 0.04, "bump_freq": 1.6, "shadow_k": 16.0, "shadow_far": 30.0, "shadow_translucent": 0.35},
                grade={"exposure": 1.2, "saturation": 0.95, "contrast": 1.06},
                camera=cam(f, dur), lens={"focal_mm": 85, "fstop": 2.8, "subject_mm": 2000, "focus_on": "cgp"},
                labels=[{"text": "protrusión anterior", "anchor": "frente", "t": [1.0, 5.2]},
                        {"text": "adhesión: integrinas", "anchor": "adhesion", "t": [5.6, 9.6]},
                        {"text": "fibrillas de matriz", "anchor": "matriz_extracelular", "t": [9.8, 13.2]},
                        {"text": "la cola se desprende", "anchor": "cola", "t": [16.2, 20.5]}],
                captions=[{"text": "recreación CGI · tiempo acelerado · integrinas en turquesa (color convencional)",
                           "t": [0.3, 21.7], "pos": PIE, "size": 0.017}],
                notes={"science": W.CLASS_MIGRACION["motion"], "limits": "; ".join(W.CLASS_MIGRACION["exaggerated"]),
                       "guion": "EP07 E3 (narración canónica sin cambios)", "piloto": "V7"})


def p08():
    w = W.QuimiotaxisGradiente(); dur = 22.0
    def f(t):
        c = w._c(t)
        alt_e, alt_t = [-14, 58, 46], [4, 2, 0]                       # cenital: el gradiente como densidad
        mem_e, mem_t = (c + [15, 7, 11]).tolist(), (c + [5, 1, 0]).tolist()   # a ras de la membrana del lado de la fuente
        orb_e, orb_t = (c + [-20, 10, -15]).tolist(), (c + [12, 1, 0]).tolist()  # contraplano: la célula mira a la fuente
        k1, k2 = tramo(t, 5.0, 9.0), tramo(t, 13.0, 17.5)
        return {"eye": lerp(lerp(alt_e, mem_e, k1), orb_e, k2), "target": lerp(lerp(alt_t, mem_t, k1), orb_t, k2),
                "fov": round(52 - 20 * k1 + 10 * k2, 2)}
    return dict(BASE, id="V7-P08", title="Piloto EP08 · quimiotaxis CXCL12–CXCR4", duration=dur,
                world={"type": "quimiotaxis_gradiente", "params": {"seed": 11}},
                env={"sun": [-0.2, 0.95, 0.25], "sun_rgb": [3.2, 3.5, 3.9], "fill": [0.6, 0.3, 0.6], "fill_rgb": [0.25, 0.32, 0.42],
                     "rim": [0.5, 0.1, -0.9], "rim_rgb": [0.95, 0.8, 0.45], "sky_top": [0.1, 0.16, 0.24], "sky_bot": [0.03, 0.05, 0.08],
                     "fog_rgb": [0.09, 0.14, 0.2], "fog_density": 0.006, "fog_g": 0.4, "bg": [0.04, 0.07, 0.1],
                     "bump": 0.03, "bump_freq": 1.2, "shadow_k": 12.0, "shadow_far": 40.0, "shadow_translucent": 0.3},
                grade={"exposure": 1.15, "saturation": 1.0, "contrast": 1.08},
                camera=cam(f, dur), lens={"focal_mm": 50, "fstop": 4.0, "subject_mm": 3000, "focus_on": "cgp"},
                labels=[{"text": "CXCL12: más denso cerca de la fuente", "anchor": "gradiente", "t": [0.8, 5.0]},
                        {"text": "tejido que secreta CXCL12", "anchor": "fuente", "t": [2.2, 5.4]},
                        {"text": "receptor CXCR4 ocupado", "anchor": "receptor", "t": [7.5, 11.8]},
                        {"text": "la célula se polariza hacia la fuente", "anchor": "frente", "t": [14.0, 19.5]}],
                captions=[{"text": "CXCL12 dorado · CXCR4 azul (colores convencionales) · moléculas muy aumentadas",
                           "t": [0.3, 21.7], "pos": PIE, "size": 0.017}],
                notes={"science": W.CLASS_QUIMIO["motion"], "limits": "; ".join(W.CLASS_QUIMIO["exaggerated"]),
                       "guion": "EP08 E1–E3 (narración canónica sin cambios)", "piloto": "V7"})


def p13():
    dur = 24.0; C = W.SURV
    def f(t):
        a_e, a_t = (C + [-8, 10, 66]).tolist(), (C + [-2, 2, 0]).tolist()          # plano general del mesénquima caudal
        b_e, b_t = (C + [44, 20, 50]).tolist(), C.tolist()                         # empuje lateral mientras crece la masa
        c_e, c_t = (C + [5, 5, 60]).tolist(), (C + [0, 0, 0]).tolist()             # frente al plano de corte
        k1, k2 = tramo(t, 6.0, 11.0), tramo(t, 13.0, 16.0)
        e = lerp(lerp(a_e, b_e, k1), c_e, k2)
        return {"eye": e, "target": lerp(lerp(a_t, b_t, k1), c_t, k2), "fov": round(40 - 3 * k2 * tramo(t, 16, 24), 2)}
    return dict(BASE, id="V7-P13", title="Piloto EP13 · tumor germinal (hipótesis)", duration=dur,
                world={"type": "teratoma_seccion", "params": {"seed": 5}},
                env={"sun": [0.1, 0.8, 0.6], "sun_rgb": [3.6, 3.4, 3.5], "fill": [-0.7, 0.1, 0.6], "fill_rgb": [0.42, 0.36, 0.42],
                     "rim": [0.2, 0.4, -0.9], "rim_rgb": [0.6, 0.55, 0.7], "sky_top": [0.3, 0.25, 0.32], "sky_bot": [0.12, 0.08, 0.12],
                     "fog_rgb": [0.32, 0.24, 0.3], "fog_density": 0.007, "fog_g": 0.45, "bg": [0.22, 0.15, 0.2],
                     "bump": 0.05, "bump_freq": 1.0, "shadow_k": 10.0, "shadow_far": 60.0, "shadow_translucent": 0.3},
                grade={"exposure": 1.2, "saturation": 0.9, "contrast": 1.05},
                camera=cam(f, dur), lens={"focal_mm": 50, "fstop": 5.6, "subject_mm": 3000, "focus_on": "masa"},
                labels=[{"text": "CGP extraviadas: apoptosis", "anchor": "apoptosis", "t": [0.8, 5.2]},
                        {"text": "una sobrevive (hipótesis)", "anchor": "cgp", "t": [4.0, 7.6]},
                        {"text": "masa encapsulada", "anchor": "masa", "t": [10.5, 14.5]},
                        {"text": "quistes, cartílago, tejido neural, pigmento", "anchor": "corte", "t": [18.0, 23.5]}],
                captions=[{"text": "HIPÓTESIS de la célula germinal: no demostrada en humanos", "t": [0.3, 23.7], "pos": [0.07, 0.875], "size": 0.019},
                          {"text": "recreación CGI esquemática · tiempo comprimido · colores convencionales", "t": [0.3, 23.7], "pos": PIE, "size": 0.017}],
                notes={"science": W.CLASS_TERATOMA["motion"], "limits": "; ".join(W.CLASS_TERATOMA["exaggerated"]),
                       "guion": "EP13 E1, E3–E4 (narración canónica sin cambios)", "piloto": "V7"})


if __name__ == "__main__":
    for nom, fn in (("P07", p07), ("P08", p08), ("P13", p13)):
        d = f"{R}/projects/bysp/pilotos_v7/{nom}"; os.makedirs(d, exist_ok=True)
        json.dump(fn(), open(f"{d}/0_{nom}.shot.json", "w"), ensure_ascii=False, indent=1)
        print(d)
