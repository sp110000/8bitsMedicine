"""Detección del equipo y perfil de ejecución. No arranca OpenGL ni descarga nada."""
from __future__ import annotations
import os
import platform
import re
import shutil
import subprocess

PERFILES = {
    "cpu": {"label": "CPU de bajos recursos", "previa": "1280x720", "max_export": "1920x1080", "neuronal_local": False, "hilos_ffmpeg": 0,
            "consejo": "Montaje, voces y exportación en este equipo. La generación de vídeo, en un cuaderno privado de Kaggle."},
    "nvidia": {"label": "GPU NVIDIA local", "previa": "1920x1080", "max_export": "3840x2160", "neuronal_local": True,
               "consejo": "Generación local con ComfyUI según la VRAM libre."},
    "apple": {"label": "Apple Silicon", "previa": "1920x1080", "max_export": "3840x2160", "neuronal_local": True,
              "consejo": "Memoria unificada: usa variantes cuantizadas; Wan es lento en MPS."},
    "kaggle": {"label": "Kaggle con GPU gratuita", "previa": "1280x720", "max_export": "1920x1080", "neuronal_local": True,
               "consejo": "Cuaderno privado; guarda puntos de control por plano."},
    "colab": {"label": "Google Colab", "previa": "1280x720", "max_export": "1920x1080", "neuronal_local": True,
              "consejo": "Sesión interrumpible: guarda cada plano al terminar."},
}


def _sh(*a):
    try:
        return subprocess.run(a, capture_output=True, text=True, timeout=8).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _ram_gb():
    if platform.system() == "Darwin":
        v = _sh("sysctl", "-n", "hw.memsize"); return round(int(v) / 2**30, 1) if v.isdigit() else 0
    try:
        return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30, 1)
    except (ValueError, OSError, AttributeError):
        return 0


def _gpus():
    if not shutil.which("nvidia-smi"):
        return []
    out = _sh("nvidia-smi", "--query-gpu=name,memory.total,memory.free", "--format=csv,noheader,nounits")
    return [{"name": m[1].strip(), "vram_gb": round(int(m[2]) / 1024, 1), "free_gb": round(int(m[3]) / 1024, 1)}
            for m in (re.match(r"(.+),\s*(\d+),\s*(\d+)$", x) for x in out.splitlines()) if m]


def detectar():
    gpus, so, arq = _gpus(), platform.system(), platform.machine()
    if os.environ.get("KAGGLE_KERNEL_RUN_TYPE"):
        p = "kaggle" if gpus else "cpu"
    elif os.environ.get("COLAB_RELEASE_TAG"):
        p = "colab" if gpus else "cpu"
    elif gpus:
        p = "nvidia"
    else:
        p = "apple" if so == "Darwin" and arq == "arm64" else "cpu"
    ram = _ram_gb()
    vram = max((g["vram_gb"] for g in gpus), default=round(ram * 0.65, 1) if p == "apple" else 0)
    return {"system": so, "arch": arq, "cpus": os.cpu_count(), "ram_gb": ram, "gpus": gpus, "vram_gb": vram,
            "ffmpeg": bool(shutil.which("ffmpeg") and shutil.which("ffprobe")), "profile": p, **PERFILES[p]}
