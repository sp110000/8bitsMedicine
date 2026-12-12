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
# vecinas mesenquimales: anillo cercano EN CONTACTO con C-1 (distintas alturas: la célula está rodeada, no apoyada) + campo
VEC = [[-13, 0.4, -6, 2.8], [9, 1.2, -9, 2.6], [12, 0.2, 7, 2.7], [-9, 2.6, 9, 2.5], [2, 5.6, -11, 2.4], [-3, 4.8, 10, 2.4],
       [-26, -0.6, -9, 2.8], [15, -0.4, -16, 2.6], [27, -0.8, 5, 2.8], [-20, -0.6, 14, 2.5], [6, -0.9, -24, 2.6],
       [34, -0.5, -6, 2.5], [-36, -0.8, 2, 2.7], [-8, -0.7, -20, 2.6], [22, 3.0, -3, 2.3], [-24, 2.4, -2, 2.4]]


R = {"langman": "Sadler TW. Langman. Embriología médica. 15.ª ed. esp. Wolters Kluwer; 2023",
     "roelen": "Roelen BAJ, Chuva de Sousa Lopes SM. Phil Trans R Soc B 2022;377:20210259",
     "tang": "Tang WWC et al. Cell 2015;161:1453-1467",
     "defelici": "De Felici M et al. Int J Mol Sci 2021;22:5982", "zhang": "Zhang Y et al. Sci Rep 2026;16:7086"}
C1 = {"pos": [-2.0, 1.9, 0.0], "dir": [1, 0, 0.2], "r": 6, "fase": 1.3}
ECTOP = [[9.3, -5.37, 0.55], [8.62, -4.98, 0.75], [9.05, -5.22, -0.6]]   # CGP fuera de la cresta (posición ilustrativa)
ESCENAS_V2 = {
    "disco": {"entities": [{"id": "d", "type": "disco_embrionario"},
                           {"id": "z", "type": "zona_origen", "params": {"c": [15, 1.2, 0], "r": [5, 1.6, 6]}},
                           {"id": "g", "type": "cell_population",
                            "params": {"group": "pgc", "kind": "pgc", "max": 8, "material": "pgc_peach", "material2": "pgc_peach_nucleus"}}],
              "detail": 0.2},
    "raton_tejido": {"entities": [{"id": "b", "type": "tissue_block", "params": {"extent": [120, 60]}},
                                  {"id": "s", "type": "particles", "params": {"group": "sig", "max": 100, "material": "signal"}},
                                  {"id": "c", "type": "cell_population", "params": {"group": "pgc", "kind": "pgc", "max": 6}},
                                  {"id": "m", "type": "cell_population", "params": {"group": "mesen", "kind": "mesen", "max": 10}}],
                     "detail": 0.3, "fog": 0.004},
    "nucleo": {"entities": [{"id": "b", "type": "tissue_block", "params": {"extent": [170, 130]}},
                            {"id": "k", "type": "cromatina_c1", "params": dict(C1, n=9, grosor=0.22)},
                            {"id": "x", "type": "particles", "params": {"group": "metil", "max": 150, "material": "scf"}},
                            {"id": "c", "type": "cell_population",
                             "params": {"group": "c1", "kind": "pgc_c1_v2", "max": 1, "material": "c1_membrana_tejido"}}],
               "detail": 0.3, "fog": 0.004,
               "render": {"layers": 3, "trans": {"c1_membrana_tejido": 0.0, "pgc_peach_nucleus": 0.0},
                          "inner": {"c1_membrana_tejido": "c1_citoplasma"}, "band": 0.14, "envelope": "c1_envoltura",
                          "cut_ao": 0.22, "cut_l": 0.9}},
    "raton": {"entities": [{"id": "r", "type": "embrion_raton"}], "detail": 0.0},
    "cultivo": {"entities": [{"id": "p", "type": "placa_cultivo"}], "detail": 0.2},
    "incertidumbre": {"entities": [{"id": "e", "type": "embryo_cs16", "params": EMB},
                                   {"id": "n", "type": "nube_incertidumbre", "params": {"c": [6, -3, 0], "r": [15, 12, 11]}}],
                      "detail": 0.0},
}
V2 = {
    "P05a": {"scene": "disco", "dur": 10.0, "label_style": "movil",
             "intent": "Origen: disco embrionario ≈2-3 semanas; la especificación humana de las CGP no se ha observado (zona inferida).",
             "camera": {"move": "orbita", "target": [6, -4, 0], "dist": [168, 150], "yaw": [6, 12], "pitch": [8, 6], "fov": 36},
             "cut": {"normal": [0, 0, 1], "w": 0.0, "offset": [24, 0, 0], "ease": "suave"},
             "mechanism": {"type": "instancias_fijas", "params": {"grupo": "pgc", "r": 0.9, "t_on": [4.0, 4.6, 5.2, 5.8],
                                                                  "items": [[15, 2.6, -0.6], [17, 2.4, -1.2], [13.5, 2.3, -0.3], [18.5, 2.2, -0.9]]}},
             "evidence": {"register": "4", "domain": "embrionario", "refs": [R["roelen"], R["langman"]]},
             "labels": [{"text": "Disco embrionario", "anchor": "d.disc", "t": [0.05, 0.6]},
                        {"text": "Saco vitelino", "anchor": "d.yolk_sac", "t": [0.1, 0.6]},
                        {"text": "Amnios", "anchor": "d.amnion", "t": [0.12, 0.6]},
                        {"text": "Origen inferido", "anchor": "z.zone", "t": [0.45, 1.0]}],
             "caption": "ORIGEN HUMANO · NO OBSERVADO DIRECTAMENTE", "time_note": "≈ 2-3 semanas · esquema"},
    "P05b": {"scene": "raton_tejido", "dur": 8.5, "label_style": "movil",
             "intent": "Guía química: SÓLO modelo animal (ratón); CGP en verde azulado (no humanas), gradiente esquemático.",
             "camera": {"move": "travelling", "target": [6, 1, 0], "dist": [74, 66], "yaw": [-96, -88], "pitch": [30, 26], "fov": 40},
             "mechanism": {"type": "gradiente_quimico", "params": {"n_pgc": 6, "n_sig": 96, "n_mesen": 10, "velocidad": 1.6, "r_sig": 0.5}},
             "evidence": {"register": "2", "domain": "experimental", "species": "ratón", "system": "embrión de ratón", "refs": [R["roelen"]]},
             "labels": [{"text": "CGP de ratón", "anchor": {"follow": "pgc", "index": 4, "offset": [0, 3, 0]}, "t": [0.05, 0.55]},
],
             "caption": "MODELO ANIMAL · ratón · señal química (esquema) · no observado en el embrión humano", "time_note": "tiempo comprimido"},
    "P05c": {"scene": "nucleo", "dur": 8.5, "label_style": "movil",
             "intent": "Núcleo de una CGP humana: cromatina y marcas de metilación que se pierden (queda una fracción).",
             "camera": {"move": "dolly", "target": [-2.4, 2.3, 0.0], "dist": [30, 19], "yaw": [20, 10], "pitch": [12, 11], "fov": 40},
             "mechanism": {"type": "c1_desmetilacion", "params": dict(C1, estado="reposo", contacto=1.0, ventana=[3.6, 7.8], residuo=0.12, r_metil=0.38, plano_z=0.85)},
             "evidence": {"register": "1B", "domain": "embrionario", "refs": [R["tang"]]},
             "cut": {"normal": [0, 0, 1], "w": 0.89, "ease": "lineal", "offset": [6, 0, 0, 0],
                     "sphere": {"center": {"follow": "c1", "offset": [0, 1.6, 0]}, "r": 6.6}},
             "labels": [{"text": "Núcleo", "anchor": "k.nucleus", "t": [0.1, 0.4]},
                        {"text": "Marcas de metilación (esquema)", "anchor": "k.chromatin", "t": [0.35, 0.85]}],
             "caption": "Metilación del ADN: pérdida global medida en CGP humanas", "time_note": "tiempo comprimido"},
    "P06b": {"scene": "cultivo", "dur": 5.5, "label_style": "movil",
             "intent": "Segundo tipo de evidencia: modelo celular humano in vitro.",
             "camera": {"move": "dolly", "target": [0, 1.5, 0], "dist": [84, 66], "yaw": [10, 18], "pitch": [48, 42], "fov": 38},
             "evidence": {"register": "3", "domain": "in_vitro", "species": "humano", "system": "cultivo de células humanas", "refs": [R["roelen"]]},
             "labels": [{"text": "Células humanas en cultivo", "anchor": "p.aggregate", "t": [0.2, 1.0]}],
             "caption": "MODELO CELULAR HUMANO · in vitro"},
    "P06c": {"scene": "raton", "dur": 4.5, "label_style": "movil",
             "intent": "Tercer tipo de evidencia: experimentos en otras especies (ratón).",
             "camera": {"move": "orbita", "target": [-2, 2, 0], "dist": 108, "yaw": [-12, 8], "pitch": 6, "fov": 34},
             "evidence": {"register": "2", "domain": "experimental", "species": "ratón", "system": "embrión de ratón", "refs": [R["roelen"]]},
             "labels": [{"text": "Embrión de ratón (esquema)", "anchor": "r.head", "t": [0.15, 1.0]}],
             "caption": "MODELO ANIMAL · ratón ≈ E9,5"},
    "P06d": {"scene": "incertidumbre", "dur": 5.3, "label_style": "movil",
             "intent": "Lo que no se sabe: volumen vacío señalado, sin contenido inventado (registro 6).",
             "camera": {"move": "orbita", "target": [2, 0, 0], "dist": 120, "yaw": [-6, 6], "pitch": 6, "fov": 34},
             "evidence": {"register": "6", "domain": "embrionario"},
             "labels": [{"text": "Sin datos humanos", "anchor": "n.cloud", "t": [0.2, 1.0]}],
             "caption": "NO SE CONOCE · p. ej., cuándo y cómo se especifican en el embrión humano"},
    "P07": {"scene": "corte", "dur": 10.0, "label_style": "movil",
            "intent": "Hipótesis clínica: CGP fuera de la cresta. No se muestra su eliminación ni su destino (no demostrados).",
            "camera": {"move": "orbita", "target": "e.cut_aorta", "dist": 24, "yaw": [-30, -18], "pitch": [12, 10], "fov": 40,
                       "up": "dorsal_de:e.cut_trunk"},
            "cut": {"plane": "e.cut_trunk", "offset": 0},
            "mechanism": {"type": "instancias_fijas", "params": {"grupo": "pgc", "r": 0.6, "items": CRESTA + ECTOP,
                                                                 "t_on": [0.0] * len(CRESTA) + [1.5, 2.2, 2.9]}},
            "evidence": {"register": "5", "domain": "anatomopatologico", "refs": [R["defelici"], R["zhang"]]},
            "labels": [{"text": "Cresta gonadal", "anchor": "e.cut_gonadal_ridge", "t": [0.05, 0.3]},
                       {"text": "CGP ectópica", "anchor": ECTOP[1], "t": [0.32, 1.0]}],
            "caption": "HIPÓTESIS · el destino de las CGP fuera de lugar en humanos no está demostrado"},
}


def plan():
    scenes = {
        "emb": {"entities": [{"id": "e", "type": "embryo_cs16", "params": EMB}], "detail": 0.0},
        "corte": {"entities": [{"id": "e", "type": "embryo_cs16", "params": {**EMB, "cut_detail": True}},
                               {"id": "g", "type": "cell_population",
                                "params": {"group": "pgc", "kind": "pgc", "max": 12, "material": "pgc_peach", "material2": "pgc_peach_nucleus"}}],
                  "detail": 0.0, "render": {"layers": 3, "cut_ao": 0.4, "cut_l": 0.9, "inner": {"embryo_skin": "mesenchyme", "pgc_peach": "pgc_peach"},
                             "trans": {"pgc_peach": 0.0, "pgc_peach_nucleus": 0.0}}},
        "campo": {"entities": [{"id": "b", "type": "tissue_block", "params": {"extent": [170, 130]}},
                               {"id": "f", "type": "ecm_fibers", "params": {"lo": [-50, -3, -40], "hi": [50, 7, -14], "n": 16, "seed": 4}},
                               {"id": "f2", "type": "ecm_fibers", "params": {"lo": [-30, -2.6, -16], "hi": [30, 6, 14], "n": 22, "seed": 11, "r": 0.18}},
                               {"id": "m", "type": "cell_population", "params": {"group": "mesen", "kind": "mesen", "max": 16}},
                               {"id": "c", "type": "cell_population",
                                "params": {"group": "c1", "kind": "pgc_c1_v2", "max": 1, "material": "c1_membrana_tejido"}}],
                  "detail": 0.3, "fog": 0.004, "render": {"layers": 1, "trans": {"c1_membrana_tejido": 0.0}}},
        "nucleo": {"entities": [{"id": "b", "type": "tissue_block", "params": {"extent": [170, 130]}},
                                {"id": "c", "type": "cell_population",
                                 "params": {"group": "c1", "kind": "pgc_c1_v2", "max": 1, "material": "c1_membrana_tejido"}}],
                   "detail": 0.3, "fog": 0.004,
                   "render": {"layers": 3, "trans": {"c1_membrana_tejido": 0.0, "pgc_peach_nucleus": 0.0},
                              "inner": {"c1_membrana_tejido": "c1_citoplasma"}, "band": 0.14, "envelope": "c1_envoltura",
                              "cut_ao": 0.22, "cut_l": 0.9}},
    }
    c1_reposo = {"type": "celula_c1", "params": {"estado": "reposo", "pos": [-2.0, 1.9, 0.0], "dir": [1, 0, 0.2], "r": 6, "contacto": 1.0}}
    mig = {"type": "c1_migracion", "params": {"pos": [-5.0, 1.9, 0.0], "dir": [1, 0, 0], "r": 6.0, "contacto": 1.0,
                                              "fases": [2.0, 4.5, 8.0, 12.0, 15.0], "vecinas": VEC}}
    cgp = lambda t_on: {"type": "instancias_fijas", "params": {"grupo": "pgc", "r": 0.6, "items": CRESTA, "t_on": t_on}}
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
         "scale_bar_mm": 1.0, "caption": "5,5 semanas · ≈ 10 mm", "time_note": "representación esquemática · CS16"},
        {"id": "P02", "scene": "emb", "dur": 10.0, "narration": N["P02"], "label_style": L,
         "intent": "Morfología externa: miembros en paleta; la gónada aún no es visible ni diferenciada.",
         "camera": {"move": "travelling", "target": [-1.0, 1.0, 2.0], "dist": [84, 74], "yaw": [12, -6], "pitch": [4, 2], "fov": 34},
         "labels": [{"text": "Miembro superior", "anchor": "e.hand_plate", "t": [0.08, 0.55]},
                    {"text": "Miembro inferior", "anchor": "e.foot_plate", "t": [0.5, 1.0]}],
         "caption": "Gónadas: aún sin rasgos de sexo"},
        {"id": "P03", "scene": "corte", "dur": 12.0, "narration": N["P03"], "label_style": L,
         "intent": "Localizar las CGP junto a la pared dorsal mediante una REVELACIÓN anatómica explícita (corte del tronco).",
         "camera": {"move": "dolly", "target": "e.cut_aorta", "dist": [70, 46, 31], "yaw": [-34, -22], "pitch": [16, 10], "fov": 40,
                    "up": "dorsal_de:e.cut_trunk"},
         "cut": {"plane": "e.cut_trunk", "offset": [14, 6, 0, 0], "ease": "suave"},
         "mechanism": cgp([5.4, 6.2, 7.0, 7.7, 8.4]),
         "labels": [{"text": "Tubo neural", "anchor": "e.cut_neural_tube", "t": [0.3, 1.0]},
                    {"text": "Aorta dorsal", "anchor": "e.cut_aorta", "t": [0.35, 1.0]},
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
                                                          "fases": [40, 41, 42, 43, 44], "vecinas": [v for v in VEC if v[:3] not in ([-9, 2.6, 9], [12, 0.2, 7])]}}},
    ]
    # ------------------------------------------------------------------ v2: activos científicos (sustituyen tarjetas)
    scenes.update(ESCENAS_V2)
    shots = [dict(V2[x["id"]], id=x["id"], narration=x.get("narration")) if x["id"] in V2 else x for x in shots]
    for x in shots:
        if not x.get("narration"): x.pop("narration", None)
    return {"engine": "cine3d", "title": "Cinematic Atlas EP00 Prologo CGP", "look": "atlas_cine", "size": [270, 480], "upscale": 4,
            "fps": 24, "voice": "voz_a", "subtitles": False,
            "id_global": "EMB-C01-E00", "idioma": "es",
            "episodio": {"capitulo": "CAP01", "id": "EP00", "titulo_academico": "Células germinales primordiales (00/15) — Prólogo",
                         "guion": "docs/capitulo01/guiones_v4_1/episodios/EP00_V4_1.md",
                         "storyboard": "docs/capitulo01/direccion_artistica/STORYBOARD_EP00_V1_1.md",
                         "autor": "Santiago Polo, MD"},
            "scenes": scenes, "shots": shots}


if __name__ == "__main__":
    out = ROOT / "plans" / "ep00"; out.mkdir(parents=True, exist_ok=True)
    (out / "ep00_prologo.json").write_text(json.dumps(plan(), indent=1, ensure_ascii=False), encoding="utf-8")
    print(out / "ep00_prologo.json")
