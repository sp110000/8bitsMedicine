"""Entrega directa de archivos producidos (V7.2).

- URLs HTTPS absolutas, temporales y firmadas:  <base>/dl/<expira>/<firma>/<ruta en output/>
  La firma es HMAC-SHA256 con un secreto PROPIO de descargas (no el token del estudio): un enlace
  compartido sólo abre ese archivo y caduca; nunca revela el token.
- Servidas por streaming con soporte Range (vídeos grandes, reanudación, reproducción en Android).
- Base pública: BITS_PUBLIC_URL (lo fija la celda de Colab con la URL del túnel) o, si no existe,
  la cabecera Host de la petición que llegó por el túnel (https).
- Transferencia por el propio MCP (respaldo): resources/read y la herramienta get_file_chunk en trozos
  de ≤ 4 MB en base64, sólo para archivos que el usuario ya puede descargar por enlace.
"""
from __future__ import annotations
import base64, contextvars, hashlib, hmac, json, mimetypes, os, secrets, subprocess, time
from pathlib import Path
from urllib.parse import quote
from .config import OUTPUT

SECRET_FILE = OUTPUT / ".download_secret"
DEFAULT_TTL = 24 * 3600
MAX_TTL = 7 * 24 * 3600
CHUNK_MAX = 4 * 1024 * 1024
REQUEST_BASE = contextvars.ContextVar("request_base", default=None)
MIME = {".mp4": "video/mp4", ".mp3": "audio/mpeg", ".srt": "application/x-subrip", ".png": "image/png",
        ".json": "application/json", ".wav": "audio/wav"}


def _secret():
    from .config import env as _env
    env = _env("DOWNLOAD_SECRET")
    if env:
        return env.encode()
    if not SECRET_FILE.exists():
        SECRET_FILE.parent.mkdir(parents=True, exist_ok=True)
        SECRET_FILE.write_text(secrets.token_urlsafe(32)); os.chmod(SECRET_FILE, 0o600)
    return SECRET_FILE.read_text().strip().encode()


def public_base():
    from .config import env as _env
    b = _env("PUBLIC_URL") or REQUEST_BASE.get()
    return b.rstrip("/") if b else None


def request_base_from_headers(headers):
    host = (headers.get("X-Forwarded-Host") or headers.get("Host") or "").split(",")[0].strip()
    if not host:
        return None
    proto = (headers.get("X-Forwarded-Proto") or "").split(",")[0].strip()
    if not proto:
        proto = "http" if host.startswith(("localhost", "127.0.0.1", "0.0.0.0")) else "https"
    return f"{proto}://{host}"


def _rel(p):
    p = Path(p).resolve()
    return str(p.relative_to(OUTPUT.resolve())).replace("\\", "/")


def _sig(exp, rel):
    return hmac.new(_secret(), f"{exp}:{rel}".encode(), hashlib.sha256).hexdigest()[:32]


def sign(path, ttl=DEFAULT_TTL):
    p = Path(path).resolve()
    if OUTPUT.resolve() not in p.parents or not p.is_file():
        raise FileNotFoundError(str(path))
    rel = _rel(p); exp = int(time.time()) + int(min(max(60, ttl), MAX_TTL))
    tail = f"/dl/{exp}/{_sig(exp, rel)}/{quote(rel)}"
    base = public_base()
    return {"url": (base + tail) if base else tail, "absolute": bool(base and base.startswith("https://")),
            "name": p.name, "bytes": p.stat().st_size, "mime": MIME.get(p.suffix, "application/octet-stream"),
            "expires_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(exp)), "file_id": rel}


def verify(exp, sig, rel):
    """→ ruta del archivo o None (firma inválida, caducada o fuera de output/)."""
    try:
        exp = int(exp)
    except ValueError:
        return None
    if exp < time.time() or not hmac.compare_digest(sig, _sig(exp, rel)):
        return None
    p = (OUTPUT / rel).resolve()
    if OUTPUT.resolve() not in p.parents or not p.is_file() or p.name.startswith("."):
        return None
    return p


def resolve_file_id(file_id):
    p = (OUTPUT / str(file_id)).resolve()
    if OUTPUT.resolve() not in p.parents or not p.is_file() or p.name.startswith(".") or p.suffix not in MIME:
        raise FileNotFoundError("archivo no disponible")
    return p


def review_frames(mp4, n=6):
    """Fotogramas de revisión (PNG) extraídos del MP4 final; se generan una vez y se reutilizan."""
    mp4 = Path(mp4); d = mp4.parent / "fotogramas_revision"; d.mkdir(exist_ok=True)
    have = sorted(d.glob("*.png"))
    if len(have) >= n:
        return have[:n]
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(mp4)],
                       capture_output=True, text=True, check=True)
    dur = float(json.loads(r.stdout)["format"]["duration"]); out = []
    for k in range(n):
        t = dur * (k + 0.5) / n; p = d / f"t{t:05.1f}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(mp4), "-frames:v", "1",
                        "-vf", "scale=540:-2:flags=neighbor", str(p)], check=True)
        out.append(p)
    return out


def package(outdir, ttl=DEFAULT_TTL):
    """Enlaces firmados de todo lo entregable de una carpeta de producción."""
    o = Path(outdir)
    mp4 = next((o / n for n in ("video.mp4", "preview.mp4") if (o / n).exists()), None)
    files = {}
    if mp4:
        files["mp4"] = sign(mp4, ttl)
    for key, name in (("mp3", "narracion.mp3"), ("srt", "subtitulos.srt"), ("contact_sheet", "hoja_de_contacto.png"),
                      ("contact_sheet", "qa/hoja_de_contacto.png"), ("qa_report", "qa/qa_report.json"),
                      ("remaster_report", "remaster_report.json")):
        if (o / name).exists() and key not in files:
            files[key] = sign(o / name, ttl)
    if mp4:
        files["frames"] = [sign(p, ttl) for p in review_frames(mp4)]
    return files


def chunk(file_id, index=0, size=CHUNK_MAX):
    p = resolve_file_id(file_id); size = int(min(max(64 * 1024, size), CHUNK_MAX)); total = p.stat().st_size
    n = (total + size - 1) // size; index = int(index)
    if not 0 <= index < max(1, n):
        raise ValueError("índice fuera de rango")
    with open(p, "rb") as fh:
        fh.seek(index * size); b = fh.read(size)
    return {"file_id": file_id, "index": index, "chunks": n, "bytes_total": total,
            "sha256_chunk": hashlib.sha256(b).hexdigest(), "data_base64": base64.b64encode(b).decode()}
