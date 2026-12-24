"""Fase A.5 · pruebas de dirección artística: misma geometría, cámara y composición en tres variantes.
  A = atlas_v2    (referencia)   resolución interna 540×960, ×2 → 1080×1920 (píxel efectivo 2×2)
  B = atlas_pixel                180×320, ×6 → 1080×1920 (píxel efectivo 6×6)
  C = atlas_hd2d                 270×480, ×4 → 1080×1920 (píxel efectivo 4×4)
Motivos: embrión CS16 v1.2 completo, primer plano craneal, C-1 v2, corte celular, C-1 en migración.
Los rótulos se dibujan a la resolución final (legibilidad), no a la interna.
Uso: python scripts/fase_a5_plan_arte.py VARIANTE(A|B|C) OUT.json"""
import json, sys
VAR = {"A": ("atlas_v2", [540, 960], 2), "B": ("atlas_pixel", [180, 320], 6), "C": ("atlas_hd2d", [270, 480], 4)}
v = sys.argv[1]; look, size, up = VAR[v]
TR = {"pgc_peach": 0.7, "pgc_peach_nucleus": 0.55}
V2R = {"layers": 3, "trans": TR, "band": 0.14, "envelope": "c1_envoltura", "cut_ao": 0.22, "cut_l": 0.9}
def cell(render, mat=None):
    cp = {"group": "c1", "kind": "pgc_c1_v2", "max": 1}
    if mat: cp["material"] = mat
    return {"entities": [{"id": "b", "type": "tissue_block"}, {"id": "c", "type": "cell_population", "params": cp}],
            "detail": 0.3, "render": render}
scenes = {"E": {"entities": [{"id": "e", "type": "embryo_cs16", "params": {"heartbeat": False, "version": "1.2"}}], "detail": 0.3},
          "CA": cell({"layers": 1, "trans": {"pgc_peach_membrane": 0.0}}, "pgc_peach_membrane"), "CB": cell(V2R)}
REF_E = ["Hill MA, Embryology (UNSW): Carnegie Stage 16", "NIH 3D 3DPX-016953 v3.02 (CC BY 4.0) · Carnegie Collection, NMHM"]
REF_C = ["Mamsen LS et al. Int J Dev Biol 2012;56:771-778"]
def c1(estado="reposo"):
    return {"type": "celula_c1", "params": {"estado": estado, "pos": [-2, 4, 0], "dir": [1, 0, 0.2], "r": 6, "contacto": 1.0}}
shots = [
    {"id": "1_embrion", "scene": "E", "camera": {"target": "e.center", "dist": 92, "yaw": -30, "pitch": 14, "fov": 40},
     "mechanism": {"type": "ninguno"}, "evidence": {"register": "1A", "domain": "embrionario", "refs": REF_E},
     "caption": "Embrión humano · estadio de Carnegie 16 (esquemático, v1.2 candidata)",
     "labels": [{"text": "Placa de la mano", "anchor": "e.hand_plate"}, {"text": "Prominencia cardíaca", "anchor": "e.heart"}, {"text": "Copa óptica", "anchor": "e.eye"}]},
    {"id": "2_craneal", "scene": "E", "camera": {"target": "e.head", "dist": 46, "yaw": -15, "pitch": 6, "fov": 40},
     "mechanism": {"type": "ninguno"}, "evidence": {"register": "1A", "domain": "embrionario", "refs": REF_E},
     "caption": "Región craneal · CS16 (esquemático)",
     "labels": [{"text": "Prominencia mesencefálica", "anchor": "e.mesencephalon"}, {"text": "Copa óptica", "anchor": "e.eye"},
                {"text": "Arcos faríngeos", "anchor": "e.mandibular"}]},
    {"id": "3_celula", "scene": "CA", "camera": {"target": [-2, 4, 0], "dist": 34, "yaw": -30, "pitch": 14, "fov": 40},
     "mechanism": c1(), "evidence": {"register": "1A", "domain": "embrionario", "refs": REF_C},
     "caption": "Esquemático: C-1 representa un linaje celular"},
    {"id": "4_corte", "scene": "CB", "camera": {"target": [-2, 4, 0], "dist": 30, "yaw": 15, "pitch": 12, "fov": 40},
     "mechanism": c1(), "evidence": {"register": "1A", "domain": "embrionario", "refs": REF_C},
     "cut": {"normal": [0, 0, 1], "w": 0.89, "sphere": {"center": {"follow": "c1"}, "r": 7.2}},
     "caption": "Corte pedagógico · compartimentos de la C-1 (convención de visualización)",
     "labels": [{"text": "Núcleo", "anchor": {"follow": "c1", "offset": [-0.8, 1.4, 3.5]}}, {"text": "Citoplasma", "anchor": {"follow": "c1", "offset": [3.9, -2.2, 3.0]}}]},
    {"id": "5_migracion", "scene": "CB", "camera": {"target": [1, 4, 0], "dist": 50, "yaw": 25, "pitch": 14, "fov": 40},
     "mechanism": c1("migracion"), "evidence": {"register": "4", "domain": "embrionario", "refs": REF_C},
     "caption": "C-1 en estado migratorio · forma polarizada interpretada a partir de tejido fijado"},
]
for s in shots:
    s.update({"dur": 1, "look": look, "stills": [0.4], "intent": s["id"], "label_style": "v2"})
plan = {"engine": "cine3d", "title": f"Fase A5 arte {v}", "look": look, "fps": 24, "size": size, "upscale": up, "subtitles": False,
        "evidence_required": True, "scenes": scenes, "shots": shots}
open(sys.argv[2], "w").write(json.dumps(plan, indent=1, ensure_ascii=False)); print(v, look, size, up)
