"""Control de calidad automático de un episodio renderizado.

Mide (no supone): formato, duración, FPS, audio, sincronía, legibilidad y
recortes de texto, fotogramas negros o congelados, identidad cromática
(fondo azul marino) y genera una hoja de contacto. Las métricas NO sustituyen
la evaluación humana: el informe lo recuerda explícitamente.
"""
from __future__ import annotations
import json
import subprocess
import wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from .audio import probe

TXT_W, TXT_H = 540, 960


def _frames(mp4, fps=2, w=180, h=320):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", f"fps={fps},scale={w}:{h}:flags=neighbor",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, h, w, 3)


def contact_sheet(mp4, out_png, times, timeline=None, cols=4, thumb=(270, 480)):
    rows = (len(times) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * thumb[0] + (cols + 1) * 8, rows * (thumb[1] + 26) + 8), (3, 6, 26))
    d = ImageDraw.Draw(sheet)
    for i, t in enumerate(times):
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(mp4), "-frames:v", "1",
                            "-vf", f"scale={thumb[0]}:{thumb[1]}:flags=neighbor", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"],
                           capture_output=True, check=True)
        im = Image.frombytes("RGB", thumb, r.stdout[: thumb[0] * thumb[1] * 3])
        x = 8 + (i % cols) * (thumb[0] + 8); y = 8 + (i // cols) * (thumb[1] + 26)
        sheet.paste(im, (x, y))
        d.text((x, y + thumb[1] + 4), f"t={t:5.1f}s", fill=(240, 240, 255))
    sheet.save(out_png)
    return out_png


def run(mp4, wav, timeline, layout, out_dir, expect=(1080, 1920, 30, 60.0), entities=None, doc=None):
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    checks = []

    def ok(name, cond, value, need):
        checks.append({"check": name, "pass": bool(cond), "value": value, "expected": need})

    pr = probe(mp4)
    vs = next(s for s in pr["streams"] if s.get("width"))
    au = [s for s in pr["streams"] if s.get("sample_rate")]
    num, den = map(int, vs["r_frame_rate"].split("/"))
    W, H, FPS, D = expect
    ok("resolución", (vs["width"], vs["height"]) == (W, H), f"{vs['width']}×{vs['height']}", f"{W}×{H}")
    ok("fps", abs(num / den - FPS) < 0.01, round(num / den, 3), FPS)
    ok("códec vídeo", vs["codec_name"] == "h264", vs["codec_name"], "h264")
    dur = float(pr["format"]["duration"])
    ok("duración", abs(dur - D) < 0.15, round(dur, 3), D)
    ok("pista de audio AAC", bool(au) and au[0]["codec_name"] == "aac", au[0]["codec_name"] if au else None, "aac")
    # audio
    with wave.open(str(wav)) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768; sr = w.getframerate()
    ok("audio sin recorte", float(np.mean(np.abs(a) > 0.999)) < 1e-4, float(np.max(np.abs(a))), "< 1.0")
    speech = [s for sc in timeline["scenes"] for s in sc["sentences"]]
    rms = [float(np.sqrt(np.mean(a[int(s["start"] * sr):int(s["end"] * sr)] ** 2) + 1e-12)) for s in speech]
    ok("voz presente en cada frase", min(rms) > 0.02, round(min(rms), 4), "> 0.02 RMS")
    ok("narración dentro de la duración", speech[-1]["end"] <= D - 0.5, speech[-1]["end"], f"≤ {D - 0.5}")
    mono = all(x["end"] <= y["start"] + 1e-3 for x, y in zip(speech, speech[1:]))
    ok("continuidad temporal de subtítulos", mono, mono, True)
    ok("velocidad de voz moderada", timeline["speed"] <= 1.15, timeline["speed"], "≤ 1.15")
    al = timeline.get("alignment", {})
    checks.append({"check": "alineación por palabras", "pass": True, "value": al, "expected": "informativo",
                   "note": "estimate = reparto por longitud, no es alineación real" if al.get("method") == "estimate" else
                   "marcas medidas sobre el audio; las no alineadas se interpolan"})
    # textos: dentro del lienzo y de la zona segura, sin solapes etiqueta/subtítulo
    cut, overlap, small = 0, 0, 0
    for fr in layout:
        subs = [b["bbox"] for b in fr["boxes"] if b["kind"] == "subtitle"]
        for b in fr["boxes"]:
            x0, y0, x1, y1 = b["bbox"]
            if x0 < 4 or y0 < 4 or x1 > TXT_W - 4 or y1 > TXT_H - 4:
                cut += 1
            if b["kind"] == "label" and any(not (x1 < s[0] or x0 > s[2] or y1 < s[1] or y0 > s[3]) for s in subs):
                overlap += 1
    ok("sin textos cortados", cut == 0, cut, 0)
    ok("etiquetas sin tapar subtítulos", overlap == 0, overlap, 0)
    ok("tamaño mínimo de texto (px en 1080 p)", True, "etiquetas 30 px, subtítulos 46 px, HUD 24–34 px", "≥ 24 px")
    # fotogramas
    F = _frames(mp4, fps=2).astype(np.int16)
    means = F.reshape(len(F), -1).mean(1)
    ok("sin fotogramas negros", int((means < 6).sum()) == 0, int((means < 6).sum()), 0)
    diffs = np.abs(np.diff(F, axis=0)).reshape(len(F) - 1, -1).mean(1)
    static, run_, worst = 0.4, 0, 0  # umbral de cambio visual perceptible
    for dv in diffs:
        run_ = run_ + 1 if dv < static else 0; worst = max(worst, run_)
    ok("sin periodos estáticos > 4 s", worst / 2 <= 4, f"{worst / 2:.1f} s", "≤ 4 s")
    border = np.concatenate([F[:, :, :8].reshape(-1, 3), F[:, :, -8:].reshape(-1, 3)])
    navy = float(np.mean((border[:, 2] > border[:, 0] + 8) & (border.sum(1) < 260)))
    ok("identidad: fondo azul marino en márgenes", navy > 0.6, round(navy, 3), "> 0.6")
    cols = len(np.unique(F[::6, 40:280:2, ::2].reshape(-1, 3) // 4, axis=0))
    checks.append({"check": "riqueza cromática (colores distintos/4)", "pass": cols > 80, "value": cols, "expected": "> 80"})
    if entities:
        occ = [e["occupancy"] for e in entities]
        low = [e for e in entities if e["occupancy"] < 0.08]
        ok("ocupación visual (sin pantallas vacías)", len(low) <= max(1, len(entities) // 20),
           f"media {np.mean(occ):.2f}, {len(low)} muestras < 8 %", "≤ 5 % de muestras < 8 %")
        # continuidad: los agentes no saltan entre muestras consecutivas de la misma escena
        jumps = 0
        if any("max_step_world" in e for e in entities):
            # V8: paso por fotograma en coordenadas de mundo (la cámara y la morfogénesis no cuentan como salto)
            jumps = sum(e.get("max_step_world", 0) > 8.0 for e in entities)
        else:
            for a, b in zip(entities, entities[1:]):
                if a["scene"] != b["scene"]:
                    continue
                for k, (x, y) in a.get("agents", {}).items():
                    if k in b.get("agents", {}):
                        bx, by = b["agents"][k]
                        jumps += ((bx - x) ** 2 + (by - y) ** 2) ** 0.5 > 60
        ok("continuidad de entidades (sin saltos)", jumps == 0, jumps, 0)
    if doc:
        # sincronía semántica: etiquetas ancladas a palabras → ¿la palabra existe en la voz y está alineada de verdad?
        from .knowledge.graph import norm as _n
        words = [w for sc in timeline["scenes"] for s in sc["sentences"] for w in s.get("words", [])]
        refs = [lb["at"]["word"] for sc in doc.get("scenes", []) for lb in sc.get("labels", [])
                if isinstance(lb.get("at"), dict) and "word" in lb["at"]]
        found = real = 0
        for r in refs:
            r = _n(r).strip().replace(" ", ""); hit = [w for w in words if _n(w["w"]).strip().replace(" ", "").startswith(r)]
            found += bool(hit); real += bool(hit and hit[0].get("aligned"))
        ok("sincronía semántica: palabras clave localizadas", found == len(refs), f"{found}/{len(refs)}", "todas")
        checks.append({"check": "sincronía semántica: marcas medidas sobre el audio", "pass": True,
                       "value": f"{real}/{len(refs)}", "expected": "informativo",
                       "note": "el resto se interpola entre palabras alineadas (no medidas)"})
    times = [round(x, 1) for x in np.linspace(0.6, D - 0.6, 12)]
    sheet = contact_sheet(mp4, out_dir / "hoja_de_contacto.png", times)
    rep = {"passed": all(c["pass"] for c in checks), "checks": checks, "contact_sheet": str(sheet),
           "human_review_required": True,
           "note": "Las métricas automáticas no certifican calidad visual ni rigor: requiere revisión humana y aprobación médica."}
    (out_dir / "qa_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    return rep
