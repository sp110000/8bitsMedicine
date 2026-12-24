"""Capítulo 01 · QA técnica de un episodio entregado (automática; la aprobación científica y de dirección queda pendiente).

    python3 scripts/cap01_qa.py <NN> <trabajo>   → <trabajo>/qa_EPNN.json + hoja_contacto.png
Comprueba: formato (1080×1920, 24 fps, yuv420p, audio), sonoridad y pico real, tramos negros y congelados, subtítulos
(solapes, duración mínima, caracteres por segundo, longitud de línea, final dentro del vídeo) y contraste de rótulos
(relación WCAG texto/entorno inmediato, medida en fotogramas de cada plano: diferencia versión rotulada − limpia).
"""
import json, re, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio.production.qa import _probe, _filter_log, loudness, contact_sheet

CPS_MAX, LINEA_MAX, DUR_MIN, CONTRASTE_MIN = 21.0, 84, 0.7, 4.5


def _lum(rgb):
    c = rgb.astype(np.float32) / 255.0; c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def _frame(p, t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(p), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(1920, 1080, 3) if len(raw) == 1920 * 1080 * 3 else None


def contraste_rotulos(es, limpio, ts):
    """Relación de contraste del texto de los rótulos con su entorno inmediato (anillo de 6 px)."""
    out = []
    for t in ts:
        a, b = _frame(es, t), _frame(limpio, t)
        if a is None or b is None: continue
        d = np.abs(a.astype(int) - b.astype(int)).max(-1) > 40; La = _lum(a)
        txt = d & (La > 0.45)
        if txt.sum() < 200: continue
        m = Image.fromarray((txt * 255).astype(np.uint8)); ring = np.asarray(m.filter(ImageFilter.MaxFilter(13))) > 0
        ring &= ~np.asarray(m.filter(ImageFilter.MaxFilter(3))).astype(bool)
        lt, lb = float(np.median(La[txt])), float(np.median(La[ring]))
        out.append(round((max(lt, lb) + 0.05) / (min(lt, lb) + 0.05), 2))
    return out


def subtitulos(srt, T):
    tx = srt.read_text(encoding="utf-8"); bloques = [b for b in tx.strip().split("\n\n") if b.strip()]
    f = lambda h, m, s, ms: int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000
    cues = []
    for bl in bloques:
        ls = bl.strip().splitlines(); m = re.match(r"(\d\d):(\d\d):(\d\d),(\d{3}) --> (\d\d):(\d\d):(\d\d),(\d{3})", ls[1])
        cues.append((f(*m.groups()[:4]), f(*m.groups()[4:]), " ".join(ls[2:]), max(len(x) for x in ls[2:])))
    fails, warns = [], []
    for i, (a, b, s, lmax) in enumerate(cues):
        cps = len(s) / max(1e-3, b - a)
        if b - a < DUR_MIN: warns.append(f"subtítulo {i + 1}: {b - a:.2f} s (< {DUR_MIN} s)")
        if cps > CPS_MAX: warns.append(f"subtítulo {i + 1}: {cps:.1f} car/s (> {CPS_MAX})")
        if lmax > LINEA_MAX: warns.append(f"subtítulo {i + 1}: línea de {lmax} caracteres (> {LINEA_MAX}; el reproductor la parte)")
        if i and a < cues[i - 1][1] - 0.01: fails.append(f"subtítulos {i} y {i + 1} se solapan")
    if cues and cues[-1][1] > T + 0.05: fails.append("subtítulos más allá del final")
    return {"n": len(cues), "cps_max": round(max((len(c[2]) / max(1e-3, c[1] - c[0]) for c in cues), default=0), 1)}, fails, warns


def main(NN, W0):
    W0 = Path(W0); pub = W0 / f"BySP_EP{NN}_es_1080x1920_24fps.mp4"; fails, warns, info = [], [], {}
    v, a, T = _probe(pub); r = v["r_frame_rate"].split("/"); fps = float(r[0]) / float(r[1])
    info["formato"] = {"size": [v["width"], v["height"]], "fps": round(fps, 3), "dur_s": round(T, 2), "pix_fmt": v.get("pix_fmt"), "audio": bool(a)}
    if [v["width"], v["height"]] != [1080, 1920]: fails.append("tamaño ≠ 1080×1920")
    if abs(fps - 24) > 0.01: fails.append(f"fps {fps}")
    if v.get("pix_fmt") != "yuv420p": fails.append(f"pix_fmt {v.get('pix_fmt')}")
    if not a: fails.append("sin audio")
    I, TP = loudness(pub); info["lufs"], info["pico_real_dbfs"] = I, TP
    if I is not None and not (-16.5 <= I <= -12.0): warns.append(f"sonoridad {I} LUFS fuera de −14 ± 2")
    if TP is not None and TP > -0.5: fails.append(f"pico real {TP} dBFS > −0,5")
    bl = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", _filter_log(pub, vf="blackdetect=d=0.5:pix_th=0.06"))
    info["negros"] = [[float(x), float(y)] for x, y in bl]
    fz = re.findall(r"freeze_start: ([\d.]+)", _filter_log(pub, vf="freezedetect=n=0.0005:d=2.5")); info["congelados_desde"] = [float(x) for x in fz]
    if fz: warns.append(f"imagen fija ≥ 2,5 s desde {info['congelados_desde']} (revisar si es reposo intencionado)")
    s_info, f2, w2 = subtitulos(W0 / f"BySP_EP{NN}_es.srt", T); info["subtitulos"] = s_info; fails += f2; warns += w2
    con = {}
    for seg in sorted((W0 / "es").glob("E*.mp4")):
        _, _, Ts = _probe(seg); c = contraste_rotulos(seg, W0 / "limpio" / seg.name, [Ts * k for k in (0.35, 0.6, 0.85)])
        con[seg.stem] = c
        if c and min(c) < CONTRASTE_MIN: warns.append(f"{seg.stem}: contraste de rótulos {min(c)} < {CONTRASTE_MIN}:1")
    info["contraste_rotulos"] = con
    contact_sheet(pub, W0 / "hoja_contacto.png", n=10, width=2000)
    rep = {"episodio": f"EP{NN}", "passed": not fails, "failures": fails, "warnings": warns, "info": info,
           "scope": "técnica (automática). Científica, editorial y de dirección: pendientes de revisión humana."}
    (W0 / f"qa_EP{NN}.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1)); print(json.dumps(rep, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
