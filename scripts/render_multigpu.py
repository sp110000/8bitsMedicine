"""Render de un plano con la ruta industrial en 1..N GPU (un proceso por GPU, segmentos reclamados sin coordinador)
y medida de EXTREMO A EXTREMO: desde la preparación de la escena hasta el MP4 final.

    python3 scripts/render_multigpu.py SPEC --out R [--gpus auto|1|2] [--salida mp4|png] [--seg 48]
                                       [--scale 0.5] [--frames 240] [--mp4 final.mp4] [--json medidas.json]
--frames N alarga la duración del plano a N fotogramas (la cámara queda en su última llave; el mundo sigue su tiempo)
para pruebas sostenidas. La caché de sombreadores del controlador NVIDIA se guarda en R/glcache (reutilizable entre
planos, procesos y episodios de la misma sesión, y entre sesiones si R es persistente).
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))


def n_gpus():
    try:
        return max(1, len(subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True, timeout=20).stdout.strip().splitlines()))
    except Exception:
        return 1


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("spec"); ap.add_argument("--out", default="output/v11/industrial")
    ap.add_argument("--gpus", default="auto"); ap.add_argument("--salida", default="mp4"); ap.add_argument("--seg", type=int, default=48)
    ap.add_argument("--scale", type=float); ap.add_argument("--frames", type=int); ap.add_argument("--mp4")
    ap.add_argument("--json"); ap.add_argument("--etiqueta", default="")
    ap.add_argument("--perfil", choices=["produccion", "maxima"], help="0,75 provisional de producción | 1,0 máxima calidad")
    a = ap.parse_args()
    from studio.render import gpuinfo
    from studio.render.pipeline import carpeta, encoder, ensamblar
    spec = json.loads(Path(a.spec).read_text())
    if a.scale is not None:
        spec["internal_scale"] = a.scale
    elif a.perfil:
        from studio.render.perfiles import PERFILES
        spec["internal_scale"] = PERFILES[a.perfil]["internal_scale"]
    if a.frames:
        spec["duration"] = a.frames / float(spec.get("fps", 24))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tmp_spec = out / f"_spec_{os.getpid()}.json"; tmp_spec.write_text(json.dumps(spec, ensure_ascii=False))
    N = n_gpus() if a.gpus == "auto" else int(a.gpus)
    env = dict(os.environ, __GL_SHADER_DISK_CACHE="1", __GL_SHADER_DISK_CACHE_PATH=str((out / "glcache").resolve()),
               __GL_SHADER_DISK_CACHE_SKIP_CLEANUP="1", __GL_SHADER_DISK_CACHE_SIZE=str(2 * 1024 ** 3))
    (out / "glcache").mkdir(exist_ok=True)
    gpuinfo.preparar_egl_nvidia()
    if os.environ.get("__EGL_VENDOR_LIBRARY_FILENAMES") or "__EGL_VENDOR_LIBRARY_FILENAMES" in os.environ:
        env["__EGL_VENDOR_LIBRARY_FILENAMES"] = os.environ["__EGL_VENDOR_LIBRARY_FILENAMES"]
    t0 = time.time()
    with gpuinfo.Muestreador(dt=0.5) as mu:
        procs = [subprocess.Popen([sys.executable, "-m", "studio.render.pipeline", str(tmp_spec), str(out), a.salida, str(a.seg), str(k), str(N)],
                                  cwd=ROOT, env=dict(env, BYSP_EGL_DEVICE=str(k) if N > 1 else env.get("BYSP_EGL_DEVICE", "")),
                                  stdout=subprocess.PIPE, text=True) for k in range(N)]
        from studio.render.pipeline import dir_rotulos
        KR = int(os.environ.get("BYSP_PROC_ROTULOS", "3")) if (dir_rotulos(spec, out) and os.environ.get("BYSP_ROTULOS_CPU") == "1") else 0  # v5: rótulos en GPU
        rot = [subprocess.Popen([sys.executable, "-m", "studio.render.pipeline", "rotulos", str(tmp_spec), str(out), str(k), str(KR)],
                                cwd=ROOT, env=env, stdout=subprocess.DEVNULL) for k in range(KR)]
        reps = []; errores = []
        for k, p in enumerate(procs):
            o, _ = p.communicate()
            if p.returncode:
                errores.append({"worker": k, "rc": p.returncode})
            reps += [json.loads(l[8:]) for l in o.splitlines() if l.startswith("REPORTE ")]
        for p in rot:
            p.wait()
        t_render = time.time() - t0
        mp4 = Path(a.mp4 or (carpeta(spec, out) / "final.mp4"))
        a1 = time.time(); ensamblar(spec, out, mp4, labels=True, salida=a.salida); t_ens = time.time() - a1
        mu_res = mu.resumen()
    n = int(round(float(spec["duration"]) * float(spec.get("fps", 24)))); total = time.time() - t0
    ts = sorted(v for r in reps for v in r["times_s"].values()); ps = sorted(v for r in reps for v in r["post_s"].values())
    med = {"etiqueta": a.etiqueta, "spec": spec["id"], "internal_scale": spec.get("internal_scale", 1.0), "gpus": N,
           "salida": a.salida, "encoder": encoder()[0] if a.salida == "mp4" else "png", "fotogramas": n,
           "extremo_a_extremo_s": round(total, 1), "render_s": round(t_render, 1), "ensamblado_s": round(t_ens, 1),
           "s_por_fotograma_efectivo": round(total / n, 3), "fps_efectivos": round(n / total, 3),
           "s_fotograma_proceso_mediana": round(ts[len(ts) // 2], 3) if ts else None,
           "post_gpu_lectura_mediana_s": round(ps[len(ps) // 2], 4) if ps else None,
           "preparacion_s": [r.get("preparacion_s") for r in reps], "escritura_hilo_s": [r.get("escritura_s") for r in reps],
           "espera_rotulos_s": [r.get("espera_rotulos_s") for r in reps], "procesos_rotulos": KR,
           "gl": [r.get("gl") for r in reps], "procesos_fallidos": errores,
           "segmentos_por_gpu": {str(r.get("gpu")): len(r["segmentos"]) for r in reps}, "nvidia": mu_res, "mp4": str(mp4), "mp4_mb": round(mp4.stat().st_size / 1e6, 1)}
    print(json.dumps(med, ensure_ascii=False), flush=True)
    if a.json:
        with open(a.json, "a") as fh:
            fh.write(json.dumps(med, ensure_ascii=False) + "\n")
    tmp_spec.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
