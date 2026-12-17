"""Ruta de render INDUSTRIAL de un plano: posproducción en GPU, escritura asíncrona, salida directa a MP4 por
segmentos (NVENC si existe; si no, libx264) o PNG, reparto entre varias GPU y recuperación de interrupciones.

    from studio.render.pipeline import render_plano, ensamblar
    render_plano(spec, out_root, salida="mp4"|"png", seg=48, worker=0, nworkers=1)   # un proceso por GPU
    ensamblar(spec, out_root, "final.mp4")                                              # concatena (+ rótulos)

Recuperación: el plano se divide en segmentos de `seg` fotogramas. Un segmento terminado es un archivo
`segs/s00003.mp4` (o sus PNG) escrito con renombrado atómico; un proceso lo reclama creando `segs/s00003.lock`
(mkdir atómico, latido por fotograma; un bloqueo sin latido > `lease_s` se considera abandonado). Si una sesión
se corta, se pierde como mucho el segmento en curso. Los procesos de varias GPU se reparten los segmentos así,
sin coordinador.

Perfiles: el MISMO spec con `internal_scale` 1,0 (Full HD nativo, máxima calidad) o < 1 (producción optimizada).
La carpeta de salida es el hash del plano + versión de esta ruta (no se mezcla con la ruta CPU clásica).
"""
from __future__ import annotations

import json
import os
import queue
import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

import numpy as np
from PIL import Image

from .. import worlds
from .shot import camera_at, shot_hash

PIPE_VERSION = "gpu-post-1"
_ENC = None


def encoder():
    """→ argumentos de vídeo de ffmpeg: NVENC (GPU) si funciona de verdad; si no, libx264. Misma calidad objetivo."""
    global _ENC
    if _ENC is None:
        nv = ["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "17", "-b:v", "0",
              "-profile:v", "high", "-pix_fmt", "yuv420p", "-g", "48", "-bf", "2"]
        try:
            r = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=256x256:d=0.2", *nv, "-f", "null", "-"],
                               capture_output=True, timeout=60)
            _ENC = ("h264_nvenc", nv) if r.returncode == 0 else None
        except Exception:
            _ENC = None
        if _ENC is None:
            _ENC = ("libx264", ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-g", "48"])
    return _ENC


def carpeta(spec, out_root):
    return Path(out_root) / shot_hash(dict(spec, _pipeline=PIPE_VERSION))


class _Escritor:
    """Hilo que recibe fotogramas RGB8 y los escribe (ffmpeg por tubería o PNG) sin parar el render."""

    def __init__(self, salida, dst, W, H, fps):
        self.q = queue.Queue(maxsize=6); self.err = None; self.salida = salida; self.dst = Path(dst); self.t_write = 0.0
        if salida == "mp4":
            self.tmp = self.dst.with_suffix(".part.mp4")
            self.p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                       "-r", str(fps), "-i", "-", *encoder()[1], "-movflags", "+faststart", str(self.tmp)],
                                      stdin=subprocess.PIPE)
        else:
            self.tmp = self.dst.with_name(self.dst.name + ".part"); self.tmp.mkdir(parents=True, exist_ok=True)
        self.h = threading.Thread(target=self._run, daemon=True); self.h.start()

    def _run(self):
        while True:
            it = self.q.get()
            if it is None:
                break
            i, img = it; a = time.time()
            try:
                if self.salida == "mp4":
                    self.p.stdin.write(img.tobytes())
                else:
                    Image.fromarray(img).save(self.tmp / f"f{i:05d}.png", compress_level=3)
            except Exception as e:      # noqa: BLE001
                self.err = e
            self.t_write += time.time() - a

    def put(self, i, img):
        if self.err:
            raise self.err
        self.q.put((i, img))

    def cerrar(self, ok=True):
        self.q.put(None); self.h.join()
        if self.salida == "mp4":
            self.p.stdin.close(); rc = self.p.wait()
            if ok and rc == 0 and not self.err:
                os.replace(self.tmp, self.dst)
            else:
                self.tmp.unlink(missing_ok=True)
        else:
            if ok and not self.err:
                if self.dst.exists():
                    shutil.rmtree(self.dst)
                os.replace(self.tmp, self.dst)
            else:
                shutil.rmtree(self.tmp, ignore_errors=True)
        if self.err:
            raise self.err


def _reclamar(lock, lease_s):
    try:
        os.mkdir(lock)
    except FileExistsError:
        hb = lock / "hb"
        if hb.exists() and time.time() - hb.stat().st_mtime < lease_s:
            return False
        if not hb.exists() and time.time() - lock.stat().st_mtime < lease_s:
            return False
        shutil.rmtree(lock, ignore_errors=True)         # bloqueo abandonado (sesión muerta)
        try:
            os.mkdir(lock)
        except FileExistsError:
            return False
    (lock / "owner").write_text(f"{socket.gethostname()}:{os.getpid()}:{os.environ.get('BYSP_EGL_DEVICE', '')}")
    (lock / "hb").touch()
    return True


def render_plano(spec, out_root, salida="mp4", seg=48, worker=0, nworkers=1, log=print, should_stop=None, lease_s=300):
    """Renderiza los segmentos pendientes que este proceso consiga reclamar. → informe del proceso."""
    from .post_gpu import GPUPost
    from .sdf_pbr import PBRRenderer
    t_ini = time.time()
    if int(spec.get("ss", 1)) != 1 or (spec.get("grade") or {}).get("outline"):
        raise ValueError("ruta GPU: requiere ss = 1 y sin outline (use la ruta CPU de shot.py)")
    out = carpeta(spec, out_root); sdir = out / "segs"; sdir.mkdir(parents=True, exist_ok=True)
    fps = float(spec.get("fps", 24)); n = int(round(float(spec["duration"]) * fps)); W, H = spec.get("size", [540, 960])
    isc = float(spec.get("internal_scale", 1.0)); RW, RH = max(16, int(round(W * isc))), max(16, int(round(H * isc)))
    (out / "spec.json").write_text(json.dumps(dict(spec, _pipeline=PIPE_VERSION), ensure_ascii=False, indent=1))
    nseg = -(-n // seg); ext = ".mp4" if salida == "mp4" else ""
    hecho = lambda k: (sdir / f"s{k:05d}{ext}").exists()  # noqa: E731
    orden = [k for k in range(nseg) if k % nworkers == worker] + [k for k in range(nseg) if k % nworkers != worker]
    rep = {"worker": worker, "gpu": os.environ.get("BYSP_EGL_DEVICE"), "segmentos": [], "times_s": {}, "post_s": {}}
    R = G = world = None; aux = bool(spec.get("labels"))
    for k in orden:
        if hecho(k) or (should_stop and should_stop()):
            continue
        lock = sdir / f"s{k:05d}.lock"
        if not _reclamar(lock, lease_s):
            continue
        if hecho(k):
            shutil.rmtree(lock, ignore_errors=True); continue
        if R is None:                                   # preparación de escena (una vez por proceso)
            a = time.time()
            world = worlds.build(spec["world"]["type"], spec["world"].get("params"))
            R = PBRRenderer(world.scene(), w=RW, h=RH, ss=1, steps=int(spec.get("steps", 180)), feature=world.FEATURE,
                            meters_per_unit=world.METERS_PER_UNIT, env=spec.get("env"), far=spec.get("far"),
                            trans_override=spec.get("transparency"), prepass=int(spec.get("prepass", 0)),
                            material_override=spec.get("material_override"))
            G = GPUPost(R, W, H); rep["preparacion_s"] = round(time.time() - a, 2); rep["gl"] = R.ctx.info["GL_RENDERER"]
        fr = range(k * seg, min(n, (k + 1) * seg))
        wr = _Escritor(salida, sdir / f"s{k:05d}{ext}", W, H, fps); ok = False
        try:
            for i in fr:
                a = time.time(); t = i / fps; tw = float(spec.get("t0", 0.0)) + t
                st = world.state(tw); world.apply(R, st); eye, tgt, fov, roll, up = camera_at(spec, world, st, t)
                lens = dict(spec.get("lens") or {})
                if lens.get("focus_on"):
                    fo = lens.pop("focus_on")
                    lens["focus"] = float(np.linalg.norm((np.asarray(tgt, float) if fo == "target" else world.anchors(st)[fo]) - eye))
                av = R.render(tw, eye, tgt, fov=fov, roll=roll, up=up, cut=spec.get("cut"), readback=False)
                b = time.time()
                img, _ = G.finish(av, lens=lens if lens.get("fstop") else None, grade=spec.get("grade"), frame=i)
                if aux:                                  # profundidad/material ¼ para la oclusión de rótulos
                    q = max(1, int(round(4 * isc))); A = np.frombuffer(R.fbo.read(components=4, dtype="f4", attachment=1),
                                                                     np.float32).reshape(RH, RW, 4)[::-1]
                    (out / "master" / "aux").mkdir(parents=True, exist_ok=True)
                    np.savez_compressed(out / "master" / "aux" / f"a{i:05d}.npz", depth=A[::q, ::q, 0].astype(np.float16),
                                        mat=A[::q, ::q, 1].astype(np.float16))
                wr.put(i, img); (lock / "hb").touch()
                rep["times_s"][i] = round(time.time() - a, 4); rep["post_s"][i] = round(time.time() - b, 4)
            ok = True
        finally:
            wr.cerrar(ok); shutil.rmtree(lock, ignore_errors=True)
        rep["segmentos"].append(k); rep.setdefault("escritura_s", 0.0); rep["escritura_s"] += round(wr.t_write, 3)
        log(f"[{spec.get('id')}] gpu={rep['gpu']} segmento {k + 1}/{nseg} listo")
    rep["pared_s"] = round(time.time() - t_ini, 2); rep["completo"] = all(hecho(k) for k in range(nseg)); rep["dir"] = str(out)
    rep["encoder"] = encoder()[0] if salida == "mp4" else "png"
    return rep


def ensamblar(spec, out_root, mp4, labels=True, salida="mp4"):
    """Segmentos → un MP4. Sin rótulos: concatenación sin recodificar. Con rótulos: se superponen en una pasada."""
    from .layers import render_labels
    out = carpeta(spec, out_root); sdir = out / "segs"; fps = float(spec.get("fps", 24))
    lab = render_labels(spec, out) if labels and (spec.get("labels") or spec.get("captions")) else None
    if salida == "mp4":
        lst = out / "concat.txt"; segs = sorted(sdir.glob("s*.mp4"))
        lst.write_text("".join(f"file '{p.resolve()}'\n" for p in segs))
        src = ["-f", "concat", "-safe", "0", "-i", str(lst)]
    else:
        m = out / "master"; m.mkdir(exist_ok=True)
        for d in sorted(sdir.glob("s?????")):
            for f in d.glob("f*.png"):
                dst = m / f.name
                if not dst.exists():
                    os.link(f, dst) if hasattr(os, "link") else shutil.copy(f, dst)
        src = ["-framerate", str(fps), "-i", str(m / "f%05d.png")]
    if lab is None and salida == "mp4":
        cmd = ["ffmpeg", "-y", "-v", "error", *src, "-c", "copy", "-movflags", "+faststart", str(mp4)]
    elif lab is None:
        cmd = ["ffmpeg", "-y", "-v", "error", *src, *encoder()[1], "-movflags", "+faststart", str(mp4)]
    else:
        cmd = ["ffmpeg", "-y", "-v", "error", *src, "-framerate", str(fps), "-i", str(Path(lab) / "f%05d.png"),
               "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto[v]", "-map", "[v]", *encoder()[1], "-movflags", "+faststart", str(mp4)]
    subprocess.run(cmd, check=True)
    return mp4


if __name__ == "__main__":         # proceso trabajador: python3 -m studio.render.pipeline SPEC OUT SALIDA SEG WORKER NWORKERS
    import sys
    _s = json.loads(Path(sys.argv[1]).read_text())
    _r = render_plano(_s, sys.argv[2], salida=sys.argv[3], seg=int(sys.argv[4]), worker=int(sys.argv[5]), nworkers=int(sys.argv[6]),
                      log=lambda m: print(m, file=sys.stderr, flush=True))
    print("REPORTE " + json.dumps(_r, ensure_ascii=False), flush=True)
