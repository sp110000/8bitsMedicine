"""Fase A · imágenes fijas de validación anatómica del embrión CS16 y hoja de contacto.

Uso: python scripts/fase_a_stills.py OUT_DIR [--ss 2] [--only id1,id2]
Renderiza solo fotogramas sueltos (no anima, no renderiza episodios). Deterministas.
"""
from __future__ import annotations
import argparse, json, os, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.cine3d.director import Director
from studio.cine3d.library import compose
from studio.engine.render import font

PLAN = Path(__file__).resolve().parent.parent / "plans" / "cine3d_fase_a" / "fase_a_validacion_cs16.json"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--ss", type=int, default=2)
    ap.add_argument("--only", default=""); ap.add_argument("--plan", default=str(PLAN)); ap.add_argument("--title", default="8BM · Fase A · CS16 — hoja de contacto para validación anatómica (PROPUESTA, no aprobada)")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    plan = json.loads(Path(a.plan).read_text())
    # ruta aórtica de la propia entidad → flujo del mecanismo `latido` (sin coordenadas copiadas a mano)
    for s in plan["shots"]:
        if (s.get("mechanism") or {}).get("type") == "latido":
            _, A, _ = compose(plan["scenes"][s["scene"]])
            s["mechanism"]["params"]["vessel"] = [np.round(q, 3).tolist() for q in A["e.aorta_path"]]
    D = Director(plan, ss=a.ss); tl, _ = D.timeline(); log = []
    only = set(x for x in a.only.split(",") if x)
    for (t0, t1, s) in tl:
        for tt in s.get("stills", [0.0]):
            sid = f"{s['id']}_t{tt:.3f}".replace(".", "_")
            if only and s["id"] not in only and not any(s["id"].startswith(o) for o in only): continue
            c = time.time(); img, _ = D.frame(t0 + tt); dt = time.time() - c
            Image.fromarray(img).save(out / f"{sid}.png"); log.append({"still": sid, "shot": s["id"], "t": tt, "s": round(dt, 2),
                                                                        "caption": s.get("intent", "")})
            print(f"{sid}: {dt:.2f} s", flush=True)
    (out / "stills.json").write_text(json.dumps(log, indent=1, ensure_ascii=False))
    contact(out, log, title=a.title, cols=int(os.environ.get("COLS", 4)))


def contact(out, log, cols=4, tw=270, title=""):
    ims = [(Image.open(out / f"{e['still']}.png"), e) for e in log]
    th = int(tw * ims[0][0].height / ims[0][0].width); cap = 64
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * 10, ((len(ims) + cols - 1) // cols) * (th + cap + 10) + 70), (6, 9, 26))
    d = ImageDraw.Draw(sheet); f2 = font("reg", 13)
    from studio.engine.render import wrap
    W = sheet.width; fs = 22
    while fs > 12 and font("bold", fs).getlength(title) > W - 20 and len(wrap(title, font("bold", fs), W - 20)) > 2: fs -= 1
    f1 = font("bold", fs); tl = wrap(title, f1, W - 20)[:2]
    for j, ln in enumerate(tl): d.text((10, 8 + j * (fs + 4)), ln, font=f1, fill=(240, 232, 216))  # título completo: se ajusta, no se recorta
    for i, (im, e) in enumerate(ims):
        x = 10 + (i % cols) * (tw + 10); y = 60 + (i // cols) * (th + cap + 10)
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (x, y))
        from studio.engine.render import wrap
        for j, ln in enumerate(wrap(f"{e['still']} — {e['caption']}", f2, tw)[:4]):
            d.text((x, y + th + 4 + j * 15), ln, font=f2, fill=(200, 206, 226))
    sheet.save(out / "HOJA_CONTACTO_CS16.png")


if __name__ == "__main__":
    main()
