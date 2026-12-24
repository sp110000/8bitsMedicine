"""Hoja de contacto y comparación interna con el storyboard (uso de revisión, no entra en el episodio)."""
import sys, os
from PIL import Image, ImageDraw
SRC, REF, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
ORDER = "P01 P02 P03 P04 P05 P06 P07 P08A P08B P09 P10".split()
ref = Image.open(REF).convert("RGB")
def panel(i):  # rejilla 4x3 del storyboard
    c, r = i % 4, i // 4; return ref.crop((c * 272 + 4, r * 483 + 2, c * 272 + 266, r * 483 + 446))
w, h = 270, 480
cs = Image.new("RGB", (w * 6, h * 2), (8, 8, 10)); d = ImageDraw.Draw(cs)
cmp = Image.new("RGB", (w * 2 * 4 + 30, (h + 24) * 3), (8, 8, 10)); dc = ImageDraw.Draw(cmp)
for i, p in enumerate(ORDER):
    f = f"{SRC}/{p}.png"
    im = Image.open(f).convert("RGB").resize((w, h), Image.LANCZOS) if os.path.exists(f) else Image.new("RGB", (w, h), (60, 0, 0))
    cs.paste(im, ((i % 6) * w, (i // 6) * h)); d.text(((i % 6) * w + 8, (i // 6) * h + 8), p, fill=(255, 220, 0))
    x, y = (i % 4) * (2 * w + 10), (i // 4) * (h + 24)
    cmp.paste(panel(i).resize((w, h)), (x, y)); cmp.paste(im, (x + w, y))
    dc.text((x + 4, y + h + 6), f"{p}  storyboard | V1 Blender", fill=(230, 230, 230))
cs.save(f"{OUT}/contact_sheet_v1.jpg", quality=90); cmp.save(f"{OUT}/comparacion_storyboard_v1.jpg", quality=88)
