"""Verificación de hardware y telemetría GPU del motor 3D (sin dependencias de pago; solo nvidia-smi si existe).

- gl_info(): GL_RENDERER/VENDOR/VERSION del contexto EGL que usa realmente el motor.
- es_software(info): True si GLSL corre en un rasterizador de software (llvmpipe, softpipe, swrast, lavapipe).
- exigir_gpu(): aborta si se pidió GPU y el contexto es de software (evita medir llvmpipe creyendo medir NVIDIA).
- Muestreador: hilo que lee nvidia-smi cada `dt` s (utilización, VRAM usada/total, potencia, temperatura, reloj SM)
  y resume media/p95/máx. Vale para T4/P100 gratuitas en Colab/Kaggle y para estaciones RTX.
"""
import subprocess
import threading
import time

SOFT = ("llvmpipe", "softpipe", "swrast", "lavapipe", "software")
CAMPOS = ["utilization.gpu", "memory.used", "memory.total", "power.draw", "temperature.gpu", "clocks.sm"]


def preparar_egl_nvidia():
    """Kaggle/Colab montan el controlador NVIDIA pero a menudo sin el fichero de proveedor EGL de glvnd: entonces
    EGL cae en Mesa (llvmpipe). Busca libEGL_nvidia.so.0 y apunta glvnd a ella SOLO para este proceso (variable de
    entorno; no toca el sistema salvo un JSON en /tmp). Llamar antes de crear el contexto. → ruta usada o None."""
    import glob
    import json as _json
    import os
    if os.environ.get("__EGL_VENDOR_LIBRARY_FILENAMES"):
        return os.environ["__EGL_VENDOR_LIBRARY_FILENAMES"]
    cands = []
    for pat in ("/usr/lib/x86_64-linux-gnu/libEGL_nvidia.so.0", "/usr/lib64/libEGL_nvidia.so.0", "/usr/local/nvidia/lib64/libEGL_nvidia.so.0",
                "/usr/lib/x86_64-linux-gnu/libEGL_nvidia.so.*", "/usr/local/nvidia/lib*/libEGL_nvidia.so.*", "/opt/**/libEGL_nvidia.so.*"):
        cands += glob.glob(pat, recursive=True)
    if not cands:
        return None
    f = "/tmp/10_nvidia_bysp.json"
    with open(f, "w") as fh:
        _json.dump({"file_format_version": "1.0.0", "ICD": {"library_path": cands[0]}}, fh)
    os.environ["__EGL_VENDOR_LIBRARY_FILENAMES"] = f
    return f


def gl_info():
    preparar_egl_nvidia()
    import moderngl
    t = time.time(); c = moderngl.create_standalone_context(backend="egl")
    i = {k: c.info.get(k) for k in ("GL_RENDERER", "GL_VENDOR", "GL_VERSION")}; i["ctx_s"] = round(time.time() - t, 3)
    c.release(); return i


def es_software(info):
    r = f"{info.get('GL_RENDERER', '')} {info.get('GL_VENDOR', '')}".lower()
    return any(s in r for s in SOFT)


def exigir_gpu(info=None):
    info = info or gl_info()
    if es_software(info) or "nvidia" not in str(info.get("GL_VENDOR", "")).lower() + str(info.get("GL_RENDERER", "")).lower():
        raise RuntimeError(f"GLSL NO corre en GPU NVIDIA: {info}. Revise libegl/controlador (Colab: entorno GPU).")
    return info


def nvidia_smi():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=20).stdout.strip()
        return out or None
    except Exception:
        return None


def _leer():
    out = subprocess.run(["nvidia-smi", f"--query-gpu={','.join(CAMPOS)}", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True, timeout=10).stdout.strip().splitlines()[0]
    v = []
    for x in out.split(","):
        try:
            v.append(float(x))
        except ValueError:
            v.append(None)
    return dict(zip(CAMPOS, v))


class Muestreador:
    def __init__(self, dt=1.0):
        self.dt, self.m, self._stop = dt, [], threading.Event(); self.ok = nvidia_smi() is not None
        self._h = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self._stop.is_set():
            try:
                self.m.append(dict(_leer(), t=time.time()))
            except Exception:
                pass
            self._stop.wait(self.dt)

    def __enter__(self):
        if self.ok:
            self._h.start()
        return self

    def __exit__(self, *a):
        self._stop.set()

    def resumen(self, t0=None, t1=None):
        m = [x for x in self.m if (t0 is None or x["t"] >= t0) and (t1 is None or x["t"] <= t1)]
        if not m:
            return {"muestras": 0}
        r = {"muestras": len(m)}
        for k in CAMPOS:
            v = sorted(x[k] for x in m if x.get(k) is not None)
            if v:
                r[k] = {"media": round(sum(v) / len(v), 1), "p95": v[int(0.95 * (len(v) - 1))], "max": v[-1]}
        return r
