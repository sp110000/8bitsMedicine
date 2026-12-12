"""EP00 · Células germinales primordiales (00/15) — Prólogo · plan del animatic/render (guion V4.1.1, storyboard v1.1).

    python3 scripts/ep00_plan.py   → plans/ep00/ep00_prologo.json

Reutiliza escenas y mecanismos existentes (CS16 v1.2, corte del tronco, campo celular con C-1 v2, interior de C-1).
Los recursos que el storyboard marca como inexistentes (❌) se sustituyen por TARJETAS DE PREVISUALIZACIÓN rotuladas
(`placeholder`), nunca por una imagen que aparente ser el recurso. Máster limpio: sin marca, sin subtítulos quemados.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

N = {  # narración palabra por palabra (EP00_V4_1.md), repartida por planos según el storyboard v1.1
    "P01": "Cinco semanas y media después de la fecundación. El embrión mide alrededor de un centímetro.",
    "P02": "Sus brazos son pequeñas paletas, y sus gónadas todavía no muestran si serán ovarios o testículos.",
    "P03": "Sin embargo, junto a la pared dorsal de su cuerpo, un pequeño grupo de células está terminando un viaje que comenzó semanas atrás.",
    "P04": "Son las células germinales primordiales: las únicas que, algún día, podrán formar óvulos o espermatozoides. "
           "Todo lo que este embrión transmita a la siguiente generación pasará por ellas.",
    "P05a": "Nacen lejos del lugar donde vivirán. Adquieren su identidad muy temprano, en una etapa que casi nunca ha podido observarse en un embrión humano.",
    "P05b": "Atraviesan el cuerpo en formación; en los modelos animales, orientadas por señales químicas.",
    "P05c": "Y, mientras avanzan, borran casi toda la memoria química de su ADN.",
    "P06a": "Esta historia se reconstruye con piezas de distinto valor: embriones humanos donados para la investigación,",
    "P06b": "células humanas cultivadas en el laboratorio",
    "P06c": "y experimentos en otras especies. En este documental diremos siempre de dónde procede cada dato.",
    "P06d": "Y diremos también lo que todavía no sabemos.",
    "P07": "Porque, cuando el viaje falla, algunas de estas células podrían estar en el origen de tumores poco frecuentes.",
    "P08": "Para entender por qué, empecemos por la pregunta más básica: ¿qué hace diferente a una célula germinal?",
}
MAMSEN = ["Mamsen LS et al. Int J Dev Biol 2012;56:771-778"]
EMB = {"version": "1.2", "heartbeat": True, "bpm": 150, "beat_rise": 0.32, "prominence_beat": 0.035}
L = "movil"
# CGP como MARCADORES (tamaño ampliado: convención de lectura; t_on en segundos) a lo largo de las crestas gonadales del corte del tronco
CRESTA = [[9.95, -5.75, 1.39], [9.85, -5.6, -1.39], [10.2, -6.0, 1.2], [10.05, -5.9, -1.25], [9.7, -5.45, 1.5]]
VEC = [[-26, -0.6, -9, 2.8], [15, -0.4, -12, 2.6], [27, -0.8, 5, 2.8], [-20, -0.6, 11, 2.5], [6, -0.9, -22, 2.6],
       [34, -0.5, -6, 2.5], [-36, -0.8, 2, 2.7], [-8, -0.7, -16, 2.6]]


def plan():
    scenes = {
        "emb": {"entities": [{"id": "e", "type": "embryo_cs16", "params": EMB}], "detail": 0.0},
        "corte": {"entities": [{"id": "e", "type": "embryo_cs16", "params": EMB},
                               {"id": "g", "type": "cell_population",
                                "params": {"group": "pgc", "kind": "pgc", "max": 6, "material": "pgc_peach", "material2": "pgc_peach_nucleus"}}],
                  "detail": 0.0},
        "campo": {"entities": [{"id": "b", "type": "tissue_block", "params": {"extent": [170, 130]}},
                               {"id": "f", "type": "ecm_fibers", "params": {"lo": [-50, -3, -40], "hi": [50, 7, -14], "n": 16, "seed": 4}},
                               {"id": "m", "type": "cell_population", "params": {"group": "mesen", "kind": "mesen", "max": 8}},
                               {"id": "c", "type": "cell_population",
                                "params": {"group": "c1", "kind": "pgc_c1_v2", "max": 1, "material": "pgc_peach_membrane"}}],
                  "detail": 0.3, "fog": 0.004, "render": {"layers": 1, "trans": {"pgc_peach_membrane": 0.0}}},
        "nucleo": {"entities": [{"id": "b", "type": "tissue_block", "params": {"extent": [170, 130]}},
                                {"id": "c", "type": "cell_population",
                                 "params": {"group": "c1", "kind": "pgc_c1_v2", "max": 1, "material": "pgc_peach_membrane"}}],
                   "detail": 0.3, "fog": 0.004,
                   "render": {"layers": 3, "trans": {"pgc_peach_membrane": 0.0, "pgc_peach_nucleus": 0.0},
                              "inner": {"pgc_peach_membrane": "c1_citoplasma"}, "band": 0.14, "envelope": "c1_envoltura",
                              "cut_ao": 0.22, "cut_l": 0.9}},
    }
    c1_reposo = {"type": "celula_c1", "params": {"estado": "reposo", "pos": [-2.0, 1.9, 0.0], "dir": [1, 0, 0.2], "r": 6, "contacto": 1.0}}
    mig = {"type": "c1_migracion", "params": {"pos": [-5.0, 1.9, 0.0], "dir": [1, 0, 0], "r": 6.0, "contacto": 1.0,
                                              "fases": [2.0, 4.5, 8.0, 12.0, 15.0], "vecinas": VEC}}
    cgp = lambda t_on: {"type": "instancias_fijas", "params": {"grupo": "pgc", "r": 0.42, "items": CRESTA, "t_on": t_on}}
    shots = [
        {"id": "T00", "scene": "emb", "dur": 3.0, "rol": "titulo_academico",
         "title": "Células germinales primordiales (00/15) — Prólogo",
         "intent": "Apertura narrativa y título académico (no corporativo): oscuridad, sólo el contorno del embrión.",
         "camera": {"move": "fijo", "target": [-1.0, 3.0, 2.0], "dist": 118, "yaw": 20, "pitch": 10, "fov": 32},
         "animate": {"key_i": 0.0, "fill_i": 0.0, "ambient": 0.0, "rim_i": [0.0, 0.6]}},
        {"id": "P01", "scene": "emb", "dur": 10.0, "narration": N["P01"], "label_style": L,
         "intent": "Situar edad y tamaño; el latido se percibe como movimiento de la prominencia (pared intacta), no como luz.",
         "camera": {"move": "dolly", "target": [-1.0, 3.0, 2.0], "dist": [118, 100, 90], "yaw": [20, 8, 0], "pitch": [10, 6, 4], "fov": 32},
         "animate": {"ease": "lineal", "key_i": [0.0, 0.3, 1.0, 1.0], "fill_i": [0.0, 0.4, 1.0, 1.0], "ambient": [0.0, 0.5, 1.0, 1.0],
                     "rim_i": [0.6, 1.2, 1.0, 1.0]},
         "scale_bar_mm": 1.0, "caption": "5,5 semanas · ≈ 9 mm", "time_note": "representación esquemática · CS16"},
        {"id": "P02", "scene": "emb", "dur": 10.0, "narration": N["P02"], "label_style": L,
         "intent": "Morfología externa: miembros en paleta; la gónada aún no es visible ni diferenciada.",
         "camera": {"move": "travelling", "target": [-1.0, 1.0, 2.0], "dist": [84, 74], "yaw": [12, -6], "pitch": [4, 2], "fov": 34},
         "labels": [{"text": "Miembro superior", "anchor": "e.hand_plate", "t": [0.08, 0.55]},
                    {"text": "Miembro inferior", "anchor": "e.foot_plate", "t": [0.5, 1.0]}],
         "caption": "Gónadas: aún sin rasgos de sexo"},
        {"id": "P03", "scene": "corte", "dur": 12.0, "narration": N["P03"], "label_style": L,
         "intent": "Localizar las CGP junto a la pared dorsal mediante una REVELACIÓN anatómica explícita (corte del tronco).",
         "camera": {"move": "dolly", "target": "e.cut_center", "dist": [70, 52, 40], "yaw": [0, 0], "pitch": [0, 0], "fov": 40,
                    "up": "dorsal_de:e.cut_trunk"},
         "cut": {"plane": "e.cut_trunk", "offset": [14, 6, 0, 0], "ease": "suave"},
         "mechanism": cgp([5.4, 6.2, 7.0, 7.7, 8.4]),
         "labels": [{"text": "Aorta dorsal", "anchor": "e.cut_aorta", "t": [0.35, 1.0]},
                    {"text": "Mesonefros", "anchor": "e.cut_mesonephros", "t": [0.42, 1.0]},
                    {"text": "Cresta gonadal", "anchor": "e.cut_gonadal_ridge", "t": [0.55, 1.0]}],
         "caption": "Corte anatómico: convención de visualización · CGP como marcadores ampliados",
         "transition_out_note": "zoom_a_traves"},
        {"id": "P04", "scene": "campo", "dur": 16.0, "narration": N["P04"], "label_style": L,
         "transition_in": {"type": "zoom_a_traves", "dur": 0.8},
         "intent": "Presentar a C-1 a escala celular, entre mesénquima y matriz; migración como cambio de forma.",
         "camera": {"move": "travelling", "target": [0.0, 0.0, 0.0], "dist": [80, 74], "yaw": [22, 10], "pitch": [36, 32], "fov": 38},
         "mechanism": mig, "evidence": {"register": "4", "domain": "embrionario", "refs": MAMSEN},
         "labels": [{"text": "Célula germinal primordial", "anchor": {"follow": "c1", "offset": [-2, 7, 0]}, "t": [0.05, 0.45]}],
         "time_note": "tiempo comprimido"},
        {"id": "P05a", "scene": "emb", "dur": 10.0, "narration": N["P05a"], "label_style": L,
         "placeholder": "PREVISUALIZACIÓN · recurso pendiente: disco embrionario 2-3 semanas (B1) y zona de origen no observada",
         "caption": "ORIGEN HUMANO · NO OBSERVADO DIRECTAMENTE", "time_note": "≈ 2-3 semanas"},
        {"id": "P05b", "scene": "campo", "dur": 8.5, "narration": N["P05b"], "label_style": L,
         "intent": "Tránsito por el tejido: ciclo migratorio de C-1 (reconstrucción). Guía química: sólo modelos animales.",
         "camera": {"move": "travelling", "target": [2.0, 0.0, -2.0], "dist": [96, 90], "yaw": [-14, -4], "pitch": [38, 34], "fov": 38},
         "mechanism": {"type": "c1_migracion", "params": {**mig["params"], "fases": [0.4, 1.6, 3.6, 6.2, 8.0]}},
         "evidence": {"register": "4", "domain": "embrionario", "refs": MAMSEN},
         "caption": "Guía por señales químicas: modelos animales (escena de ratón pendiente)", "time_note": "tiempo comprimido"},
        {"id": "P05c", "scene": "nucleo", "dur": 8.5, "narration": N["P05c"], "label_style": L,
         "intent": "Entrar al núcleo de una CGP humana; la metilación del ADN aún no está modelada.",
         "camera": {"move": "dolly", "target": [-2.4, 2.3, 0.0], "dist": [34, 22], "yaw": [20, 10], "pitch": [12, 11], "fov": 40},
         "mechanism": c1_reposo, "evidence": {"register": "1A", "domain": "embrionario", "refs": MAMSEN},
         "cut": {"normal": [0, 0, 1], "w": 0.89, "ease": "lineal", "offset": [6, 2, 0, 0],
                 "sphere": {"center": {"follow": "c1", "offset": [0, 1.6, 0]}, "r": 6.6}},
         "caption": "PREVIS · metilación del ADN: recurso pendiente (H1, H2)", "time_note": "tiempo comprimido"},
        {"id": "P06a", "scene": "emb", "dur": 9.0, "narration": N["P06a"], "label_style": L,
         "intent": "Primer tipo de evidencia: embriones humanos donados.",
         "camera": {"move": "orbita", "target": [-1.0, 3.0, 2.0], "dist": 130, "yaw": [-10, 10], "pitch": 6, "fov": 32},
         "caption": "Observación en embriones humanos"},
        {"id": "P06b", "scene": "emb", "dur": 5.5, "narration": N["P06b"], "label_style": L,
         "placeholder": "PREVISUALIZACIÓN · recurso pendiente: placa de cultivo / modelo celular humano",
         "caption": "Modelo celular humano"},
        {"id": "P06c", "scene": "emb", "dur": 4.5, "narration": N["P06c"], "label_style": L,
         "placeholder": "PREVISUALIZACIÓN · recurso pendiente: embrión de ratón (B1, variante)",
         "caption": "Modelo animal"},
        {"id": "P06d", "scene": "emb", "dur": 5.3, "narration": N["P06d"], "label_style": L,
         "placeholder": "PREVISUALIZACIÓN · recurso pendiente: volumen de incertidumbre",
         "caption": "NO SE CONOCE"},
        {"id": "P07", "scene": "corte", "dur": 10.0, "narration": N["P07"], "label_style": L,
         "intent": "Hipótesis clínica: CGP fuera de su destino (sin mostrar tumores).",
         "camera": {"move": "orbita", "target": "e.cut_center", "dist": 44, "yaw": [0, 0], "pitch": 0, "fov": 40, "up": "dorsal_de:e.cut_trunk"},
         "cut": {"plane": "e.cut_trunk", "offset": 0},
         "mechanism": cgp([0.0, 0.0, 0.0, 0.0, 0.0]),
         "caption": "HIPÓTESIS · registro 5", "time_note": "desvanecimiento de CGP: recurso pendiente"},
        {"id": "P08", "scene": "campo", "dur": 11.0, "narration": N["P08"], "label_style": L,
         "intent": "La pregunta: C-1 en reposo en su tejido; los últimos 2 s sin rótulos.",
         "camera": {"move": "dolly", "target": [-3.0, 1.5, 0.0], "dist": [64, 48], "yaw": [12, 18], "pitch": [30, 26], "fov": 38},
         "mechanism": {"type": "c1_migracion", "params": {"pos": [-5.0, 1.9, 0.0], "dir": [1, 0, 0], "r": 6.0, "contacto": 1.0,
                                                          "fases": [40, 41, 42, 43, 44], "vecinas": VEC}}},
    ]
    return {"engine": "cine3d", "title": "Cinematic Atlas EP00 Prologo CGP", "look": "atlas_cine", "size": [270, 480], "upscale": 4,
            "fps": 24, "voice": "voz_a", "subtitles": False,
            "episodio": {"capitulo": "CAP01", "id": "EP00", "titulo_academico": "Células germinales primordiales (00/15) — Prólogo",
                         "guion": "docs/capitulo01/guiones_v4_1/episodios/EP00_V4_1.md",
                         "storyboard": "docs/capitulo01/direccion_artistica/STORYBOARD_EP00_V1_1.md",
                         "autor": "Santiago Polo, MD"},
            "scenes": scenes, "shots": shots}


if __name__ == "__main__":
    out = ROOT / "plans" / "ep00"; out.mkdir(parents=True, exist_ok=True)
    (out / "ep00_prologo.json").write_text(json.dumps(plan(), indent=1, ensure_ascii=False), encoding="utf-8")
    print(out / "ep00_prologo.json")
