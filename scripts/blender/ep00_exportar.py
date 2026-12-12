"""EP00 · producción: exporta para Blender los planos de embrión (escena `emb`) del plan aprobado.

    python3 scripts/blender/ep00_exportar.py <salida>
Escribe secuencia_ep00.json con lo siguiente:
- por fotograma: cámara, multiplicadores de luz (`animate`) y onda de latido (mismos bpm/fase que el motor);
- anclas del motor reubicadas en el vértice NIH más cercano, con la distancia en mm para revisión.
Copia nih_cs16.obj (geometría NIH CC BY 4.0, sin modificar).
"""
import json, shutil, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from studio.cine3d.director import Director, camera_at, _ease, _track
from studio.cine3d.mechanisms import beat_wave

FPS = 24; MPU_NIH = 0.25264  # mm/unidad medido sobre la malla NIH (LC 39,58 u = 10 mm)
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
P = json.loads((ROOT / "plans/ep00/ep00_prologo.json").read_text(encoding="utf-8"))
D = Director(P); ent = P["scenes"]["emb"]["entities"][0]["params"]
V = np.load(ROOT / "output/fase_a4/derivados/nih3d_cs16_alineada_V.npy")
tl, _ = D.timeline(); planos = {}; anclas = {}
for t0, t1, s in tl:
    if s["scene"] != "emb": continue
    root, A, _ = D.scene("emb"); an = s.get("animate") or {}; fr = []
    n = int(round((t1 - t0) * FPS))
    for i in range(n):
        t = i / FPS; u = t / (t1 - t0); e = _ease(u, an.get("ease", "suave"))
        eye, tgt, fov, roll, up = camera_at(s["camera"], u, A, {}, t0 + t)
        fr.append({"eye": np.round(eye, 4).tolist(), "target": np.round(tgt, 4).tolist(), "fov": float(fov), "roll": float(roll),
                   "luz": {k: (_track(an[k], e) if k in an else 1.0) for k in ("key_i", "fill_i", "rim_i", "ambient")},
                   "latido": float(beat_wave(t0 + t, ent.get("bpm", 150))) if ent.get("heartbeat") else 0.0,
                   "rotulos": [l["anchor"].split(".")[1] for l in s.get("labels") or [] if l["t"][0] <= u <= l["t"][1]]})
    planos[s["id"]] = {"t0": t0, "fotogramas": fr, "etiquetas": {l["anchor"].split(".")[1]: l["text"] for l in s.get("labels") or []}}
    for k in ("heart", "heart_center", "eye", "hand_plate", "foot_plate"):
        a = np.asarray(A[f"e.{k}"], float); j = int(np.argmin(((V - a) ** 2).sum(1)))
        anclas[k] = {"motor": a.round(3).tolist(), "nih": V[j].round(3).tolist(), "desplazamiento_mm": round(float(np.linalg.norm(V[j] - a)) * MPU_NIH, 3)}
# Ojo y miembros: anclas reubicadas y verificadas visualmente sobre la malla NIH (anclas_nih.json). Corazón: vértice
# NIH más cercano al ancla del motor (pendiente de validación anatómica).
VER = json.load(open(ROOT / "output/blender_poc/anclas_nih.json"))
for k, n in (("eye", "ojo"), ("hand_plate", "miembro superior"), ("foot_plate", "miembro inferior")):
    anclas[k]["nih"] = VER[n]; anclas[k]["fuente"] = "anclas_nih.json (verificada en imagen)"
    anclas[k]["desplazamiento_mm"] = round(float(np.linalg.norm(np.subtract(VER[n], anclas[k]["motor"]))) * MPU_NIH, 3)
anclas["heart"]["fuente"] = "vértice NIH más cercano · PENDIENTE de validación"
json.dump({"fps": FPS, "res": [1080, 1920], "mm_per_unit": MPU_NIH, "encuadre": {"desplaza": [5.5, -1.0, 0.0], "dist": 1.3}, "prominence_beat": ent.get("prominence_beat", 0.035),
           "planos": planos, "anclas": anclas}, open(out / "secuencia_ep00.json", "w"), ensure_ascii=False)
shutil.copyfile(ROOT / "output/fase_a4/derivados/nih3d_cs16_alineada.obj", out / "nih_cs16.obj")
print({k: (len(v["fotogramas"])) for k, v in planos.items()}); print(json.dumps(anclas, ensure_ascii=False))
