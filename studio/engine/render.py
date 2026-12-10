"""Compositor del episodio: mundo pixel art (×escala nearest neighbor) + rejilla de
texto pixelada (HUD, etiquetas, subtítulos) + transiciones tramadas → FFmpeg.

Resolución nativa del arte: 360×640 → ×3 = 1080×1920.
Rejilla de texto: 540×960 sin antialiasing → ×2 = 1080×1920 (texto de píxel nítido).
"""
from __future__ import annotations
import functools
import math
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from .palette import SERIES, TEXT, MUTED, get, hex2rgb
from .pixel import bayer, ease
from .scene import SceneRuntime

ART_W, ART_H = 360, 640
TXT_W, TXT_H = 540, 960
SAFE = {"x0": 14, "x1": TXT_W - 14, "y_hud": 78, "y_sub": 772}  # zona de animación entre HUD y subtítulos

FONT_DIRS = ["/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/truetype/liberation", "/usr/share/fonts/TTF"]


@functools.lru_cache(maxsize=32)
def font(kind, size):
    names = {"bold": ["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"],
             "mono": ["DejaVuSansMono-Bold.ttf", "LiberationMono-Bold.ttf"],
             "reg": ["DejaVuSans.ttf", "LiberationSans-Regular.ttf"]}[kind]
    for d in FONT_DIRS:
        for n in names:
            p = Path(d) / n
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default(size)


def wrap(text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if f.getlength(t) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    return lines + ([cur] if cur else [])


class Episode:
    """Reproductor determinista de un documento BioScene sincronizado con su narración."""

    def __init__(self, doc, timeline, fps=30):
        self.doc, self.tl, self.fps = doc, timeline, fps
        self.T = timeline["duration"]
        self.scenes = doc["scenes"]
        meta = doc["meta"]
        self.series = SERIES.get(meta["series"], {"name": meta["series"].upper(), "accent": "#ffb48a"})
        self.accent = hex2rgb(self.series["accent"])
        self.rts: dict[int, SceneRuntime] = {}
        res = doc.get("output", {}).get("internal", [ART_W, ART_H])
        self.aw, self.ah = int(res[0]), int(res[1])
        if 1080 % self.aw or self.ah * 1080 // self.aw != 1920:
            raise ValueError(f"resolución interna {self.aw}×{self.ah} no escala por entero a 1080×1920")
        self.scale = 1080 // self.aw
        self.layout_log = []  # cajas de texto dibujadas (para QA de recortes)
        self.words = [w for sc in timeline["scenes"] for s in sc["sentences"] for w in s.get("words", [])]
        self.subs = [s for sc in timeline["scenes"] for s in sc["sentences"]]

    def trans(self, k):
        tr = self.scenes[k].get("transition", {"type": "dither", "duration": 0.6}) if k > 0 else {"type": "cut", "duration": 0}
        return tr.get("type", "dither"), tr.get("duration", 0.6)

    def scene_at(self, t):
        k = 0
        for i, s in enumerate(self.tl["scenes"]):
            if s["start"] <= t + 1e-9:
                k = i
        return k

    def runtime(self, k):
        if k not in self.rts:
            _, d = self.trans(k)
            t0 = self.tl["scenes"][k]["start"] - d / 2
            prev = self.rts.get(k - 1)
            if prev is None and k > 0 and any(e.get("from_previous") for e in self.scenes[k].get("entities", [])):
                prev = self.runtime(k - 1)
            if prev is not None:
                prev.advance(t0)
            self.rts[k] = SceneRuntime(self.doc, k, self.tl["scenes"][k], prev=prev, t0=t0, size=(self.aw, self.ah), fps=self.fps)
            for j in [j for j in self.rts if j < k - 1]:
                del self.rts[j]  # libera memoria
        return self.rts[k]

    # --------------------------------------------------------------- mundo
    def world(self, t):
        k = self.scene_at(t)
        nxt = k + 1 if k + 1 < len(self.scenes) else None
        labels = []
        if nxt is not None:
            typ, d = self.trans(nxt)
            s1 = self.tl["scenes"][nxt]["start"]
            if t >= s1 - d / 2 and d > 0:
                k, nxt = k, nxt
            else:
                nxt = None
        if nxt is None:
            typ, d = self.trans(k)
            s0 = self.tl["scenes"][k]["start"]
            if k > 0 and t < s0 + d / 2 and d > 0:
                nxt, k = k, k - 1
        if nxt is None:
            img, v, labels = self.runtime(k).draw(t)
            return img, labels, k
        typ, d = self.trans(nxt)
        s1 = self.tl["scenes"][nxt]["start"]
        u = ease((t - (s1 - d / 2)) / d, "inout")
        a, _, la = self.runtime(k).draw(t)
        b, _, lb = self.runtime(nxt).draw(t)
        A, B = np.array(a), np.array(b)
        if typ == "cut":
            m = np.zeros(A.shape[:2], bool) if u < 0.5 else np.ones(A.shape[:2], bool)
        elif typ == "section":  # plano de corte que barre el campo: dorsal → ventral
            y = int(u * (self.ah + 8)) - 4
            m = np.zeros(A.shape[:2], bool); m[:max(0, y)] = True
            out = np.where(m[..., None], B, A)
            out[max(0, y - 1):max(0, y + 2)] = np.array(self.accent, np.uint8)
            return Image.fromarray(out), (lb if u > 0.5 else la), (nxt if u > 0.5 else k)
        elif typ == "iris":
            yy, xx = np.mgrid[0:self.ah, 0:self.aw]
            m = np.hypot(xx - self.aw / 2, yy - self.ah / 2) < u * self.aw * 1.12
        else:
            m = bayer(self.aw, self.ah) < u
        out = np.where(m[..., None], B, A)
        return Image.fromarray(out), (lb if u > 0.5 else la), (nxt if u > 0.5 else k)

    # --------------------------------------------------------------- texto
    def _hud(self, d, t, k):
        acc = self.accent
        nv = get("navy")[0] + (255,)
        d.rectangle([0, 0, TXT_W, 70], fill=nv)  # banda de legibilidad con borde tramado
        for x in range(0, TXT_W, 2):
            for y in (71, 73, 75):
                if (x // 2 + y) % 2 == 0 or y == 71:
                    d.point((x + (y // 2) % 2, y), fill=nv)
        meta = self.doc["meta"]
        f1, f2, f3 = font("mono", 13), font("mono", 12), font("bold", 17)
        chip = self.series["name"]
        w = f1.getlength(chip) + 14
        d.rectangle([14, 14, 14 + w, 32], fill=acc)
        d.text((21, 16), chip, font=f1, fill=get("navy")[0])
        info = f"{meta.get('unit', '')}  ·  EP {meta['episode']:02d}"
        d.text((22 + w, 17), info, font=f2, fill=MUTED, stroke_width=1, stroke_fill=get("navy")[0])
        a = ease(t / 0.8)
        topic = meta["topic"][: int(len(meta["topic"]) * a) + (1 if a > 0 else 0)]
        d.text((14, 40), topic, font=f3, fill=TEXT, stroke_width=1, stroke_fill=get("navy")[0])
        self._log("hud", d, (14, 40), topic, f3)
        hud = self.scenes[k].get("hud", {})
        y = 60
        x = 14
        for key, col in (("stage", acc), ("scale", (120, 210, 255))):
            if hud.get(key):
                txt = hud[key].upper(); fw = f2.getlength(txt) + 10
                d.rectangle([x, y, x + fw, y + 14], outline=col)
                d.text((x + 5, y + 1), txt, font=f2, fill=col)
                x += fw + 6

    def _log(self, kind, d, xy, text, f):
        b = d.textbbox(xy, text, font=f)
        self.layout_log.append({"kind": kind, "bbox": b, "text": text})

    def _labels(self, d, labels, world_draw):
        f = font("bold", 15)
        placed = []
        ro_slots = {"down": SAFE["y_sub"] - 40, "up": SAFE["y_hud"] + 10}
        for lb in [x for x in labels if x["style"] == "readout"]:  # paneles de lectura fijos (no tapan la anatomía)
            fr = font("bold", 16); txt = lb["text"]; fw = fr.getlength(txt) + 20
            x = (TXT_W - fw) / 2; y = ro_slots.get(lb["side"], ro_slots["down"])
            d.rectangle([x, y, x + fw, y + 28], fill=get("navy")[0] + (255,), outline=self.accent + (255,))
            d.rectangle([x, y, x + 5, y + 28], fill=self.accent + (255,))
            d.text((x + 12, y + 5), txt, font=fr, fill=self.accent if lb["side"] == "down" else TEXT)
            self._log("label", d, (x, y), txt, fr); self.layout_log[-1]["bbox"] = (x, y, x + fw, y + 28)
            placed.append((x, y, x + fw, y + 28))
        labels = [x for x in labels if x["style"] != "readout"]
        for lb in labels:
            ax, ay = lb["anchor"]
            tx_, ty_ = ax * TXT_W / self.aw, ay * TXT_H / self.ah
            n = len(lb["text"]) if lb["style"] == "readout" else int(min(len(lb["text"]), max(0, lb["age"]) * 40))
            if n <= 0 or lb["left"] < 0:
                continue
            text = lb["text"][:n]
            fw = f.getlength(lb["text"]) + 12
            side = lb["side"]
            dx = {"left": -fw - 30, "right": 30, "up": -fw / 2, "down": -fw / 2}[side]
            dy = {"left": -12, "right": -12, "up": -46, "down": 24}[side]
            x = min(max(SAFE["x0"], tx_ + dx), SAFE["x1"] - fw)
            y = min(max(SAFE["y_hud"] + 22, ty_ + dy), SAFE["y_sub"] - 30)
            for (px0, py0, px1, py1) in placed:  # evita solapes verticales
                if x < px1 and x + fw > px0 and y < py1 and y + 24 > py0:
                    y = py1 + 4
            placed.append((x, y, x + fw, y + 24))
            col = {"name": TEXT, "evidence": (255, 216, 80), "process": (140, 240, 200), "alert": (255, 140, 60),
                   "readout": self.accent}[lb["style"]]
            # línea guía en la rejilla del arte (píxel nativo)
            ex, ey = (x + (fw if side == "left" else 0)) * self.aw / TXT_W, (y + 12) * self.ah / TXT_H
            world_draw.line([(ax, ay), (ex, ey)], fill=col, width=1)
            world_draw.rectangle([ax - 1, ay - 1, ax + 1, ay + 1], fill=col)
            d.rectangle([x, y, x + fw, y + 24], fill=get("navy")[0] + (255,), outline=col + (255,))
            if lb["style"] == "evidence":
                d.rectangle([x, y, x + 4, y + 24], fill=col + (255,))
            d.text((x + 7, y + 3), text, font=f, fill=col)
            self._log("label", d, (x + 7, y + 3), lb["text"], f)
            self.layout_log[-1]["bbox"] = (x, y, x + fw, y + 24)

    def _subtitles(self, d, t):
        cur = next((s for s in self.subs if s["start"] - 0.05 <= t < s["end"] + 0.35), None)
        if not cur:
            return
        f = font("bold", 23)
        lines = wrap(cur["text"], f, SAFE["x1"] - SAFE["x0"] - 28)[:4]
        lh = 30
        y0 = SAFE["y_sub"] + 6 + (4 - len(lines)) * lh // 2
        d.rectangle([SAFE["x0"], y0 - 10, SAFE["x1"], y0 + lh * len(lines) + 6], fill=get("navy")[0] + (255,),
                    outline=self.accent + (255,))
        words = cur.get("words") or []
        wi = 0
        for k, ln in enumerate(lines):
            x = (TXT_W - f.getlength(ln)) / 2
            for w in ln.split(" "):
                col = MUTED
                if wi < len(words):
                    ww = words[wi]
                    if ww["start"] <= t:
                        col = TEXT if ww["end"] < t else self.accent
                elif cur["start"] <= t:
                    col = TEXT
                d.text((x, y0 + lh * k), w, font=f, fill=col)
                x += f.getlength(w + " "); wi += 1
            self._log("subtitle", d, ((TXT_W - f.getlength(ln)) / 2, y0 + lh * k), ln, f)

    def _footer(self, d, t):
        seg = 30; done = int(seg * t / self.T); y = TXT_H - 24
        sw = (SAFE["x1"] - SAFE["x0"]) / seg
        for i in range(seg):
            x0 = SAFE["x0"] + i * sw
            d.rectangle([x0, y, x0 + sw - 3, y + 6], fill=(self.accent if i < done else (40, 52, 100)) + (255,))
        if not getattr(self, "_wm", None):
            from studio import brand
            b = self.doc.get("brand")
            self._wm = ("no",) if b is False or not brand.config(b or None)["watermark"]["enabled"] else ("si",)
        if self._wm == ("no",):  # con la marca de agua corporativa activa, la marca la pone studio/brand
            d.text((SAFE["x0"], y - 22), "8bitsMedicine", font=font("mono", 13), fill=MUTED)
        o = self.tl.get("outro_start")
        if o and t >= o:  # cierre de marca
            a = ease((t - o) / 0.6)
            msg = self.doc.get("cta", "Sigue a @8bitsMedicine")
            f = font("bold", 22); w = f.getlength(msg) + 24
            x = (TXT_W - w) / 2; yy = SAFE["y_sub"] - 50 - (1 - a) * 20
            d.rectangle([x, yy, x + w, yy + 34], fill=self.accent + (255,))
            d.text((x + 12, yy + 5), msg, font=f, fill=get("navy")[0])

    def entity_report(self, t, low):
        """Registro de entidades visibles y ocupación visual del fotograma (para QA)."""
        k = self.scene_at(t); rt = self.rts.get(k)
        nv = np.array(get("navy")[:4], np.int16)
        a = np.asarray(low).astype(np.int16)
        bg = np.zeros(a.shape[:2], bool)
        for c in nv:
            bg |= (np.abs(a - c).sum(2) < 6)
        rep = {"t": round(t, 2), "scene": self.scenes[k]["id"], "occupancy": round(1 - float(bg.mean()), 3)}
        if rt is not None:
            rep["agents"] = {a_.id: [round(a_.x, 1), round(a_.y, 1)] for a_ in rt.sim.agents if a_.alive}
            rep["structures"] = [s["id"] for s in rt.structs if not rt.params(s["id"], t).get("hidden")]
        return rep

    # --------------------------------------------------------------- fotograma
    def frame(self, t, scale=None):
        scale = scale or self.scale
        world, labels, k = self.world(t)
        wd = ImageDraw.Draw(world)
        ov = Image.new("RGBA", (TXT_W, TXT_H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov); d.fontmode = "1"  # texto sin antialiasing: píxeles reales
        self.layout_log = []
        self._labels(d, labels, wd)
        self._hud(d, t, k)
        self._subtitles(d, t)
        self._footer(d, t)
        arr = np.asarray(world)
        big = np.repeat(np.repeat(arr, scale, 0), scale, 1)
        base = Image.fromarray(big)
        out_w, out_h = self.aw * scale, self.ah * scale
        ovb = ov.resize((out_w, out_h), Image.NEAREST)
        base.paste(ovb, (0, 0), ovb.getchannel("A").point(lambda a: 255 if a > 127 else 0))
        return base, world


def make_episode(doc, timeline, fps=30):
    """Fábrica: BioScene con engine = "cine" usa el motor cinematográfico V8; el resto, el motor V6/V7."""
    if doc.get("engine") == "cine":
        from ..cine.episode import CineEpisode
        return CineEpisode(doc, timeline, fps=fps)
    return Episode(doc, timeline, fps=fps)


def _encode_args(quality):
    if quality == "final":
        # V8: perfil cinematográfico CRF 16 (rango pedido 14–17); el píxel duro sufre con CRF altos
        return ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-tune", "animation", "-profile:v", "high",
                "-pix_fmt", "yuv420p"]
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p"]


def render_chunk(doc, timeline, quality, f0, f1, path, frames_dir=None, frame_every=None):
    """Renderiza los fotogramas [f0, f1) en un MP4 sin audio. Proceso independiente:
    reconstruye el episodio y avanza la simulación (sin dibujar) hasta f0 → determinista."""
    import resource, time as _t
    fps = 30 if quality == "final" else 15
    ep = make_episode(doc, timeline, fps=fps)
    W, H = (1080, 1920) if quality == "final" else (540, 960)
    tmp = str(path) + ".part.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
           "-i", "pipe:0", *_encode_args(quality), "-an", tmp]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    layout, entlog, t0 = [], [], _t.time()
    try:
        for i in range(f0, f1):
            t = i / fps
            img, low = ep.frame(t)
            if quality != "final":
                img = img.resize((W, H), Image.NEAREST)
            if frames_dir and frame_every and i % max(1, int(frame_every * fps)) == 0:
                Path(frames_dir).mkdir(parents=True, exist_ok=True)
                img.save(Path(frames_dir) / f"f_{t:06.2f}.png"); low.save(Path(frames_dir) / f"art_{t:06.2f}.png")
            if i % fps == 0:
                layout.append({"t": t, "boxes": ep.layout_log})
                entlog.append(ep.entity_report(t, low))
            ff.stdin.write(img.tobytes())
    finally:
        ff.stdin.close(); rc = ff.wait()
    if rc:
        raise RuntimeError(f"ffmpeg terminó con código {rc} (segmento {f0}-{f1})")
    Path(tmp).rename(path)
    return {"layout": layout, "entities": entlog, "seconds": _t.time() - t0,
            "maxrss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, "frames": f1 - f0}


def render_video(doc, timeline, audio_path, out_path, quality="final", log=print, frames_dir=None, frame_every=None,
                 workers=None, chunk_seconds=10.0):
    """Render paralelo por segmentos con puntos de recuperación.
    Cada segmento de `chunk_seconds` se guarda en <salida>.chunks/; si el proceso se interrumpe
    (p. ej., Colab se desconecta) la siguiente ejecución reutiliza los segmentos ya terminados.
    quality: 'final' (1080×1920·30 fps·CRF 18) o 'preview' (540×960·15 fps)."""
    import hashlib, json as _j, os, time as _t
    from concurrent.futures import ProcessPoolExecutor
    fps = 30 if quality == "final" else 15
    T = timeline["duration"]; n = int(round(T * fps))
    src = "".join(sorted(p_.read_text() for d_ in (Path(__file__).parent, Path(__file__).parent.parent / "cine")
                         for p_ in d_.glob("*.py")))  # cambios del motor invalidan la caché
    key = hashlib.sha1(_j.dumps([doc, timeline, quality, hashlib.sha1(src.encode()).hexdigest()], sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:10]
    cdir = Path(str(out_path) + ".chunks") / key; cdir.mkdir(parents=True, exist_ok=True)
    step = int(chunk_seconds * fps)
    jobs = [(f0, min(n, f0 + step), cdir / f"c_{f0:06d}.mp4") for f0 in range(0, n, step)]
    workers = workers or max(1, min(len(jobs), (os.cpu_count() or 2)))
    t0 = _t.time(); results = {}
    todo = [j for j in jobs if not j[2].exists() or not (cdir / (j[2].name + ".json")).exists()]
    if len(todo) < len(jobs):
        log(f"[video] reanudando: {len(jobs) - len(todo)}/{len(jobs)} segmentos ya renderizados")
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(render_chunk, doc, timeline, quality, f0, f1, p, frames_dir, frame_every): (f0, p) for f0, f1, p in todo}
        for fu in futs:
            f0, p = futs[fu]; r = fu.result()
            (cdir / (p.name + ".json")).write_text(_j.dumps(r), encoding="utf-8")
            log(f"[video] segmento {f0 / fps:5.1f}s listo ({r['frames'] / max(1e-6, r['seconds']):.1f} fps/proceso)")
    for f0, f1, p in jobs:
        results[f0] = _j.loads((cdir / (p.name + ".json")).read_text(encoding="utf-8"))
    lst = cdir / "list.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for _, _, p in jobs), encoding="utf-8")
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(audio_path),
           "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
           "-af", "loudnorm=I=-14:TP=-1.5", "-t", f"{T:.3f}", "-movflags", "+faststart", str(out_path)]
    subprocess.run(cmd, check=True)
    wall = _t.time() - t0
    layout = [x for f0 in sorted(results) for x in results[f0]["layout"]]
    ents = [x for f0 in sorted(results) for x in results[f0]["entities"]]
    perf = {"frames": n, "workers": workers, "wall_seconds": round(wall, 1),
            "fps_effective": round(n / wall, 2) if todo else None,
            "cpu_seconds_render": round(sum(r["seconds"] for r in results.values()), 1),
            "max_rss_mb_per_worker": round(max(r["maxrss_mb"] for r in results.values()), 1),
            "file_mb": round(Path(out_path).stat().st_size / 1e6, 2), "resumed_chunks": len(jobs) - len(todo)}
    return Path(out_path), layout, ents, perf
