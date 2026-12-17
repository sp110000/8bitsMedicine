"""Banco INDUSTRIAL sostenido (≥ 240 fotogramas por configuración), de extremo a extremo (escena → MP4 final),
para la GPU de Kaggle/Colab o una RTX. Mismo plano y parámetros científicos en todas las configuraciones.

Configuraciones:
  L1.0 / L0.5  ruta CLÁSICA (posproducción numpy en CPU, PNG, codificación final libx264) — línea base
  G1-1.0 / G1-0.5  ruta GPU (post en GPU, escritura asíncrona, MP4 por segmentos con NVENC), 1 GPU
  G2-1.0 / G2-0.5  ídem con 2 GPU (si hay 2)
  P1-1.0  ruta GPU con salida PNG (para comparar píxeles con la clásica)
Calidad: SSIM por fotograma y temporal (tSSIM, parpadeo) de P1-1.0 frente a L1.0 (equivalencia de la ruta GPU) y de
G*-0.5 (MP4 decodificado) frente a L1.0 (producción optimizada frente a Full HD nativo). Comparativa visual MP4
(lado a lado) de la clásica nativa frente a la producción optimizada.

    python3 scripts/bench_industrial.py --out /kaggle/working/industrial [--spec …] [--frames 240] [--solo G1-0.5,…]
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))


def decode(mp4, d):
    d.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp4), str(d / "f%05d.png")], check=True)
    return sorted(d.glob("f*.png"))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="output/v11/industrial")
    ap.add_argument("--spec", default="projects/bysp/tejido3d/A3_organica.shot.json"); ap.add_argument("--frames", type=int, default=240)
    ap.add_argument("--solo"); a = ap.parse_args()
    from studio.render import gpuinfo
    from studio.render.calidad_temporal import comparar
    from studio.render.layers import encode, render_labels
    from studio.render.shot import render_shot
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); J = out / "medidas.jsonl"
    gi = gpuinfo.gl_info(); ng = int(subprocess.run([sys.executable, "-c", "import scripts.render_multigpu as m; print(m.n_gpus())"],
                                                     cwd=ROOT, capture_output=True, text=True).stdout.strip() or 1)
    entorno = dict(gi, nvidia_smi=gpuinfo.nvidia_smi(), gpus=ng, fecha=time.strftime("%Y-%m-%dT%H:%M:%S"))
    print(json.dumps(entorno), flush=True); (out / "entorno.json").write_text(json.dumps(entorno, indent=1))
    spec = json.loads((ROOT / a.spec).read_text()); spec["duration"] = a.frames / float(spec.get("fps", 24))
    sp_f = out / "spec_banco.json"; sp_f.write_text(json.dumps(spec, ensure_ascii=False))
    confs = ["L1.0", "L0.5", "G1-1.0", "G1-0.75", "G1-0.5", "P1-1.0"] + (["G2-1.0", "G2-0.75", "G2-0.5"] if ng >= 2 else [])
    if a.solo:
        confs = [c for c in confs if c in a.solo.split(",")]
    res = {}
    for c in confs:
        sc = float(c.split("-")[-1]) if "-" in c else float(c[1:])
        if c.startswith("L"):                                  # ruta clásica de extremo a extremo
            s = dict(spec, internal_scale=sc); t0 = time.time()
            with gpuinfo.Muestreador(0.5) as mu:
                rep = render_shot(s, out / "clasica", labels=False, log=lambda m: None)
                t1 = time.time(); mp4 = out / f"{c}.mp4"
                lab = render_labels(s, rep["dir"], log=lambda m: None) if (s.get("labels") or s.get("captions")) else None
                encode(rep["dir"], mp4, 24, labels_dir=lab); t2 = time.time()
            ts = sorted(rep["times_s"][str(i)] for i in range(a.frames) if str(i) in rep["times_s"])
            m = {"etiqueta": c, "ruta": "clasica", "internal_scale": sc, "gpus": 1, "fotogramas": a.frames,
                 "extremo_a_extremo_s": round(t2 - t0, 1), "render_s": round(t1 - t0, 1), "ensamblado_s": round(t2 - t1, 1),
                 "s_por_fotograma_efectivo": round((t2 - t0) / a.frames, 3), "fps_efectivos": round(a.frames / (t2 - t0), 3),
                 "s_fotograma_proceso_mediana": ts[len(ts) // 2] if ts else None, "compile_s": rep.get("compile_s"),
                 "nvidia": mu.resumen(), "mp4": str(mp4), "mp4_mb": round(mp4.stat().st_size / 1e6, 1), "dir": rep["dir"]}
            with open(J, "a") as fh:
                fh.write(json.dumps(m, ensure_ascii=False) + "\n")
        else:
            g = int(c[1]); sal = "png" if c.startswith("P") else "mp4"
            subprocess.run([sys.executable, "scripts/render_multigpu.py", str(sp_f), "--out", str(out / "gpu" / c), "--gpus", str(g),
                            "--salida", sal, "--scale", str(sc), "--mp4", str(out / f"{c}.mp4"), "--json", str(J), "--etiqueta", c],
                           cwd=ROOT, check=True)
            m = [json.loads(l) for l in J.read_text().splitlines() if json.loads(l)["etiqueta"] == c][-1]
        res[c] = m; print(json.dumps(m, ensure_ascii=False), flush=True)
    # calidad
    q = {}
    if "L1.0" not in res and "G1-1.0" in res:          # sin la clásica: referencia = Full HD nativo de la ruta GPU decodificado
        res["L1.0"] = {"dir": None}; ref = decode(res["G1-1.0"]["mp4"], out / "dec_ref")[: a.frames]
        for c in ("G1-0.5", "G1-0.75", "G2-0.5", "G2-0.75"):
            if c in res:
                q[f"{c}_mp4_vs_G1-1.0_mp4"] = comparar(ref, decode(res[c]["mp4"], out / f"dec_{c}")[: a.frames])
    elif "L1.0" in res:
        ref = sorted((Path(res["L1.0"]["dir"]) / "master").glob("f*.png"))[: a.frames]
        if "P1-1.0" in res:
            from studio.render.pipeline import carpeta
            pdir = carpeta(dict(spec, internal_scale=1.0), out / "gpu" / "P1-1.0") / "master"
            q["ruta_gpu_png_vs_clasica_1.0"] = comparar(ref, sorted(pdir.glob("f*.png"))[: a.frames])
        for c in ("G1-0.5", "G1-0.75", "G1-1.0", "G2-0.5"):
            if c in res:
                q[f"{c}_mp4_vs_clasica_png_1.0"] = comparar(ref, decode(res[c]["mp4"], out / f"dec_{c}")[: a.frames])
        if "L0.5" in res:
            q["L0.5_png_vs_L1.0"] = comparar(ref, sorted((Path(res["L0.5"]["dir"]) / "master").glob("f*.png"))[: a.frames])
    (out / "calidad.json").write_text(json.dumps(q, ensure_ascii=False, indent=1)); print(json.dumps(q), flush=True)
    # comparativa visual: clásica Full HD nativa | producción optimizada (mejor configuración 0,5)
    best = next((c for c in ("G2-0.75", "G1-0.75", "G2-0.5", "G1-0.5") if c in res), None)
    refc = "L1.0" if res.get("L1.0", {}).get("mp4") else "G1-1.0"
    if best and refc in res:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", res[refc]["mp4"], "-i", res[best]["mp4"], "-filter_complex",
                        "[0:v]scale=540:960[a];[1:v]scale=540:960[b];[a][b]hstack=inputs=2[v]", "-map", "[v]",
                        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(out / f"comparativa_{refc}_vs_{best}.mp4")], check=True)
    print("listo", out)


if __name__ == "__main__":
    main()
