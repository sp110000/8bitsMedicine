"""Fase A.6 · planes de las tres pruebas cinematográficas (8–12 s, 9:16, 24 fps, sin audio).

    python3 scripts/fase_a6_planes.py            → plans/cine3d_fase_a/fase_a6_prueba0{1,2,3}.json

Look `atlas_cine` (base HD-2D, 270×480 → ×4 = 1080×1920). Cada plano es UNA toma continua: la luz, las transparencias,
el corte y el revelado se animan con `animate` / `cut.offset`, no con una sucesión de diagramas.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

BASE = {"engine": "cine3d", "look": "atlas_cine", "size": [270, 480], "upscale": 4, "fps": 24, "subtitles": False}
# Identidad comercial suspendida (dic. 2026): máster limpio por defecto (studio/brand/brand.json); la zona de identidad
# queda reservada para componer una identidad futura sin repetir el render.
MAMSEN = ["Mamsen LS et al. Int J Dev Biol 2012;56:771-778"]


def prueba01():
    """El embrión que respira: oscuridad → revelado por la luz de contorno y luego la clave → aproximación lenta
    a la prominencia cardíaca, donde se ve el latido (ventana cardíaca: convención)."""
    return dict(BASE, title="Cinematic Atlas A6 prueba01 embrion", scenes={
        "emb": {"entities": [{"id": "e", "type": "embryo_cs16",
                              "params": {"version": "1.2", "heartbeat": True, "heart_window": True, "bpm": 150}}],
                "detail": 0.0}},
        shots=[{
            "id": "p01", "scene": "emb", "dur": 11.0, "type": "plano_general",
            "intent": "Revelar el embrión desde la oscuridad (forma global y curvatura en C) y llevar la mirada hacia la "
                      "prominencia cardíaca, donde el latido es el único movimiento biológico representado.",
            "camera": {"move": "dolly", "ease": "suave", "target": [-1.0, 3.0, 2.0],
                       "dist": [112, 104, 94, 82, 72, 65, 62], "yaw": [18, 14, 8, 0, -8, -14, -18],
                       "pitch": [10, 9, 7, 5, 4, 3, 3], "fov": 40},
            "animate": {"ease": "lineal", "key_i": [0.0, 0.05, 0.35, 0.8, 1.0, 1.0, 1.0, 1.0],
                        "fill_i": [0.0, 0.1, 0.5, 1.0, 1.0, 1.0, 1.0, 1.0],
                        "ambient": [0.0, 0.12, 0.5, 1.0, 1.0, 1.0, 1.0, 1.0],
                        "rim_i": [0.15, 1.2, 1.3, 1.1, 1.0, 1.0, 1.0, 1.0]},
            "labels": [{"text": "Prominencia cardíaca", "anchor": "e.heart", "t": [0.74, 1.0]}],
            "caption": "CS16 v1.2 (candidato) · latido ≈150 lpm: frecuencia 1A; amplitud y secuencia, convención (4)",
            "time_note": "tiempo real"}])


def prueba02():
    """C-1: una célula viva. Ciclo migratorio pedagógico sobre tejido con mesénquima vecino y matriz extracelular."""
    pos = [-5.0, 1.9, 0.0]
    vec = [[-26, -0.6, -9, 2.8], [15, -0.4, -12, 2.6], [27, -0.8, 5, 2.8], [-20, -0.6, 11, 2.5], [6, -0.9, -22, 2.6],
           [34, -0.5, -6, 2.5], [-36, -0.8, 2, 2.7], [-8, -0.7, -16, 2.6]]
    return dict(BASE, title="Cinematic Atlas A6 prueba02 C1 migracion", scenes={
        "tej": {"entities": [{"id": "b", "type": "tissue_block", "params": {"extent": [170, 130]}},
                             {"id": "f", "type": "ecm_fibers", "params": {"lo": [-50, -3, -40], "hi": [50, 7, -14], "n": 16, "seed": 4}},
                             {"id": "m", "type": "cell_population", "params": {"group": "mesen", "kind": "mesen", "max": 8}},
                             {"id": "c", "type": "cell_population",
                              "params": {"group": "c1", "kind": "pgc_c1_v2", "max": 1, "material": "pgc_peach_membrane"}}],
                "detail": 0.3, "fog": 0.004, "render": {"layers": 1, "trans": {"pgc_peach_membrane": 0.0}}}},
        shots=[{
            "id": "p02", "scene": "tej", "dur": 11.0, "type": "plano_medio",
            "intent": "Mostrar la migración como un cambio de forma ordenado (polarización, protrusión, avance del cuerpo, "
                      "retracción posterior) y no como una esfera rígida que se desliza.",
            "camera": {"move": "travelling", "ease": "suave", "target": [0.0, 0.0, 0.0], "dist": [80, 76],
                       "yaw": [22, 12], "pitch": [36, 32], "fov": 38},
            "mechanism": {"type": "c1_migracion", "params": {"pos": pos, "dir": [1, 0, 0], "r": 6.0, "contacto": 1.0,
                                                             "fases": [1.5, 3.5, 6.0, 8.5, 10.5], "vecinas": vec}},
            "evidence": {"register": "4", "domain": "embrionario", "refs": MAMSEN},
            "labels": [{"text": "C-1", "anchor": {"follow": "c1", "offset": [-2, 6.5, 0]}, "t": [0.02, 0.3]},
                       {"text": "Protrusión frontal", "anchor": {"follow": "c1", "offset": [10, 6, 0]}, "t": [0.36, 0.58]},
                       {"text": "Retracción posterior", "anchor": {"follow": "c1", "offset": [-10, 1, 0]}, "t": [0.8, 1.0]}],
            "caption": "Reconstrucción pedagógica: no existe registro dinámico de la migración de CGP humanas",
            "time_note": "tiempo comprimido"}])


def prueba03():
    """Viaje al interior de C-1: superficie → corte que avanza → núcleo → nucléolo."""
    c = [-2.0, 1.9, 0.0]
    K = 8  # claves equiespaciadas (0, 1.71, 3.43, 5.14, 6.86, 8.57, 10.29, 12 s)
    return dict(BASE, title="Cinematic Atlas A6 prueba03 interior C1", scenes={
        "int": {"entities": [{"id": "b", "type": "tissue_block", "params": {"extent": [170, 130]}},
                             {"id": "m", "type": "cell_population", "params": {"group": "mesen", "kind": "mesen", "max": 8}},
                             {"id": "c", "type": "cell_population", "params": {"group": "c1", "kind": "pgc_c1_v2", "max": 1, "material": "pgc_peach_membrane"}}],
                "detail": 0.3, "fog": 0.004,
                "render": {"layers": 3, "trans": {"pgc_peach_membrane": 0.0, "pgc_peach_nucleus": 0.0},
                           "inner": {"pgc_peach_membrane": "c1_citoplasma"}, "band": 0.14,
                           "envelope": "c1_envoltura", "cut_ao": 0.22, "cut_l": 0.9, "focus": "c1_nucleolo",
                           "ghost": 1.0, "dim": 1.0, "lift": 0.0}}},
        shots=[{
            "id": "p03", "scene": "int", "dur": 12.0, "type": "primer_plano",
            "intent": "Una sola exploración continua: la misma célula, en la misma posición, se vuelve legible capa a capa.",
            "camera": {"move": "dolly", "ease": "lineal", "target": [-2.4, 2.3, 0.0],
                       "dist": [38, 37, 35, 33, 31, 28, 24, 21], "yaw": [32, 28, 24, 20, 17, 14, 12, 10],
                       "pitch": [14, 14, 13, 13, 12, 12, 11, 11], "fov": 40},
            "mechanism": {"type": "celula_c1", "params": {"estado": "reposo", "pos": c, "dir": [1, 0, 0.2], "r": 6, "contacto": 1.0}},
            "evidence": {"register": "1A", "domain": "embrionario", "refs": MAMSEN},
            "animate": {"ease": "lineal",
                        "ghost": [1, 1, 1, 1, 1, 1, 0.5, 0.18], "dim": [1, 1, 1, 1, 1, 1, 0.7, 0.45],
                        "lift": [0, 0, 0, 0, 0, 0, 0.06, 0.12]},
            "cut": {"normal": [0, 0, 1], "w": 0.89, "ease": "lineal", "offset": [9, 9, 6.5, 4.0, 2.0, 0.6, 0, 0],
                    "sphere": {"center": {"follow": "c1", "offset": [0, 1.6, 0]}, "r": 6.6}},
            "labels": [{"text": "Membrana plasmática", "anchor": [-2.0, 7.6, 1.5], "t": [0.06, 0.3]},
                       {"text": "Citoplasma", "anchor": [-6.0, 5.0, 3.2], "t": [0.32, 0.48]},
                       {"text": "Núcleo", "anchor": [-3.0, 2.6, 3.0], "t": [0.5, 0.68]},
                       {"text": "Envoltura nuclear", "anchor": [-5.6, 3.0, 1.0], "t": [0.7, 0.84]},
                       {"text": "Nucléolo", "anchor": [-2.4, 2.4, 0.9], "t": [0.84, 1.0]}],
            "caption": "Corte y revelado selectivo: convenciones pedagógicas, no propiedades ópticas de la célula",
            "time_note": "convención de visualización"}])


if __name__ == "__main__":
    from studio.cine3d.director import validate
    out = ROOT / "plans" / "cine3d_fase_a"
    for i, fn in enumerate((prueba01, prueba02, prueba03), 1):
        P = fn(); _, rep = validate(P)
        (out / f"fase_a6_prueba0{i}.json").write_text(json.dumps(P, indent=1, ensure_ascii=False))
        print(f"prueba0{i}", rep["duration"], "s", "faltan:", rep["missing_capabilities"])
