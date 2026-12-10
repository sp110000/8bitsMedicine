"""V7.3 — Almacenamiento persistente de producciones (Google Drive).

Diseño
- Las producciones terminadas se copian a una carpeta persistente: en Colab, Google Drive montado
  (`/content/drive/MyDrive/8bitsMedicine`). Fuera de Colab puede ser cualquier carpeta (BITS_STORAGE_DIR).
- Estructura:  8bitsMedicine/<Asignatura>/<Unidad>/EP<nn> - <título>/v<nnn>_<AAAAMMDD-HHMM>/
      video.mp4 · narracion.mp3 · subtitulos.srt · hoja_de_contacto.png · proyecto.json
      informe_tecnico.json · referencias.json · manifest.json
- Nunca se sobrescribe: cada entrega es una versión nueva. Si el MP4 es idéntico (mismo SHA-256)
  a la última versión, no se duplica: se devuelve esa versión.
- Integridad: SHA-256 de cada archivo, verificado tras copiar (releyendo desde Drive).
- Identificadores de Drive: API de Drive con la autorización de Colab (`google.colab.auth`), o el
  atributo extendido `user.drive.id` del montaje. Ninguna credencial se guarda en el repositorio.
- Privado por defecto. Con `public_links=True` (o BITS_PUBLIC_LINKS=1) se concede «cualquiera con el
  enlace: lector» SOLO al MP4/MP3/SRT/hoja de esa versión.
- Recuperación: el catálogo se reconstruye leyendo los manifest.json de Drive (no depende de Colab).
"""
from __future__ import annotations
import hashlib, json, os, re, shutil, subprocess, time, unicodedata
from pathlib import Path
from .config import OUTPUT

DRIVE_MOUNT = Path("/content/drive/MyDrive")
APP = "8bitsMedicine"
DELIVERABLES = {  # nombre en la producción → nombre en Drive
    "video.mp4": "video.mp4", "preview.mp4": "video_preview.mp4", "narracion.mp3": "narracion.mp3",
    "subtitulos.srt": "subtitulos.srt", "hoja_de_contacto.png": "hoja_de_contacto.png",
    "qa/hoja_de_contacto.png": "hoja_de_contacto.png", "qa/qa_report.json": "qa_report.json",
    "remaster_report.json": "remaster_report.json", "perf.json": "rendimiento.json",
    "episodio.bioscene.json": "proyecto.bioscene.json", "timeline.json": "timeline.json",
}
SHAREABLE = ("video.mp4", "video_preview.mp4", "narracion.mp3", "subtitulos.srt", "hoja_de_contacto.png")


# ------------------------------------------------------------------ utilidades
def sha256(path, buf=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while b := fh.read(buf):
            h.update(b)
    return h.hexdigest()


def _clean(s, n=60):
    s = unicodedata.normalize("NFC", str(s)).strip()
    s = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "-", s)
    return re.sub(r"\s+", " ", s)[:n].strip(" .-") or "sin_nombre"


def media_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
                       capture_output=True, text=True)
    try:
        return round(float(json.loads(r.stdout)["format"]["duration"]), 3)
    except Exception:
        return None


def root():
    """Carpeta persistente o None si no hay ninguna configurada/montada."""
    env = os.environ.get("BITS_STORAGE_DIR")
    if env:
        p = Path(env)
    elif DRIVE_MOUNT.is_dir():
        p = DRIVE_MOUNT / APP
    else:
        return None
    p.mkdir(parents=True, exist_ok=True)
    return p


def backend_name():
    r = root()
    if r is None:
        return "none"
    return "google_drive" if str(r).startswith(str(DRIVE_MOUNT)) else "folder"


# ------------------------------------------------------------------ Drive API (opcional)
class _Drive:
    _svc = None
    _tried = False

    @classmethod
    def svc(cls):
        if cls._tried:
            return cls._svc
        cls._tried = True
        try:  # sólo en Colab, con la autorización concedida por el usuario en la celda 1
            from google.colab import auth  # noqa: F401
            import google.auth
            from googleapiclient.discovery import build
            creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/drive"])
            cls._svc = build("drive", "v3", credentials=creds, cache_discovery=False)
        except Exception:
            cls._svc = None
        return cls._svc


def drive_id(path, retries=10):
    """ID permanente del archivo en Drive (atributo del montaje de Colab o búsqueda por la API)."""
    path = Path(path)
    for _ in range(retries):
        try:
            v = os.getxattr(str(path), "user.drive.id").decode()
            if v:
                return v
        except (OSError, AttributeError):
            pass
        svc = _Drive.svc()
        if svc is None:
            break
        time.sleep(1.5)  # el montaje tarda unos segundos en sincronizar los archivos nuevos
    svc = _Drive.svc()
    if svc is None:
        return None
    try:  # búsqueda por nombre + carpeta padre (recorrido desde MyDrive)
        parent = "root"
        for part in path.relative_to(DRIVE_MOUNT).parts:
            q = f"name = '{part.replace(chr(39), chr(92) + chr(39))}' and '{parent}' in parents and trashed = false"
            fs = svc.files().list(q=q, fields="files(id)", pageSize=2).execute().get("files", [])
            if not fs:
                return None
            parent = fs[0]["id"]
        return parent
    except Exception:
        return None


def share_public(fid):
    svc = _Drive.svc()
    if not (svc and fid):
        return False
    try:
        svc.permissions().create(fileId=fid, body={"type": "anyone", "role": "reader"}, fields="id").execute()
        return True
    except Exception:
        return False


def links(fid):
    if not fid:
        return {"view_url": None, "download_url": None}
    return {"view_url": f"https://drive.google.com/file/d/{fid}/view",
            "download_url": f"https://drive.google.com/uc?export=download&id={fid}"}


# ------------------------------------------------------------------ persistir
def _episode_meta(doc):
    m = (doc or {}).get("meta", {}) if "meta" in (doc or {}) else {}
    ep = (doc or {}).get("episode", {})
    ep = ep if isinstance(ep, dict) else {"number": ep}
    subject = m.get("series") or m.get("subject") or ep.get("subject") or (doc or {}).get("subject") or "embriologia"
    unit = m.get("unit") or ep.get("unit") or (doc or {}).get("unit") or "Sin unidad"
    number = m.get("episode") or ep.get("number") or (doc or {}).get("episode")
    title = m.get("topic") or (doc or {}).get("topic") or ep.get("title") or (doc or {}).get("title") or m.get("title") or "episodio"
    if number is None:
        mm = re.search(r"ep[ _-]?0*(\d+)", json.dumps(doc or {}, ensure_ascii=False).lower())
        number = int(mm.group(1)) if mm else 0
    return {"subject": str(subject), "unit": str(unit), "number": int(number), "title": str(title)}


def _versions(epdir):
    return sorted([p for p in epdir.glob("v[0-9][0-9][0-9]_*") if (p / "manifest.json").exists()])


def persist(outdir, doc=None, job=None, public_links=None, references=None, log=print):
    """Copia una producción terminada a almacenamiento persistente. Devuelve el manifest."""
    r = root()
    if r is None:
        return {"persistence": "no_configurada",
                "detail": "Monta Google Drive (celda 1 de Colab) o define BITS_STORAGE_DIR."}
    o = Path(outdir)
    mp4 = next((o / n for n in ("video.mp4", "preview.mp4") if (o / n).exists()), None)
    if mp4 is None:
        raise FileNotFoundError("la producción no tiene MP4")
    if doc is None:
        for n in ("proyecto.json", "episodio.bioscene.json"):
            if (o / n).exists():
                doc = json.loads((o / n).read_text(encoding="utf-8")); break
    if doc is None and o.name.startswith("remaster_"):  # producciones antiguas sin proyecto.json
        from .config import ROOT
        for f in (ROOT / "projects").rglob("*.json"):
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            if isinstance(d, dict) and d.get("remaster") and "remaster_" + re.sub(r"\W", "_", d.get("id", "")) == o.name:
                doc = d; break
    em = _episode_meta(doc if doc is not None else {"title": o.name})
    pub = public_links if public_links is not None else os.environ.get("BITS_PUBLIC_LINKS") == "1"
    from .engine.palette import SERIES
    subj = SERIES.get(em["subject"].lower(), {}).get("name", em["subject"]).capitalize()
    epdir = (r / _clean(subj, 30) / _clean(em["unit"], 40)
             / _clean(f"EP{em['number']:02d} - {em['title']}", 80))
    epdir.mkdir(parents=True, exist_ok=True)
    mp4_sha = sha256(mp4)
    vers = _versions(epdir)
    if vers:
        last = json.loads((vers[-1] / "manifest.json").read_text(encoding="utf-8"))
        if last.get("files", {}).get(DELIVERABLES[mp4.name], {}).get("sha256") == mp4_sha:
            log(f"[drive] sin cambios: ya guardado como {vers[-1].name}")
            return _refresh(vers[-1], last)
    n = (int(vers[-1].name[1:4]) + 1) if vers else 1
    vdir = epdir / f"v{n:03d}_{time.strftime('%Y%m%d-%H%M')}"
    tmp = vdir.with_name(vdir.name + ".tmp"); tmp.mkdir(parents=True, exist_ok=False)
    files = {}
    for src, dst in DELIVERABLES.items():
        p = o / src
        if p.exists() and dst not in files:
            h = sha256(p); shutil.copyfile(p, tmp / dst)
            files[dst] = {"sha256": h, "bytes": p.stat().st_size}
    if doc is not None:
        (tmp / "proyecto.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        files["proyecto.json"] = {"sha256": sha256(tmp / "proyecto.json"), "bytes": (tmp / "proyecto.json").stat().st_size}
    refs = references or _references(doc)
    (tmp / "referencias.json").write_text(json.dumps(refs, ensure_ascii=False, indent=1), encoding="utf-8")
    files["referencias.json"] = {"sha256": sha256(tmp / "referencias.json"), "bytes": (tmp / "referencias.json").stat().st_size}
    tech = {"job": (job or {}).get("id"), "quality": (job or {}).get("quality"), "qa": (job or {}).get("result", {}).get("qa"),
            "perf": (job or {}).get("result", {}).get("perf"), "source_dir": o.name}
    (tmp / "informe_tecnico.json").write_text(json.dumps(tech, ensure_ascii=False, indent=1), encoding="utf-8")
    files["informe_tecnico.json"] = {"sha256": sha256(tmp / "informe_tecnico.json"), "bytes": (tmp / "informe_tecnico.json").stat().st_size}
    tmp.rename(vdir)  # la versión sólo «existe» cuando está completa
    bad = [k for k, v in files.items() if sha256(vdir / k) != v["sha256"]]  # verificación tras copiar
    review = (doc or {}).get("review", {}).get("status", "pendiente")
    man = {"app": APP, "manifest": "1.0", "production_id": f"{_clean(em['subject'], 30).lower()}-ep{em['number']:02d}",
           "version": vdir.name, "created": time.strftime("%Y-%m-%dT%H:%M:%S"), "episode": em,
           "duration_seconds": media_duration(vdir / DELIVERABLES[mp4.name]),
           "files": files, "integrity": "ok" if not bad else {"fallos": bad},
           "academic_review": {"status": review, "approver": "Dr. Santiago Polo",
                               "note": "La validación técnica automática no es aprobación científica."},
           "technical_validation": (tech.get("qa") or {}).get("passed"),
           "public_links": bool(pub), "backend": backend_name()}
    (vdir / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"[drive] guardado {vdir.relative_to(r)} · integridad {man['integrity']}")
    return _refresh(vdir, man, share=pub)


def _references(doc):
    d = doc or {}
    return {"references": d.get("references") or d.get("science", {}).get("references") or [],
            "claims": d.get("claims") or d.get("science", {}).get("claims") or [],
            "simplifications": d.get("simplifications") or d.get("science", {}).get("simplifications") or [],
            "note": "Referencias con verify:true deben comprobarse por una persona. Nunca se inventan citas."}


def _refresh(vdir, man, share=False):
    """Añade IDs y enlaces de Drive (y comparte si procede). Persiste los IDs en el manifest."""
    changed = False
    for name, f in man["files"].items():
        if not f.get("drive_id") and backend_name() == "google_drive":
            fid = drive_id(vdir / name)
            if fid:
                f["drive_id"] = fid; changed = True
        if share and name in SHAREABLE and f.get("drive_id") and not f.get("public"):
            f["public"] = share_public(f["drive_id"]); changed = True
        f.update(links(f.get("drive_id")))
    if changed:
        (vdir / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    man["path"] = str(vdir.relative_to(root())) if root() else str(vdir)
    man["persistence"] = "guardado" if man.get("integrity") == "ok" else "error_integridad"
    return man


# ------------------------------------------------------------------ catálogo / recuperación
def catalog():
    r = root()
    if r is None:
        return []
    out = []
    for m in r.rglob("manifest.json"):
        if ".tmp" in m.parent.name:
            continue
        try:
            d = json.loads(m.read_text(encoding="utf-8"))
        except Exception:
            continue
        if d.get("app") == APP:
            d["path"] = str(m.parent.relative_to(r)); out.append(d)
    out.sort(key=lambda d: (d["episode"]["subject"], d["episode"]["number"], d["version"]))
    return out


def find(query=None, subject=None, number=None):
    q = (query or "").lower()
    res = []
    for d in catalog():
        e = d["episode"]
        if subject and subject.lower() not in e["subject"].lower():
            continue
        if number is not None and int(number) != e["number"]:
            continue
        if q and q not in json.dumps(e, ensure_ascii=False).lower() and q not in d["path"].lower():
            continue
        res.append(d)
    return res


def get(production_id=None, version=None, path=None, verify=False):
    r = root()
    if r is None:
        raise FileNotFoundError("almacenamiento persistente no configurado")
    cands = [d for d in catalog() if (path and d["path"] == path) or
             (production_id and d["production_id"] == production_id and (version in (None, "latest") or d["version"] == version))]
    if not cands:
        raise FileNotFoundError("producción no encontrada")
    d = cands[-1]; vdir = r / d["path"]
    man = json.loads((vdir / "manifest.json").read_text(encoding="utf-8"))
    if verify:
        bad = [k for k, v in man["files"].items() if not (vdir / k).exists() or sha256(vdir / k) != v["sha256"]]
        man["integrity_check"] = {"checked": time.strftime("%Y-%m-%dT%H:%M:%S"), "ok": not bad, "failed": bad}
    man = _refresh(vdir, man)
    man["local_paths"] = {k: str(vdir / k) for k in man["files"]}
    return man


def import_to_output(man):
    """Recupera una versión de Drive a output/ para servirla por enlace firmado / fragmentos (sin re-render)."""
    r = root(); vdir = r / man["path"]
    dst = OUTPUT / "persistentes" / man["path"].replace("/", "__")
    dst.mkdir(parents=True, exist_ok=True)
    for name in man["files"]:
        if name in SHAREABLE and not (dst / name).exists():
            shutil.copyfile(vdir / name, dst / name)
    if (dst / "video_preview.mp4").exists() and not (dst / "video.mp4").exists():
        (dst / "video_preview.mp4").rename(dst / "preview.mp4")
    return dst
