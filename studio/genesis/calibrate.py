"""Calibración de los umbrales de originalidad con ejemplos reales (Fase 3).

Pares positivos («mismo plano», deben detectarse): cada clip frente a (a) una recodificación con otro CRF y
(b) una versión con gradación de color distinta y (c) recortada 6 % y reescalada — es decir, «el mismo plano
cambiando sólo color/cámara mínima», lo que la biblia prohíbe.
Pares negativos («planos distintos», no deben bloquearse): los 5 clips entre sí.
Salida: series/genesis/quality_reports/originality_calibration.json
"""
from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
from . import qa


def variant(src: Path, dst: Path, vf: str, crf=28):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vf", vf, "-c:v", "libx264", "-crf", str(crf),
                    "-pix_fmt", "yuv420p", str(dst)], check=True)
    return dst


def main(out_dir="output/genesis/phase3", report="series/genesis/quality_reports/originality_calibration.json"):
    out = Path(out_dir); tmp = out / "calib"; tmp.mkdir(exist_ok=True)
    clips = sorted(out.glob("GENESIS_TEST_*_1080x1920.mp4"))
    sigs = {c.name: qa.signature(c) for c in clips}
    pos, neg = [], []
    for c in clips:
        for tag, vf in [("recode", "null"), ("graded", "eq=saturation=0.6:gamma=1.15,hue=h=12"),
                        ("reframed", "crop=iw*0.94:ih*0.94,scale=1080:1920")]:
            v = variant(c, tmp / f"{c.stem}_{tag}.mp4", vf)
            d = qa.compare(sigs[c.name], qa.signature(v))
            pos.append({"clip": c.stem, "variant": tag, **d, "detected_same": qa.is_same_shot(d)})
    names = list(sigs)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            d = qa.compare(sigs[names[i]], sigs[names[j]])
            neg.append({"a": names[i], "b": names[j], **d, "detected_same": qa.is_same_shot(d)})
    rep = {"thresholds": qa.THRESH,
           "true_positive_rate": sum(p["detected_same"] for p in pos) / max(len(pos), 1),
           "false_positive_rate": sum(n["detected_same"] for n in neg) / max(len(neg), 1),
           "positives": pos, "negatives": neg,
           "note": "5 clips muy distintos entre sí: la tasa de falsos positivos aquí es optimista. Recalibrar con "
                   "pares difíciles (mismo escenario, distinto plano) cuando existan episodios del mismo acto."}
    Path(report).parent.mkdir(parents=True, exist_ok=True)
    Path(report).write_text(json.dumps(rep, indent=2, ensure_ascii=False))
    print(json.dumps({k: rep[k] for k in ("true_positive_rate", "false_positive_rate")}))
    return rep


if __name__ == "__main__":
    main(*sys.argv[1:])
