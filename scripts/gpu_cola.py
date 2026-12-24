"""Cola persistente de render para GPU gratuitas (Kaggle, Colab) y estaciones NVIDIA RTX propias.

Principios (cuotas y condiciones de los proveedores; ver docs/v11/GPU_INFRA.md):
- Una sola sesión y una sola cuenta: no reparte trabajo entre cuentas ni elude límites; respeta el presupuesto.
- Presupuesto de tiempo (--budget-min): para LIMPIAMENTE antes de agotar la sesión (Kaggle 12 h por sesión y cuota
  semanal de GPU; Colab duración variable). Para entre fotogramas: nunca deja un PNG a medias (escritura atómica).
- Estado en disco persistente (--root): /kaggle/working (sale como «output» del cuaderno), Google Drive montado en
  Colab, o un disco local. Al reanudar, render_shot salta los fotogramas ya escritos: recuperación de interrupciones.
- Arrendamientos: un trabajo «en curso» cuyo arrendamiento caduca (sesión muerta) vuelve a «pendiente».
- Verifica que GLSL corre en NVIDIA (no llvmpipe) salvo --permitir-cpu, y registra telemetría (VRAM, utilización).

    python3 scripts/gpu_cola.py add  --root R SPEC [--scale 0.5|1.0] [--frames a:b] [--prio N]
    python3 scripts/gpu_cola.py run  --root R [--budget-min 600] [--permitir-cpu]
    python3 scripts/gpu_cola.py ver  --root R
"""
import argparse
import fcntl
import json
import os
import socket
import statistics
import sys
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
LEASE_S = 15 * 60


@contextmanager
def _cola(root):
    root.mkdir(parents=True, exist_ok=True); lk = open(root / "cola.lock", "w"); fcntl.flock(lk, fcntl.LOCK_EX)
    f = root / "cola.json"
    try:
        q = json.loads(f.read_text()) if f.exists() else {"trabajos": []}
        yield q
        tmp = root / ".cola.tmp"; tmp.write_text(json.dumps(q, ensure_ascii=False, indent=1)); os.replace(tmp, f)
    finally:
        fcntl.flock(lk, fcntl.LOCK_UN); lk.close()


def add(root, spec_path, scale, frames, prio):
    spec = json.loads(Path(spec_path).read_text())
    if scale is not None:
        spec["internal_scale"] = scale            # 1.0 = Full HD nativo (máxima calidad), siempre disponible
    from studio.render.shot import shot_hash
    jid = f"{spec['id']}@{spec.get('internal_scale', 1.0)}:{frames or 'all'}"
    with _cola(root) as q:
        if any(t["id"] == jid for t in q["trabajos"]):
            print("ya en cola:", jid); return
        q["trabajos"].append({"id": jid, "spec": spec, "frames": frames, "prio": prio, "estado": "pendiente",
                              "hash": shot_hash(spec), "intentos": 0, "creado": time.time()})
    print("añadido:", jid)


def _tomar(root):
    now = time.time(); host = f"{socket.gethostname()}:{os.getpid()}"
    with _cola(root) as q:
        for t in q["trabajos"]:
            if t["estado"] == "en_curso" and t.get("lease", 0) < now:
                t["estado"] = "pendiente"            # sesión anterior muerta: se reanuda donde quedó
        pend = sorted((t for t in q["trabajos"] if t["estado"] == "pendiente"), key=lambda t: (-t["prio"], t["creado"]))
        if not pend:
            return None
        t = pend[0]; t.update(estado="en_curso", lease=now + LEASE_S, host=host, intentos=t["intentos"] + 1)
        return dict(t)


def _actualizar(root, jid, **kv):
    with _cola(root) as q:
        for t in q["trabajos"]:
            if t["id"] == jid:
                t.update(kv)


def _completo(rep, fr):
    if fr is None:
        return bool(rep.get("complete"))
    m = Path(rep["dir"]) / "master"; return all((m / f"f{i:05d}.png").exists() for i in fr)


def run(root, budget_min, permitir_cpu):
    from studio.render import gpuinfo
    from studio.render.shot import render_shot
    info = gpuinfo.gl_info(); info["nvidia_smi"] = gpuinfo.nvidia_smi(); print(json.dumps(info), flush=True)
    if not permitir_cpu:
        gpuinfo.exigir_gpu(info)
    fin = time.time() + budget_min * 60
    while time.time() < fin:
        t = _tomar(root)
        if not t:
            print("cola vacía"); break
        fr = None
        if t["frames"]:
            a, b = map(int, t["frames"].split(":")); fr = list(range(a, b))
        ult = [0.0]

        def parar(jid=t["id"]):                       # se llama antes de cada fotograma: latido del arrendamiento
            if time.time() - ult[0] > 60:
                ult[0] = time.time(); _actualizar(root, jid, lease=time.time() + LEASE_S)
            return time.time() > fin

        log = lambda m: print(time.strftime("%H:%M:%S"), m, flush=True)  # noqa: E731
        with gpuinfo.Muestreador() as mu:
            t0 = time.time()
            rep = render_shot(t["spec"], root / "shots", frames=fr, log=log, should_stop=parar)
        tiempos = [v for k, v in sorted(rep.get("times_s", {}).items(), key=lambda kv: int(kv[0]))
                   if fr is None or int(k) in fr]
        med = {"gl": info.get("GL_RENDERER"), "pared_s": round(time.time() - t0, 1), "fotogramas": len(tiempos), "compile_s": rep.get("compile_s"),
               "primer_f_s": tiempos[0] if tiempos else None,                  # incluye compilación JIT
               "sostenido_s_mediana": round(statistics.median(tiempos[1:]), 3) if len(tiempos) > 1 else None,
               "gpu": mu.resumen()}
        _actualizar(root, t["id"], estado="hecho" if _completo(rep, fr) else "pendiente",
                    dir=str(rep.get("dir")), medidas=t.get("medidas", []) + [med], lease=0)
        print(json.dumps(med, ensure_ascii=False), flush=True)
    print("fin de presupuesto o cola", time.strftime("%H:%M:%S"))


def ver(root):
    with _cola(root) as q:
        for t in q["trabajos"]:
            m = (t.get("medidas") or [{}])[-1]
            print(f"{t['estado']:9s} {t['id']:40s} intentos={t['intentos']} sostenido={m.get('sostenido_s_mediana')}")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["add", "run", "ver"]); ap.add_argument("spec", nargs="?")
    ap.add_argument("--root", default="output/v11/cola_gpu"); ap.add_argument("--scale", type=float)
    ap.add_argument("--frames"); ap.add_argument("--prio", type=int, default=0)
    ap.add_argument("--budget-min", type=float, default=600); ap.add_argument("--permitir-cpu", action="store_true")
    a = ap.parse_args(); root = Path(a.root)
    if a.cmd == "add":
        add(root, a.spec, a.scale, a.frames, a.prio)
    elif a.cmd == "run":
        run(root, a.budget_min, a.permitir_cpu)
    else:
        ver(root)


if __name__ == "__main__":
    main()
