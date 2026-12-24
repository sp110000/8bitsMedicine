"""Exportación determinista de VideoScope Studio: el visor dibuja cada fotograma n en t=n/fps y lo entrega en orden.

El navegador nunca marca el tiempo: si el equipo es lento tarda más, pero no pierde cuadros. FFmpeg recibe RGBA crudo por
tubería (sin acumular el montaje en memoria) y el audio se mezcla aparte, muestra a muestra, a 48 kHz estéreo.
Una exportación solo se entrega si FFprobe cuenta exactamente los fotogramas pedidos y la decodificación completa no da errores.
"""
from __future__ import annotations
import base64
import binascii
import json
import re
import shutil
import subprocess
import threading
import time
import uuid
import wave
import zipfile
from pathlib import Path

import numpy as np

from .config import OUTPUT

SR = 48000
FPS = (24, 25, 30, 60)
TAMANOS = {(1280, 720), (1920, 1080), (3840, 2160), (720, 1280), (1080, 1920), (2160, 3840)}
FORMATOS = {"mp4", "webm", "png"}
CADUCIDAD_S = 900           # sesión sin actividad: se cancela y se limpia
MAX_AUDIO = 200_000_000     # bytes por pista decodificada desde base64
SESIONES: dict[str, "Exportacion"] = {}
_CANDADO = threading.Lock()


def _decodificar(origen: Path) -> np.ndarray:
    """Cualquier audio → float32 estéreo 48 kHz (n, 2)."""
    c = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", str(origen)],
                       capture_output=True, text=True, timeout=60).stdout.strip().split(",")[0]
    canales = 1 if c == "1" else 2     # FFmpeg atenúa 3 dB al pasar de mono a estéreo: el mono se duplica aquí sin pérdida
    r = subprocess.run(["ffmpeg", "-v", "error", "-protocol_whitelist", "file,pipe", "-i", str(origen), "-vn", "-ac", str(canales),
                        "-ar", str(SR), "-f", "f32le", "pipe:1"], capture_output=True, timeout=300)
    if r.returncode or not r.stdout:
        raise ValueError("Pista de audio ilegible: " + r.stderr.decode("utf8", "replace")[-200:])
    a = np.frombuffer(r.stdout, np.float32).reshape(-1, canales)
    return np.repeat(a, 2, axis=1) if canales == 1 else a


def _numero(d, k, defecto, a, b):
    v = d.get(k, defecto)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not np.isfinite(v) or not a <= v <= b:
        raise ValueError(f"{k} fuera de rango ({a}–{b})")
    return float(v)


def mezclar(pistas, muestras, carpeta: Path) -> np.ndarray:
    """Suma pistas {data, start, skip, duration, gain, fade, duck}. `duck`: el ambiente baja 9 dB bajo los diálogos."""
    voz, fondo = np.zeros((muestras, 2), np.float32), np.zeros((muestras, 2), np.float32)
    for i, p in enumerate(pistas):
        m = re.fullmatch(r"data:audio/[a-z0-9.+-]+(?:;[a-z0-9=]+)*;base64,(.*)", p.get("data", ""), re.I | re.S)
        if not m or len(m[1]) > MAX_AUDIO:
            raise ValueError("Pista de audio inválida")
        f = carpeta / f"pista{i}.bin"
        try:
            f.write_bytes(base64.b64decode(m[1], validate=True))
        except binascii.Error:
            raise ValueError("Audio base64 dañado") from None
        a = _decodificar(f); f.unlink()
        total = muestras / SR
        ini = round(_numero(p, "start", 0, 0, 36000) * SR)
        a = a[round(_numero(p, "skip", 0, 0, 36000) * SR):][:round(_numero(p, "duration", total, 0, 36000) * SR)]
        a = a[:max(0, muestras - ini)] * 10 ** (_numero(p, "gain", 0, -60, 12) / 20)
        if not len(a):
            continue
        n = min(len(a) // 2, max(96, round(_numero(p, "fade", 0.004, 0, 20) * SR)))   # 2–4 ms evitan chasquidos en los cortes
        if n:
            r = np.linspace(0, 1, n, dtype=np.float32)[:, None]; a = a.copy(); a[:n] *= r; a[-n:] *= r[::-1]
        (fondo if p.get("duck") else voz)[ini:ini + len(a)] += a
    if fondo.any():
        from scipy.ndimage import maximum_filter1d, uniform_filter1d
        env = maximum_filter1d((np.abs(voz).max(1) > 0.01).astype(np.float32), int(0.35 * SR))
        env = uniform_filter1d(env, int(0.25 * SR))[:, None]
        voz += fondo * (1 - env * (1 - 10 ** (-9 / 20)))
    return voz


def _sonoridad(wav, objetivo):
    """Normalización EBU R128 en dos pasadas lineales (no altera la dinámica ni la sincronía)."""
    base = f"loudnorm=I={objetivo}:TP=-1.5:LRA=11"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav), "-af", base + ":print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, timeout=900)
    m = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    d = json.loads(m[-1]) if m else {}
    if not d or "inf" in d["input_i"]:
        return None
    return (f"{base}:measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:"
            f"measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true,aresample={SR}")


def verificar(ruta, cuadros, fps, ancho, alto, audio):
    """FFprobe + decodificación completa. Lanza ValueError si algo no coincide."""
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                        "stream=codec_type,codec_name,width,height,r_frame_rate,nb_read_frames,sample_rate,channels:format=duration",
                        "-of", "json", str(ruta)], capture_output=True, text=True, timeout=1800, check=True)
    d = json.loads(r.stdout); v = [s for s in d["streams"] if s["codec_type"] == "video"]; a = [s for s in d["streams"] if s["codec_type"] == "audio"]
    dec = subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(ruta), "-f", "null", "-"], capture_output=True, text=True, timeout=1800)
    n, den = map(int, v[0]["r_frame_rate"].split("/"))
    inf = {"frames": int(v[0]["nb_read_frames"]), "fps": n / den, "width": v[0]["width"], "height": v[0]["height"], "video": v[0]["codec_name"],
           "audio": a[0]["codec_name"] if a else None, "duration": float(d["format"]["duration"]), "decode_ok": dec.returncode == 0 and not dec.stderr.strip()}
    mal = [k for k, x in (("frames", cuadros), ("fps", fps), ("width", ancho), ("height", alto), ("decode_ok", True)) if inf[k] != x]
    if mal or bool(a) != audio:
        raise ValueError(f"La verificación falló en {mal or 'audio'}: {inf}")
    return inf


class Exportacion:
    def __init__(self, d):
        self.ancho, self.alto, self.fps, self.total = (d.get(k) for k in ("width", "height", "fps", "frames"))
        self.formato = d.get("format", "mp4")
        if (self.ancho, self.alto) not in TAMANOS or self.fps not in FPS or self.formato not in FORMATOS:
            raise ValueError("Tamaño, velocidad o formato no admitidos")
        if type(self.total) is not int or not 1 <= self.total <= 36000 * self.fps:
            raise ValueError("Número de fotogramas inválido")
        pistas = d.get("audio", [])
        if not isinstance(pistas, list) or len(pistas) > 2000:
            raise ValueError("Demasiadas pistas de audio")
        self.id = uuid.uuid4().hex[:12]; self.n = 0; self.vivo = time.time(); self.candado = threading.Lock(); self.estado = "open"
        self.tmp = OUTPUT / "_export" / ("tmp_" + self.id); self.tmp.mkdir(parents=True)
        self.proc = None
        try:
            self.con_audio = bool(pistas) and self.formato != "png"
            args = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{self.ancho}x{self.alto}", "-r", str(self.fps), "-i", "pipe:0"]
            if pistas:
                mezcla = mezclar(pistas, round(self.total / self.fps * SR), self.tmp)
                pico = float(np.abs(mezcla).max()) if len(mezcla) else 0
                mezcla = np.clip(mezcla / max(1.0, pico / 0.98), -1, 1)
                self.wav = self.tmp / "mezcla.wav"
                with wave.open(str(self.wav), "wb") as w:
                    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mezcla * 32767).astype("<i2").tobytes())
                lufs = d.get("lufs")
                self.af = _sonoridad(self.wav, _numero(d, "lufs", -16, -31, -9)) if lufs is not None else None
            if self.con_audio:
                args += ["-i", str(self.wav)] + (["-af", self.af] if self.af else [])
            fps = ["-r", str(self.fps), "-fps_mode", "cfr"]
            color = ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
            if self.formato == "mp4":
                self.dst = self.tmp / "video.mp4"
                args += color + fps + ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-movflags", "+faststart"] + (["-c:a", "aac", "-b:a", "256k"] if self.con_audio else [])
            elif self.formato == "webm":
                self.dst = self.tmp / "video.webm"
                args += color + fps + ["-c:v", "libvpx-vp9", "-crf", "26", "-b:v", "0", "-row-mt", "1", "-cpu-used", "4"] + (["-c:a", "libopus", "-b:a", "192k"] if self.con_audio else [])
            else:
                (self.tmp / "png").mkdir(); self.dst = self.tmp / "png" / "%06d.png"
                args += ["-pix_fmt", "rgb24", "-start_number", "0"]
            self.err = open(self.tmp / "ffmpeg.log", "w+b")
            self.proc = subprocess.Popen(args + [str(self.dst)], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=self.err)
        except Exception:
            self.cancelar(); raise

    @property
    def bytes_cuadro(self):
        return self.ancho * self.alto * 4

    def _error(self):
        self.err.flush(); self.err.seek(0); return self.err.read().decode("utf8", "replace")[-500:]

    def cuadro(self, n, leer, tam):
        """Escribe el fotograma n. `leer(k)` entrega hasta k bytes del cuerpo HTTP: nunca se retiene más de un cuadro."""
        with self.candado:
            if self.estado != "open":
                raise ValueError("La exportación ya no está abierta")
            if n != self.n or n >= self.total or tam != self.bytes_cuadro:
                raise ValueError(f"Se esperaba el fotograma {self.n} de {self.bytes_cuadro} bytes")
            buf = bytearray()                    # completo antes de escribir: un corte de red no desalinea el flujo
            while len(buf) < tam:
                b = leer(min(1 << 20, tam - len(buf)))
                if not b:
                    raise ValueError("Fotograma incompleto")
                buf += b
            try:
                self.proc.stdin.write(buf)
            except (BrokenPipeError, OSError, ValueError):
                if self.estado == "cancelled":
                    raise ValueError("Exportación cancelada") from None
                raise RuntimeError("FFmpeg se detuvo: " + self._error()) from None
            self.n += 1; self.vivo = time.time()
            return {"received": self.n, "total": self.total}

    def terminar(self):
        with self.candado:
            if self.estado != "open" or self.n != self.total:
                raise ValueError(f"Faltan fotogramas: {self.n} de {self.total}")
            self.estado = "closing"
            try:
                self.proc.stdin.close()
                if self.proc.wait(3600):
                    raise RuntimeError("FFmpeg falló: " + self._error())
                nombre = f"VideoScope_{time.strftime('%Y%m%d_%H%M%S')}_{self.id[:4]}"; base = OUTPUT / "_export"
                if self.formato == "png":
                    fs = sorted((self.tmp / "png").glob("*.png"))
                    if len(fs) != self.total:
                        raise ValueError("Secuencia PNG incompleta")
                    fin = base / (nombre + "_png.zip")
                    with zipfile.ZipFile(fin, "w", zipfile.ZIP_STORED) as z:
                        for f in fs:
                            z.write(f, f.name)
                        if hasattr(self, "wav"):
                            z.write(self.wav, "audio_48k.wav")
                    inf = {"frames": len(fs), "fps": self.fps, "width": self.ancho, "height": self.alto, "video": "png", "audio": "wav" if hasattr(self, "wav") else None}
                else:
                    inf = verificar(self.dst, self.total, self.fps, self.ancho, self.alto, self.con_audio)
                    fin = base / (nombre + self.dst.suffix); self.dst.replace(fin)
                self.estado = "done"
                return {"file": fin, "report": inf}
            finally:
                self._limpiar()

    def cancelar(self):
        if self.estado in ("open", "closing"):
            self.estado = "cancelled"
        if self.proc and self.proc.poll() is None:
            self.proc.kill(); self.proc.wait()
        self._limpiar()

    def _limpiar(self):
        if self.proc and self.proc.stdin and not self.proc.stdin.closed:
            try:
                self.proc.stdin.close()
            except OSError:
                pass
        if getattr(self, "err", None):
            self.err.close()
        shutil.rmtree(self.tmp, ignore_errors=True); SESIONES.pop(self.id, None)


def abrir(d):
    with _CANDADO:
        for s in list(SESIONES.values()):
            if time.time() - s.vivo > CADUCIDAD_S:
                s.cancelar()
        for d_ in (OUTPUT / "_export").glob("tmp_*"):       # restos de un proceso que murió a mitad de exportación
            ref = d_ / "ffmpeg.log"
            if d_.name[4:] not in SESIONES and time.time() - max(d_.stat().st_mtime, ref.stat().st_mtime if ref.exists() else 0) > CADUCIDAD_S:
                shutil.rmtree(d_, ignore_errors=True)
        if SESIONES:
            raise ValueError("Ya hay una exportación en curso; cancélala o espera a que termine")
        e = Exportacion(d); SESIONES[e.id] = e
    return e


def sesion(i):
    e = SESIONES.get(i)
    if not e:
        raise ValueError("Exportación inexistente, terminada o cancelada")
    return e
