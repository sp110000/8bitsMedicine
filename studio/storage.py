"""V7.3 — Almacenamiento persistente de producciones (Google Drive).

Diseño
- Las producciones terminadas se copian a una carpeta persistente: en Colab, Google Drive montado
  (`/content/drive/MyDrive/BySPStudios`, o la histórica `8bitsMedicine` si es la que existe). Fuera de Colab puede ser
  cualquier carpeta (BYSP_STORAGE_DIR; se acepta el histórico BITS_STORAGE_DIR).
- Estructura:  8bitsMedicine/<Asignatura>/<Unidad>/EP<nn> - <título>/v<nnn>_<AAAAMMDD-HHMM>/
      video.mp4 · narracion.mp3 · subtitulos.srt · hoja_de_contacto.png · proyecto.json
      informe_tecnico.json · referencias.json · manifest.json
- Nunca se sobrescribe: cada entrega es una versión nueva. Si el MP4 es idéntico (mismo SHA-256)
  a la última versión, no se duplica: se devuelve esa versión.
- Integridad: SHA-256 de cada archivo, verificado tras copiar (releyendo desde Drive).
- Identificadores de Drive (V8): sólo IDs auténticos. Los `local-NNN` que DriveFS asigna antes de subir
  un archivo se rechazan; se espera a la sincronización y se verifica con la API de Drive (files.get:
  existencia, papelera, tamaño, sha256Checksum, permisos). Estados: local / simulated (carpeta de pruebas) /
  drive_mount_unverified / drive_api_verified. Sólo el último genera enlaces permanentes.
  Ninguna credencial se guarda en el repositorio.
- Privado por defecto. Con `public_links=True` (o BITS_PUBLIC_LINKS=1) se concede «cualquiera con el
  enlace: lector» SOLO al MP4/MP3/SRT/hoja de esa versión.
- Recuperación: el catálogo se reconstruye leyendo los manifest.json de Drive (no depende de Colab).
"""
from __future__ import annotations
import hashlib, json, os, re, shutil, subprocess, time, unicodedata
from pathlib import Path
from .config import OUTPUT

DRIVE_MOUNT = Path("/content/drive/MyDrive")
APP = "BySPStudios"            # V11: carpeta raíz de la identidad BySP Studios
LEGACY_APP = "8bitsMedicine"    # carpeta histórica: se sigue usando si ya existe y la nueva no (no se mueve nada sola)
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
    from .config import env as _env
    env = _env("STORAGE_DIR")
    if env:
        p = Path(env)
    elif DRIVE_MOUNT.is_dir():
        # Compatibilidad: las producciones previas viven en MyDrive/8bitsMedicine. Renombrar esa carpeta en Drive es una
        # decisión del titular; mientras no exista BySPStudios se sigue usando la histórica (sin dividir el archivo).
        p = DRIVE_MOUNT / APP
        if not p.exists() and (DRIVE_MOUNT / LEGACY_APP).is_dir():
            p = DRIVE_MOUNT / LEGACY_APP
    else:
        return None
    p.mkdir(parents=True, exist_ok=True)
    return p


BACKEND_DRIVE = "google_drive"   # único nombre del backend de Drive real (antes acceptance() comparaba con "drive")
MOUNTS_FILE = "/proc/self/mounts"


def _unescape_mount(s):
    return re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), s)


def _fuse_mount_for(path):
    """Punto de montaje más largo que contiene `path`, con su tipo, leído de /proc/self/mounts.
    Colab monta Google Drive (DriveFS) como FUSE en /content/drive (tipo «fuse.drive»)."""
    best = None
    try:
        lines = open(MOUNTS_FILE, encoding="utf-8").read().splitlines()
    except OSError:
        return None
    sp = str(path)
    for ln in lines:
        parts = ln.split()
        if len(parts) < 3:
            continue
        mp, fstype = _unescape_mount(parts[1]), parts[2]
        if (sp == mp or sp.startswith(mp.rstrip("/") + "/")) and (best is None or len(mp) > len(best[0])):
            best = (mp, fstype, parts[0])
    return best


def mount_status():
    """Criterio ÚNICO de «Google Drive real montado», usado por backend_name(), diagnose() y acceptance():
    (1) la carpeta de almacenamiento está dentro de /content/drive/MyDrive (también si viene de BITS_STORAGE_DIR),
    (2) ese camino está en un montaje FUSE (DriveFS), según /proc/self/mounts, y (3) existe.
    Una carpeta local que imite la ruta no tiene montaje FUSE → no cuenta (sin falsos positivos)."""
    r = root()
    st = {"storage_dir": str(r) if r else None, "drive_path": str(DRIVE_MOUNT), "inside_drive_path": False,
          "mountpoint": None, "fstype": None, "fuse": False, "exists": DRIVE_MOUNT.is_dir(), "real": False}
    if r is None:
        return st
    try:
        rr, dm = Path(os.path.realpath(r)), Path(os.path.realpath(DRIVE_MOUNT))
    except OSError:
        return st
    st["inside_drive_path"] = rr == dm or dm in rr.parents
    m = _fuse_mount_for(dm)
    if m:
        st["mountpoint"], st["fstype"] = m[0], m[1]
        st["fuse"] = m[1] == "fuse" or m[1].startswith("fuse.")
    st["real"] = bool(st["inside_drive_path"] and st["fuse"] and st["exists"])
    return st


def backend_name():
    r = root()
    if r is None:
        return "none"
    return BACKEND_DRIVE if mount_status()["real"] else "folder"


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


# Estados de persistencia (de menor a mayor garantía). Sólo el último produce enlaces permanentes.
STATES = ("local", "simulated", "drive_mount_unverified", "drive_api_verified")
_ID_RE = re.compile(r"^[A-Za-z0-9_-]{20,}$")


def valid_drive_id(v):
    """Un ID de Drive auténtico. Los `local-NNN` que asigna DriveFS de Colab a archivos aún no subidos
    son temporales y NO identifican ningún archivo en Drive: se rechazan (causa de los enlaces rotos en V7.3)."""
    return bool(v) and isinstance(v, str) and not v.startswith("local-") and bool(_ID_RE.match(v))


def _xattr_id(path):
    try:
        return os.getxattr(str(path), "user.drive.id").decode()
    except (OSError, AttributeError, UnicodeDecodeError):
        return None


def _api_lookup(path):
    """ID por la API: recorre la ruta desde «Mi unidad» por nombre y carpeta padre."""
    svc = _Drive.svc()
    if svc is None:
        return None
    try:
        parent = "root"
        for part in Path(path).relative_to(DRIVE_MOUNT).parts:
            q = f"name = '{part.replace(chr(92), chr(92) * 2).replace(chr(39), chr(92) + chr(39))}' and '{parent}' in parents and trashed = false"
            fs = svc.files().list(q=q, fields="files(id,createdTime)", orderBy="createdTime desc", pageSize=5).execute().get("files", [])
            if not fs:
                return None
            parent = fs[0]["id"]
        return parent
    except Exception:
        return None


def drive_id(path, timeout=None):
    """ID permanente y auténtico del archivo en Drive, o None.
    1) atributo `user.drive.id` del montaje, sólo si NO es temporal (`local-…`);
    2) búsqueda por la API de Drive (requiere la autorización de la celda 1 de Colab);
    se reintenta hasta `timeout` s (BITS_DRIVE_SYNC_TIMEOUT, 120 por defecto) mientras el montaje sube el archivo."""
    path = Path(path)
    from .config import env as _env
    timeout = float(_env("DRIVE_SYNC_TIMEOUT", 120)) if timeout is None else timeout
    t_end = time.time() + timeout; wait = 1.0
    while True:
        v = _xattr_id(path)
        if valid_drive_id(v):
            return v
        v = _api_lookup(path)
        if valid_drive_id(v):
            return v
        if time.time() >= t_end or (_Drive.svc() is None and not (v or "").startswith("local-") and _xattr_id(path) is None):
            return None
        time.sleep(wait); wait = min(8.0, wait * 1.6)


def verify_remote(fid, local_sha=None, local_bytes=None):
    """Comprueba en la API de Drive que el archivo existe, no está en la papelera, su tamaño y su SHA-256
    coinciden con la copia local, y quién puede leerlo. Devuelve un dict con `ok` y el detalle."""
    svc = _Drive.svc()
    if svc is None:
        return {"ok": False, "reason": "api_no_autorizada"}
    if not valid_drive_id(fid):
        return {"ok": False, "reason": "id_no_valido"}
    try:
        m = svc.files().get(fileId=fid, fields="id,name,size,sha256Checksum,md5Checksum,trashed,mimeType,webViewLink").execute()
    except Exception as e:
        return {"ok": False, "reason": "no_encontrado", "detail": str(e)[:200]}
    out = {"id": m.get("id"), "name": m.get("name"), "remote_bytes": int(m.get("size", 0) or 0),
           "remote_sha256": m.get("sha256Checksum"), "trashed": bool(m.get("trashed")), "web_view": m.get("webViewLink")}
    if out["trashed"]:
        return dict(out, ok=False, reason="en_papelera")
    if local_bytes is not None and out["remote_bytes"] != int(local_bytes):
        return dict(out, ok=False, reason="tamano_distinto")
    if local_sha and out["remote_sha256"] and out["remote_sha256"].lower() != local_sha.lower():
        return dict(out, ok=False, reason="sha256_distinto")
    if local_sha and not out["remote_sha256"]:
        return dict(out, ok=False, reason="sha256_no_disponible_aun")
    try:
        perms = svc.permissions().list(fileId=fid, fields="permissions(type,role)").execute().get("permissions", [])
        out["shared_with"] = sorted({p["type"] for p in perms})
        out["public"] = any(p["type"] == "anyone" for p in perms)
    except Exception:
        pass
    return dict(out, ok=True, verified_at=time.strftime("%Y-%m-%dT%H:%M:%S"))


def share_public(fid):
    svc = _Drive.svc()
    if not (svc and fid):
        return False
    try:
        svc.permissions().create(fileId=fid, body={"type": "anyone", "role": "reader"}, fields="id").execute()
        return True
    except Exception:
        return False


def links(fid, state=None):
    """Enlaces permanentes SOLO para IDs auténticos verificados por la API (nunca para IDs locales)."""
    if not valid_drive_id(fid) or (state is not None and state != "drive_api_verified"):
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
    from .config import env as _env
    pub = public_links if public_links is not None else _env("PUBLIC_LINKS") == "1"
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


def _file_state(vdir, name, f, timeout=None):
    """Estado de persistencia de un archivo de la versión (ver STATES)."""
    b = backend_name()
    if b == "none":
        return "local"
    if b == "folder":
        return "simulated"  # carpeta local o de pruebas: NUNCA se presenta como Drive
    fid = f.get("drive_id")
    if not valid_drive_id(fid):
        f.pop("drive_id", None)
        fid = drive_id(vdir / name, timeout=timeout)
        if fid:
            f["drive_id"] = fid
    if not fid:
        tmp = _xattr_id(vdir / name)
        if tmp and tmp.startswith("local-"):
            f["pending_sync_id"] = tmp  # sólo informativo: no es un ID de Drive
        return "drive_mount_unverified"
    v = verify_remote(fid, f.get("sha256"), f.get("bytes"))
    f["remote_check"] = {k: v.get(k) for k in ("ok", "reason", "remote_sha256", "remote_bytes", "verified_at", "public", "shared_with") if k in v}
    return "drive_api_verified" if v.get("ok") else "drive_mount_unverified"


def _refresh(vdir, man, share=False, timeout=None):
    """Resuelve IDs auténticos, verifica en la API (existencia, tamaño, SHA-256, permisos), comparte si procede
    y sólo entonces genera enlaces permanentes. Persiste el resultado en el manifest."""
    order = {s: i for i, s in enumerate(STATES)}
    worst = None
    for name, f in man["files"].items():
        st = _file_state(vdir, name, f, timeout=timeout if name in SHAREABLE else 0)
        f["state"] = st
        if share and st == "drive_api_verified" and name in SHAREABLE and not (f.get("remote_check") or {}).get("public"):
            f["public"] = share_public(f["drive_id"])
        f.pop("view_url", None); f.pop("download_url", None)
        f.update(links(f.get("drive_id"), st))
        if name in SHAREABLE:
            worst = st if worst is None or order[st] < order[worst] else worst
    man["storage_state"] = worst or "local"
    man["permanent_links"] = man["storage_state"] == "drive_api_verified"
    try:
        (vdir / "manifest.json").write_text(json.dumps({k: v for k, v in man.items() if k not in ("path", "persistence", "local_paths")},
                                                       ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass
    man["path"] = str(vdir.relative_to(root())) if root() else str(vdir)
    if man.get("integrity") != "ok":
        man["persistence"] = "error_integridad"
    elif man["storage_state"] == "drive_api_verified":
        man["persistence"] = "verificado_en_drive"
    elif man["storage_state"] == "drive_mount_unverified":
        man["persistence"] = "pendiente_de_verificacion"
    elif man["storage_state"] == "simulated":
        man["persistence"] = "carpeta_local_simulada"
    else:
        man["persistence"] = "solo_local"
    return man


def diagnose(timeout=120):
    """Prueba REAL de extremo a extremo (para la celda 1 de Colab): ¿hay montaje?, ¿API autorizada?, escribe un
    archivo de sonda, espera su ID auténtico, lo verifica (tamaño + SHA-256) con la API y lo borra.
    Devuelve el nivel alcanzado; nunca declara «Drive» si sólo hay una carpeta local."""
    ms = mount_status()
    rep = {"mount": ms["real"], "mount_detail": ms, "backend": backend_name(), "api_authorized": _Drive.svc() is not None,
           "level": None, "detail": []}
    if rep["backend"] == "none":
        rep["level"] = "local"; rep["detail"].append("sin Drive montado ni BITS_STORAGE_DIR"); return rep
    if rep["backend"] == "folder":
        rep["level"] = "simulated"; rep["detail"].append(f"carpeta {root()} (no es Google Drive)"); return rep
    probe = root() / f".sonda_{int(time.time())}.txt"
    probe.write_text(f"BySP Studios sonda {time.time()}", encoding="utf-8")
    h, n = sha256(probe), probe.stat().st_size
    t0 = time.time(); fid = drive_id(probe, timeout=timeout)
    rep["sync_seconds"] = round(time.time() - t0, 1)
    rep["first_xattr"] = _xattr_id(probe)
    if not fid:
        rep["level"] = "drive_mount_unverified"
        rep["detail"].append("el archivo no obtuvo un ID auténtico a tiempo (o la API no está autorizada)")
    else:
        v = verify_remote(fid, h, n); rep["remote_check"] = v
        rep["level"] = "drive_api_verified" if v.get("ok") else "drive_mount_unverified"
        rep["probe_id"] = fid
    try:
        probe.unlink()
    except OSError:
        pass
    return rep


ACCEPTANCE_DIR = ".aceptacion_drive"
CRITERIA = ("montaje_real", "autenticacion_api", "subida_efectiva", "id_autentico", "sha256_integro",
            "enlace_permanente", "recuperacion_tras_reinicio")


def _boot_id():
    try:
        return Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    except OSError:
        return None


def acceptance(phase="escribir", timeout=180):
    """Prueba de ACEPTACIÓN de Drive en dos fases, con criterios explícitos (V8.1).

    fase «escribir» (sesión 1 de Colab): escribe un archivo de aceptación (no se borra), espera su ID auténtico,
    lo verifica por la API (tamaño + SHA-256), obtiene su enlace permanente y lo anota en un registro.
    fase «recuperar» (sesión 2, DESPUÉS de reiniciar el entorno de ejecución de Colab): lee el registro, comprueba
    que la máquina/sesión es otra (boot_id), que el archivo sigue allí con el mismo ID y SHA-256 y que la API lo
    confirma. Sólo si TODOS los criterios pasan, la persistencia real queda aceptada.
    Un directorio local o BITS_STORAGE_DIR nunca pasa «montaje_real»."""
    ms = mount_status()
    res = {c: None for c in CRITERIA}
    rep = {"phase": phase, "criteria": res, "backend": backend_name(), "mount_detail": ms, "detail": []}
    r = root()
    res["montaje_real"] = rep["backend"] == BACKEND_DRIVE  # mismo criterio que diagnose() (mount_status)
    res["autenticacion_api"] = _Drive.svc() is not None
    if not res["montaje_real"]:
        rep["detail"].append("no hay Google Drive montado (una carpeta local no cuenta): "
                             f"dentro_de_MyDrive={ms['inside_drive_path']} fuse={ms['fuse']} tipo={ms['fstype']} "
                             f"punto={ms['mountpoint']} carpeta={ms['storage_dir']}")
        rep["accepted"] = False; return rep
    reg_dir = r / ACCEPTANCE_DIR; reg_dir.mkdir(parents=True, exist_ok=True); reg = reg_dir / "registro.json"
    if phase == "escribir":
        f = reg_dir / f"aceptacion_{time.strftime('%Y%m%d_%H%M%S')}.txt"
        f.write_text(f"BySP Studios · prueba de aceptación de Drive · {time.time()} · {os.urandom(8).hex()}\n", encoding="utf-8")
        h, n = sha256(f), f.stat().st_size
        t0 = time.time(); fid = drive_id(f, timeout=timeout); rep["sync_seconds"] = round(time.time() - t0, 1)
        res["subida_efectiva"] = res["id_autentico"] = valid_drive_id(fid)
        v = verify_remote(fid, h, n) if fid else {"ok": False, "reason": "sin_id"}
        rep["remote_check"] = v; res["sha256_integro"] = bool(v.get("ok"))
        lk = links(fid, "drive_api_verified" if v.get("ok") else None); rep["links"] = lk
        res["enlace_permanente"] = bool(lk.get("view_url"))
        rec = {"file": f.name, "id": fid, "sha256": h, "bytes": n, "written_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
               "boot_id": _boot_id(), "phase1_ok": all(res[c] for c in CRITERIA[:-1])}
        prev = json.loads(reg.read_text(encoding="utf-8")) if reg.exists() else []
        reg.write_text(json.dumps(prev + [rec], indent=2), encoding="utf-8")
        rep["record"] = rec
        rep["next"] = "Reinicia el entorno de ejecución de Colab (o ábrelo otro día) y ejecuta acceptance('recuperar')."
        rep["accepted"] = False  # sólo la fase 2 puede aceptar
        return rep
    if not reg.exists():
        rep["detail"].append("no hay registro de la fase «escribir»"); rep["accepted"] = False; return rep
    recs = [x for x in json.loads(reg.read_text(encoding="utf-8")) if x.get("phase1_ok")]
    if not recs:
        rep["detail"].append("ninguna fase «escribir» completó sus criterios"); rep["accepted"] = False; return rep
    rec = recs[-1]; f = reg_dir / rec["file"]; rep["record"] = rec
    same_boot = rec.get("boot_id") and rec["boot_id"] == _boot_id()
    if same_boot:
        rep["detail"].append("misma sesión/máquina que la fase 1: reinicia el entorno de ejecución antes de recuperar")
    ok_local = f.exists() and sha256(f) == rec["sha256"]
    fid_now = drive_id(f, timeout=30) if f.exists() else None
    v = verify_remote(rec["id"], rec["sha256"], rec["bytes"])
    rep["remote_check"] = v
    res["subida_efectiva"] = ok_local
    res["id_autentico"] = valid_drive_id(rec["id"]) and fid_now == rec["id"]
    res["sha256_integro"] = bool(v.get("ok"))
    res["enlace_permanente"] = bool(links(rec["id"], "drive_api_verified" if v.get("ok") else None).get("view_url"))
    res["recuperacion_tras_reinicio"] = bool(ok_local and v.get("ok") and not same_boot)
    rep["accepted"] = all(res.values())
    return rep


def verify(production_id=None, version=None, path=None, timeout=60):
    """Re-verifica una versión ya guardada (p. ej., cuando el montaje terminó de subirla)."""
    r = root()
    if r is None:
        raise FileNotFoundError("almacenamiento persistente no configurado")
    d = [x for x in catalog() if (path and x["path"] == path) or
         (production_id and x["production_id"] == production_id and (version in (None, "latest") or x["version"] == version))]
    if not d:
        raise FileNotFoundError("producción no encontrada")
    vdir = r / d[-1]["path"]
    man = json.loads((vdir / "manifest.json").read_text(encoding="utf-8"))
    bad = [k for k, v in man["files"].items() if not (vdir / k).exists() or sha256(vdir / k) != v["sha256"]]
    man["integrity"] = "ok" if not bad else {"fallos": bad}
    return _refresh(vdir, man, share=man.get("public_links", False), timeout=timeout)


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
