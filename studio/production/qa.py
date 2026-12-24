"""QA técnica automática de un entregable. Sólo comprueba lo verificable por máquina; la aprobación científica,
editorial y de dirección queda explícitamente pendiente (nunca se marca como aprobada aquí)."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np


def _probe(p):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                                   "stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,sample_rate,channels:format=duration",
                                   "-of", "json", str(p)], capture_output=True, text=True, check=True).stdout)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    return v, a, float(j["format"]["duration"])


def _filter_log(p, vf=None, af=None):
    cmd = ["ffmpeg", "-v", "info", "-nostats", "-i", str(p)]
    cmd += (["-vf", vf, "-an"] if vf else ["-af", af, "-vn"]) + ["-f", "null", "-"]
    return subprocess.run(cmd, capture_output=True, text=True).stderr


def loudness(p):
    log = _filter_log(p, af="ebur128=peak=true")
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", log); tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", log)
    return (float(i[-1]) if i else None), (float(tp[-1]) if tp else None)


def contact_sheet(p, out_png, n=8, width=1600):
    """Hoja de contacto: n fotogramas equiespaciados."""
    from PIL import Image
    v, _, T = _probe(p)
    W, H = int(v["width"]), int(v["height"]); tw = width // n; th = int(tw * H / W)
    sheet = Image.new("RGB", (tw * n, th), (8, 10, 14))
    for k in range(n):
        t = (k + 0.5) * T / n
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(p), "-frames:v", "1", "-vf", f"scale={tw}:{th}",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        if len(raw) == tw * th * 3:
            sheet.paste(Image.frombytes("RGB", (tw, th), raw), (k * tw, 0))
    sheet.save(out_png)
    return out_png


def check_delivery(d, plan):
    d = Path(d); lang = plan["lang"]; fails, warns, info = [], [], {}
    exp_T = plan["duration"]; W, H = plan["shots"][0]["spec"]["size"]; fps = plan["shots"][0]["fps"]
    for name in ("master_limpio.mp4", f"publicacion_{lang}.mp4"):
        p = d / name
        if not p.exists():
            fails.append(f"falta {name}"); continue
        v, a, T = _probe(p)
        r = v["r_frame_rate"].split("/"); f = float(r[0]) / float(r[1])
        info[name] = {"size": [v["width"], v["height"]], "fps": round(f, 3), "duration": round(T, 3), "pix_fmt": v.get("pix_fmt"),
                      "audio": bool(a)}
        if [v["width"], v["height"]] != [W, H]:
            fails.append(f"{name}: tamaño {v['width']}×{v['height']} ≠ {W}×{H}")
        if abs(f - fps) > 0.01:
            fails.append(f"{name}: fps {f} ≠ {fps}")
        if abs(T - exp_T) > max(0.15, 2.0 / fps):
            fails.append(f"{name}: duración {T:.2f} s ≠ {exp_T:.2f} s")
        if v.get("pix_fmt") != "yuv420p":
            fails.append(f"{name}: pix_fmt {v.get('pix_fmt')}")
        if not a:
            fails.append(f"{name}: sin audio")
    pub = d / f"publicacion_{lang}.mp4"
    if pub.exists():
        I, TP = loudness(pub); info["loudness_lufs"] = I; info["true_peak_dbfs"] = TP
        if I is not None and not (-16.5 <= I <= -12.0):
            warns.append(f"sonoridad {I} LUFS fuera de −14 ± 2")
        if TP is not None and TP > -0.5:
            fails.append(f"pico real {TP} dBFS > −0,5")
        bl = _filter_log(pub, vf="blackdetect=d=0.5:pix_th=0.06")
        blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", bl)
        info["black_segments"] = [[float(a), float(b)] for a, b in blacks]
        if blacks:
            warns.append(f"tramos negros ≥ 0,5 s: {info['black_segments']}")
        fr = _filter_log(pub, vf="freezedetect=n=0.0005:d=1.5")
        frozen = re.findall(r"freeze_start: ([\d.]+)", fr)
        info["frozen_starts"] = [float(x) for x in frozen]
        if frozen:
            warns.append(f"imagen congelada ≥ 1,5 s desde {info['frozen_starts']}")
        contact_sheet(pub, d / "hoja_contacto.png")
    srt = d / f"subtitulos_{lang}.srt"
    if srt.exists():
        cues = re.findall(r"(\d\d):(\d\d):(\d\d),(\d{3}) --> (\d\d):(\d\d):(\d\d),(\d{3})", srt.read_text(encoding="utf-8"))
        ends = [int(c[4]) * 3600 + int(c[5]) * 60 + int(c[6]) + int(c[7]) / 1000 for c in cues]
        if ends and max(ends) > exp_T + 0.05:
            fails.append("subtítulos más allá del final")
        info["subtitle_cues"] = len(cues)
    # fotogramas del máster: sin NaN ni fotogramas totalmente negros (muestra)
    for s in plan["shots"]:
        m = Path(d).parents[2] / "shots" / s["hash"] / "master"
        if m.exists():
            from PIL import Image
            for j in sorted({0, s["frames"] // 2, s["frames"] - 1}):
                f = m / f"f{j:05d}.png"
                if f.exists() and np.asarray(Image.open(f)).max() < 8:
                    fails.append(f"plano {s['id']}: fotograma {j} negro")
    return {"passed": not fails, "failures": fails, "warnings": warns, "info": info,
            "scope": "técnica (automática). Científica, editorial y de dirección: pendientes de revisión humana."}
