"""Control temporal de una secuencia Blender (ruido/parpadeo) antes del render definitivo.

    python3 scripts/blender/ep00_control_temporal.py <dir_plano> [fps]
Mide, entre fotogramas consecutivos:
- parpadeo: |media de luminancia(k) - media(k-1)|, en % del rango (la iluminación global no debe saltar);
- ruido temporal: residuo frente a la mediana de 3 fotogramas (media absoluta), en niveles de 8 bits.
Escribe control_temporal.json y prueba.mp4. Umbrales orientativos: parpadeo < 0,5 %, ruido < 2,0 niveles.
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
d = Path(sys.argv[1]); fps = int(sys.argv[2]) if len(sys.argv) > 2 else 24
fs = sorted(p for p in d.glob("[0-9]*.png") if not p.name.endswith(".tmp.png"))
Y = [np.asarray(Image.open(p).convert("L"), np.float32) for p in fs]
m = np.array([y.mean() for y in Y]); flick = np.abs(np.diff(m)) / 255 * 100
res = [float(np.mean(np.abs(Y[k] - np.median(np.stack(Y[k - 1:k + 2]), 0)))) for k in range(1, len(Y) - 1)]
r = {"fotogramas": len(fs), "parpadeo_pct_max": round(float(flick.max()), 3) if len(flick) else 0,
     "parpadeo_pct_medio": round(float(flick.mean()), 3) if len(flick) else 0,
     "ruido_temporal_niveles": round(float(np.mean(res)), 3) if res else 0}
r["veredicto"] = "estable" if r["parpadeo_pct_max"] < 0.5 and r["ruido_temporal_niveles"] < 2.0 else "revisar"
(d / "control_temporal.json").write_text(json.dumps(r, indent=1, ensure_ascii=False)); print(json.dumps(r, ensure_ascii=False))
subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(fps), "-pattern_type", "glob", "-i", str(d / "[0-9]*[0-9].png"),
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(d / "prueba.mp4")], check=False)
