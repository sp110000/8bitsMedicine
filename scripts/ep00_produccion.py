"""EP00 · plan de PRODUCCIÓN en español a partir del plan aprobado (plans/ep00/ep00_prologo.json).

    python3 scripts/ep00_produccion.py   → plans/ep00/ep00_produccion.json
Rótulos en el formato aprobado (`rotulado: bysp`); subtítulos NO quemados (SRT aparte). Lenguaje documental: look `naturalista`, 1080×1920 nativo (sin escalado por píxel), 24 fps. Los planos de embrión externo
(escena `emb`) los sirve Blender Cycles ($BYSP_BLENDER_DIR/<plano>/<k>.png) con la geometría NIH 3D (CC BY 4.0) y el
material propio BySP. Sin fotograma Blender, ese plano lo renderiza el motor (nunca falla en silencio: se registra).
"""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
P = json.loads((ROOT / "plans/ep00/ep00_prologo.json").read_text(encoding="utf-8"))
P.update(estado="PRODUCCIÓN ES · pendiente de validación de dirección", rotulado="bysp", subtitles=False, look="naturalista", size=[1080, 1920], upscale=1, fps=24,
         blender={"dir": "$BYSP_BLENDER_DIR", "planos": [s["id"] for s in P["shots"] if s["scene"] == "emb"],
                  "motor": "Blender 4.2.3 Cycles · variante bysp", "geometria": "nih_cs16 (CC BY 4.0)"})
# Norma tipográfica (dirección, 2026-12-13): sin frases ni transcripciones en pantalla. Sólo nombres, medidas,
# indicadores temporales e identificación breve del modelo. [leyenda, nota]; None = sin texto superior.
LEYENDAS = {"P01": ["5,5 semanas · ≈ 10 mm", "CS16 · escala de reconstrucción"], "P02": None, "P03": None, "P04": None,
            "P05a": ["≈ 2–3 semanas", "esquema"], "P05b": ["modelo: ratón", "tiempo comprimido"], "P05c": ["tiempo comprimido", None],
            "P06a": ["embriones humanos", None], "P06b": ["modelo celular humano · in vitro", None], "P06c": ["modelo: ratón · E9,5", None],
            "P06d": None, "P07": ["hipótesis", None], "P08": None}
for s in P["shots"]:
    if s["id"] in LEYENDAS:
        s.pop("caption", None); s.pop("time_note", None); v = LEYENDAS[s["id"]] or [None, None]
        if v[0]: s["caption"] = v[0]
        if v[1]: s["time_note"] = v[1]
# Norma de rotulado (dirección, 2026-12-13): los rótulos aparecen sólo con el plano en reposo. `reposo` = fracción del plano en
# que termina el movimiento de cámara; después pausa de 0,45 s y aparición secuencial (0,40 s entre rótulos), hasta el final.
REPOSO = {"P02": 0.40, "P03": 0.42, "P05a": 0.40, "P05b": 0.38, "P06b": 0.36, "P06c": 0.34, "P07": 0.35}
for s in P["shots"]:
    if s["id"] in REPOSO and s.get("labels"): s["reposo"] = REPOSO[s["id"]]
for s in P["shots"]:  # la jerarquía académica la presenta la apertura cinematográfica aprobada (sin rótulo duplicado)
    if s.get("rol") == "titulo_academico": s.pop("title", None)
(ROOT / "plans/ep00/ep00_produccion.json").write_text(json.dumps(P, ensure_ascii=False, indent=1), encoding="utf-8")
print(P["blender"]["planos"])
