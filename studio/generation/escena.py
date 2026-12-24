"""Ensambla los planos generados de una escena en un proyecto .videoscope.json que se abre en el editor.

    python -m studio.generation.escena projects/videoscope/escena_piloto.json output/piloto --duracion 30
Espera <carpeta>/final/<id>.mp4 y, si hay diálogo, <carpeta>/<id>.wav con <id>.voz.json.
"""
from __future__ import annotations
import argparse
import base64
import json
import subprocess
from pathlib import Path

import numpy as np

from .. import audio as _audio

SR = 24000


def _data(p, mime):
    return f"data:{mime};base64," + base64.b64encode(Path(p).read_bytes()).decode()


def ambiente(dur, salida, golpes=()):
    """Tono de habitación nocturna, zumbido de lámpara y un acorde grave, sintetizados. `golpes`: segundos en que la llave toca la mesa."""
    from scipy.signal import butter, sosfilt
    r = np.random.default_rng(4); n = int(dur * SR); t = np.arange(n) / SR
    sala = sosfilt(butter(2, [60, 480], "bandpass", fs=SR, output="sos"), r.standard_normal(n)); sala /= np.abs(sala).max()
    lampara = .5 * np.sin(2 * np.pi * 120 * t) + .3 * np.sin(2 * np.pi * 240 * t)
    lento = .5 - .5 * np.cos(2 * np.pi * t / max(dur, 1)); acorde = sum(np.sin(2 * np.pi * f * t + .8 * np.sin(2 * np.pi * .11 * t + i)) for i, f in enumerate((55, 82.4, 98, 130.8))) / 4
    a = .10 * sala + .006 * lampara + .22 * acorde * lento
    for g in golpes:
        m = int(g * SR); k = int(.5 * SR); e = np.arange(k) / SR
        x = sum(b * np.sin(2 * np.pi * f * e) * np.exp(-e * d) for f, b, d in ((2310, .5, 26), (3870, .35, 34), (5210, .2, 45), (190, .9, 60)))
        a[m:m + k] += .5 * x[: max(0, n - m)]
    f = int(.8 * SR); a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f)
    return _audio.write_wav(salida, np.clip(a, -.95, .95).astype(np.float32))


def ensamblar(escena, carpeta, duracion=30.0, grado=None):
    e = json.loads(Path(escena).read_text(encoding="utf-8")); c = Path(carpeta); media, shots = [], []
    base = duracion / len(e["planos"]); cuadros = [round(base * e["fps"])] * len(e["planos"]); cuadros[-1] = round(duracion * e["fps"]) - sum(cuadros[:-1]); golpes, t0 = [], 0
    for p, q in zip(e["planos"], cuadros):
        f = c / "final" / f"{p['id']}.mp4"; w = c / "final" / f"{p['id']}.webm"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-an", "-c:v", "libvpx-vp9", "-crf", "14", "-b:v", "0", "-row-mt", "1", "-cpu-used", "4", "-g", "24", str(w)], check=True)
        v = json.loads((c / f"{p['id']}.voz.json").read_text()) if p.get("dialogo") else {}
        s = {"m": len(media), "name": e["personajes"][p["habla"]]["nombre"] if p.get("habla") else "", "line": p.get("dialogo") or "", "action": p["clave"][:600], "scene": e["titulo"], "duration": q / e["fps"], "trim": p.get("entrada", 0),
             "transition": "cut", "camera": "fixed", "gesture": "still", "strength": .8, "size": 230, "mouth": [480, 252], "hand": [500, 415], "events": [], "visemes": v.get("visemes", []),
             "offset": p.get("inicio_voz", 0) if v else 0, "voice": _data(c / f"{p['id']}.wav", "audio/wav") if v else "", "voiceDuration": v.get("duration", 0), "grade": grado or {}}
        media.append(_data(w, "video/webm")); shots.append(s); golpes += [t0 + g for g in p.get("golpes", [])]; t0 += q / e["fps"]
    amb = ambiente(duracion, c / "ambiente.wav", golpes)
    d = {"version": 2, "name": e["titulo"], "script": "", "cast": {x["nombre"]: x["voz"] for x in e["personajes"].values()}, "settings": {"aspect": "h", "res": "720", "fps": str(e["fps"]), "format": "mp4", "subs": True, "loud": True},
         "media": media, "shots": shots, "items": [{"track": "music", "start": 0, "duration": duracion, "gain": -10, "data": _data(amb, "audio/wav"), "name": "Ambiente sintetizado"}]}
    f = c / "escena.videoscope.json"; f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8"); return f


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("escena"); a.add_argument("carpeta"); a.add_argument("--duracion", type=float, default=30); z = a.parse_args(); print(ensamblar(z.escena, z.carpeta, z.duracion))
