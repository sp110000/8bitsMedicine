"""Fase A.5 · hojas de contacto comparativas (montaje; no renderiza).
  cs16  : filas = vistas; columnas = v1.1 | NIH (referencia) | v1.2 candidata
  c1    : filas = cámaras/estado; columnas = A | B | C | D, para v1.1 (A.4) y v2
  arte  : filas = motivos; columnas = variante A | B | C (miniaturas; las imágenes 1080×1920 están aparte)
Uso: python scripts/fase_a5_hojas.py {cs16|c1|arte} OUT.png"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.engine.render import font
O = Path("output/fase_a5")


def sheet(rows, cols, get, title, out, tw=230):
    th = int(tw * 16 / 9); W = 150 + len(cols) * (tw + 8); H = 70 + len(rows) * (th + 8) + 30
    im = Image.new("RGB", (W, H), (6, 9, 26)); d = ImageDraw.Draw(im)
    d.text((10, 10), title, font=font("bold", 20), fill=(240, 232, 216))
    for j, c in enumerate(cols): d.text((150 + j * (tw + 8), 44), c, font=font("bold", 15), fill=(255, 214, 120))
    for i, r in enumerate(rows):
        y = 70 + i * (th + 8); d.text((8, y + th // 2 - 8), r, font=font("reg", 14), fill=(200, 206, 226))
        for j, c in enumerate(cols):
            p = get(r, c)
            if p and Path(p).exists():
                im.paste(Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS), (150 + j * (tw + 8), y))
            else:
                d.text((150 + j * (tw + 8) + 10, y + 10), "—", font=font("reg", 14), fill=(120, 120, 140))
    d.text((10, H - 24), "Propuesta experimental · no aprobada · la validación anatómica y artística corresponde a la dirección",
           font=font("reg", 13), fill=(160, 166, 190))
    im.save(out); print(out, im.size)


kind, out = sys.argv[1], sys.argv[2]
if kind == "cs16":
    views = ["lat_izq", "lat_der", "ventral", "dorsal", "oblicua_ant", "craneal_lat", "craneal_ant", "mano", "pie", "cardiaca", "caudal"]
    src = {"v1.1": lambda v: O / f"cs16_v12/{v}_v11_t0_000.png", "NIH (ref.)": lambda v: O / f"cs16_nih/{v}_nih.png",
           "v1.2 cand.": lambda v: O / f"cs16_v12/{v}_v12_t0_000.png"}
    sheet(views, list(src), lambda r, c: src[c](r), "8BM · Fase A.5 · CS16 · v1.1 | referencia NIH 3DPX-016953 | v1.2 candidata (luz neutra)", out, tw=200)
elif kind == "c1":
    rows = [f"{v} {cam}" for v in ("v11", "v2") for cam in ("frontal", "nucleo")] + ["v11 migracion", "v2 migracion"]
    def g(r, c):
        v, cam = r.split()
        if cam == "migracion" and c == "D": return None
        return O / f"c1_v2/{v}_{c}_{cam}_t0_400.png"
    sheet(rows, ["A", "B", "C", "D"], g, "8BM · Fase A.5 · C-1 v1.1 (A.4) frente a C-1 v2 · A superficie · B transparencia (convención) · C corte · D revelación", out, tw=200)
elif kind == "arte":
    subj = ["1_embrion", "2_craneal", "3_celula", "4_corte", "5_migracion"]
    sheet(subj, ["A atlas_v2", "B atlas_pixel", "C atlas_hd2d"], lambda r, c: O / f"arte_{c[0]}/{r}_t0_400.png",
          "8BM · Fase A.5 · dirección artística · misma geometría, cámara y composición", out, tw=300)
