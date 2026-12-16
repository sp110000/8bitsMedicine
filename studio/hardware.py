"""Detección de capacidades gráficas y perfiles de render adaptados al hardware.

El motor cine3d es el mismo en todos los entornos (Colab, CPU local, GPU dedicada, estación de trabajo, servidor):
sólo cambian los parámetros de CALIDAD (supermuestreo, pasos de trazado, escalado y compresión). Así una GPU
futura se aprovecha sin reconstruir nada, y el modo CPU sigue siendo plenamente funcional.

Selección: argumento `profile` → variable BITS_RENDER_PROFILE → «auto» (GPU real → gpu_cinematic; si no → cinematic).
"""
from __future__ import annotations
import os

from .config import env as _env
import shutil
import subprocess

DEFAULT_STEPS = 110   # pasos de trazado con los que se validó V8.1 (la caché existente sigue siendo válida)

# ss = cobertura por píxel final (ss×ss muestras); steps = pasos máx. del trazador SDF;
# upscale: 2 → MP4 1080×1920, 4 → 2160×3840 (vecino más próximo, píxel nítido); fps None = el del plan.
PROFILES = {
    "preview":       {"ss": 1, "steps": 80,  "fps": 12,   "upscale": 2, "crf": 22, "gpu": False,
                      "desc": "Revisión rápida: 12 fps, sin supermuestreo."},
    "cinematic":     {"ss": 2, "steps": DEFAULT_STEPS, "fps": None, "upscale": 2, "crf": 16, "gpu": False,
                      "desc": "Producción estándar (CPU o Colab): cobertura 2×2, 1080×1920."},
    "master4k":      {"ss": 2, "steps": DEFAULT_STEPS, "fps": None, "upscale": 4, "crf": 16, "gpu": False,
                      "desc": "Como cinematic, MP4 2160×3840."},
    "gpu_cinematic": {"ss": 3, "steps": 160, "fps": None, "upscale": 2, "crf": 14, "gpu": True,
                      "desc": "GPU dedicada: cobertura 3×3 y trazado más profundo (bordes y detalle fino más limpios)."},
    "gpu_master4k":  {"ss": 4, "steps": 200, "fps": None, "upscale": 4, "crf": 14, "gpu": True,
                      "desc": "GPU dedicada: cobertura 4×4, trazado profundo, MP4 2160×3840."},
}


def _meminfo_gb():
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemTotal:"):
                return round(int(line.split()[1]) / 1048576, 1)
    except OSError:
        pass
    return None


def _nvidia():
    if not shutil.which("nvidia-smi"):
        return None
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
        return [dict(zip(("name", "memory"), [x.strip() for x in l.split(",")])) for l in out.splitlines() if l] or None
    except Exception:
        return None


def detect():
    """Capacidades del entorno actual. `gl.gpu` es True sólo si OpenGL corre en un acelerador real
    (no Mesa llvmpipe/softpipe): es lo que decide el perfil automático."""
    from .cine3d.renderer import gl_thread, gl_info
    gl = gl_thread(gl_info)
    env = "colab" if os.path.isdir("/content") and os.environ.get("COLAB_RELEASE_TAG") else "local"
    return {"environment": env, "gl": gl, "nvidia": _nvidia(), "cpus": os.cpu_count(), "ram_gb": _meminfo_gb(),
            "env_profile": _env("RENDER_PROFILE") or None}


def resolve(profile=None, caps=None):
    """Nombre de perfil (o «auto»/None) → (nombre, parámetros, motivo). Un perfil GPU pedido sin GPU real
    se degrada al equivalente CPU con aviso (nunca falla: producir no exige GPU)."""
    p = profile or _env("RENDER_PROFILE") or "auto"
    if p != "auto" and p not in PROFILES:
        raise ValueError(f"perfil desconocido: {p} (auto|{'|'.join(PROFILES)})")
    gpu = None
    if p == "auto" or PROFILES[p]["gpu"]:
        caps = caps or detect()
        gpu = bool(caps["gl"].get("gpu"))
    if p == "auto":
        name = "gpu_cinematic" if gpu else "cinematic"
        why = "auto: GPU real detectada" if gpu else "auto: sin GPU (Mesa/CPU) → perfil CPU"
    elif PROFILES[p]["gpu"] and not gpu:
        name = {"gpu_cinematic": "cinematic", "gpu_master4k": "master4k"}[p]
        why = f"{p} pedido sin GPU real → {name}"
    else:
        name, why = p, "pedido explícitamente"
    return name, dict(PROFILES[name]), why


def summary():
    caps = detect()
    name, prof, why = resolve("auto", caps)
    return {**caps, "auto_profile": name, "auto_reason": why,
            "profiles": {k: {kk: vv for kk, vv in v.items()} for k, v in PROFILES.items()}}
