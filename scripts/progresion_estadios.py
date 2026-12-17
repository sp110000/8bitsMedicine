"""Progresión entre estadios (biblioteca Carnegie u otra serie de planos): renderiza cada plano con la ruta
industrial (render_multigpu, perfil elegido) y los une con fundidos encadenados (ffmpeg xfade) sin recodificar
cada plano más de una vez. Reutilizable para cualquier serie de estados morfológicos discretos.

    python3 scripts/progresion_estadios.py DIR_SPECS --out OUT --mp4 final.mp4 [--perfil produccion] [--fundido 0.5]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("dir"); ap.add_argument("--out", required=True); ap.add_argument("--mp4", required=True)
    ap.add_argument("--perfil", default="produccion"); ap.add_argument("--fundido", type=float, default=0.5); a = ap.parse_args()
    specs = sorted(Path(a.dir).glob("*.shot.json")); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); parts, med = [], []
    for sp in specs:
        mp = out / (sp.name.split(".")[0] + ".mp4")
        r = subprocess.run([sys.executable, str(ROOT / "scripts/render_multigpu.py"), str(sp), "--out", str(out / "w"), "--perfil", a.perfil,
                            "--mp4", str(mp), "--etiqueta", sp.stem], capture_output=True, text=True, cwd=ROOT)
        line = [x for x in r.stdout.splitlines() if x.startswith("{")]
        med.append(json.loads(line[-1]) if line else {"error": r.stderr[-4000:]})
        if not line:
            print(r.stderr[-4000:], flush=True)
        parts.append((mp, json.loads(sp.read_text())["duration"]))
        print(json.dumps(med[-1], ensure_ascii=False)[:400], flush=True)
    inp, fl, off, prev = [], [], 0.0, "[a0]"
    for i, (mp, d) in enumerate(parts):
        inp += ["-i", str(mp)]; fl.append(f"[{i}:v]settb=AVTB,fps=24[a{i}]")      # misma base de tiempos para xfade
        if i:
            off += parts[i - 1][1] - a.fundido; lab = f"[v{i}]"
            fl.append(f"{prev}[a{i}]xfade=transition=fade:duration={a.fundido}:offset={off:.3f}{lab}"); prev = lab
    cmd = ["ffmpeg", "-y", "-v", "error"] + inp + (["-filter_complex", ";".join(fl), "-map", prev] if fl else []) + \
          ["-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", a.mp4]
    subprocess.run(cmd, check=True)
    json.dump(med, open(out / "medidas_progresion.json", "w"), ensure_ascii=False, indent=1); print("listo", a.mp4)


if __name__ == "__main__":
    main()
