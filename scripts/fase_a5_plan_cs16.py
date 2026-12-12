"""Fase A.5 · plan de comparación de la morfología externa CS16: v1.1 | referencia NIH | v1.2 candidata.
Mismas cámaras (centradas en el ancla de cada modelo), luz neutra, material único de superficie (surface_only) para
comparar FORMA; más planos de la v1.2 completa (ojos, corazón por ventana) para su revisión anatómica.
Uso: python scripts/fase_a5_plan_cs16.py OUT.json"""
import json, sys
def sc(ver, **kw):
    p = {"heartbeat": False, "version": ver}; p.update(kw)
    return {"entities": [{"id": "e", "type": "embryo_cs16", "params": p}], "detail": 0.0}
scenes = {"S11": sc("1.1", surface_only=True), "S12": sc("1.2", surface_only=True),
          "F12": sc("1.2", heart_window=True), "F11": sc("1.1", heart_window=True)}
VIEWS = [("lat_izq", "e.center", 95, 0, 0), ("lat_der", "e.center", 95, 180, 0), ("ventral", "e.center", 95, -90, 0),
         ("dorsal", "e.center", 95, 90, 0), ("oblicua_ant", "e.center", 95, -40, 18), ("craneal_lat", "e.head", 34, 0, 0),
         ("craneal_ant", "e.face", 30, -55, 8), ("mano", "e.hand_plate", 20, 20, 10), ("pie", "e.foot_plate", 20, 20, -10),
         ("cardiaca", "e.heart", 26, -25, 0), ("caudal", "e.tail", 24, 20, -10)]
REF = ["Hill MA, Embryology (UNSW): Carnegie Stage 16", "NIH 3D 3DPX-016953 v3.02 (CC BY 4.0) · Carnegie Collection, NMHM"]
shots = []
for vid, tgt, dist, yaw, pitch in VIEWS:
    for scn, tag in (("S11", "v11"), ("S12", "v12")):
        shots.append({"id": f"{vid}_{tag}", "scene": scn, "dur": 1, "camera": {"target": tgt, "dist": dist, "yaw": yaw, "pitch": pitch, "fov": 40},
                      "look": "neutro", "stills": [0.0], "mechanism": {"type": "ninguno"},
                      "evidence": {"register": "1A", "domain": "embrionario", "refs": REF},
                      "caption": "Esquemático · superficie externa (comparación de forma)", "intent": f"{tag} · {vid}"})
for vid, tgt, dist, yaw, pitch in [("lat_izq", "e.center", 95, 0, 0), ("oblicua_ant", "e.center", 95, -40, 18), ("craneal_lat", "e.head", 34, 0, 0), ("cardiaca", "e.heart", 26, -25, 0)]:
    for scn, tag in (("F11", "v11c"), ("F12", "v12c")):
        shots.append({"id": f"{vid}_{tag}", "scene": scn, "dur": 1, "camera": {"target": tgt, "dist": dist, "yaw": yaw, "pitch": pitch, "fov": 40},
                      "look": "neutro", "stills": [0.0], "mechanism": {"type": "ninguno"},
                      "evidence": {"register": "1A", "domain": "embrionario", "refs": REF},
                      "caption": "Esquemático · completo (ojos; corazón por ventana translúcida)", "intent": f"{tag} completo · {vid}"})
plan = {"engine": "cine3d", "title": "Fase A5 CS16 v1.2", "look": "neutro", "fps": 24, "size": [540, 960], "subtitles": False,
        "evidence_required": True, "scenes": scenes, "shots": shots}
open(sys.argv[1], "w").write(json.dumps(plan, indent=1, ensure_ascii=False)); print(len(shots), "planos")
