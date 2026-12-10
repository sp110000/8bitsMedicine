"""Comparativa de motores sobre el MISMO sujeto (V8.1): embrión CS13 + saco vitelino, mismo encuadre.

  A) V8 «cine» 2.5D (fotograma del episodio de referencia, mismo tema)
  B) Blender EEVEE (bpy, malla exportada desde la misma SDF)          — opcional, si bpy está instalado
  C) Blender Cycles CPU 64 spp (misma malla)                          — opcional
  D) cine3d (ModernGL SDF + pipeline de píxel) · looks atlas / biolum / dramatico

Mide tiempos por fotograma y guarda docs/v81/motores/{comparativa.png, tiempos.json}.
Uso: python tools/compare_engines.py [--no-blender]
"""
from __future__ import annotations
import argparse, json, subprocess, sys, time, os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "docs/v81/motores"
EYE, TGT, FOV = [0, -4, 100], [0, -6, 0], 42

BLENDER_SCRIPT = r'''
import bpy, sys, json, time
obj, out, eng, cols = sys.argv[-4], sys.argv[-3], sys.argv[-2], json.loads(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.wm.obj_import(filepath=obj, forward_axis='NEGATIVE_Z', up_axis='Y')
for ob in bpy.context.selected_objects:
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.shade_smooth()
    for slot in ob.material_slots:
        m = slot.material; m.use_nodes = True; b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*cols.get(m.name.split('.')[0], [0.7, 0.4, 0.4]), 1)
        b.inputs["Roughness"].default_value = 0.55; b.inputs["Subsurface Weight"].default_value = 0.15
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.01, 0.012, 0.03, 1)
bpy.ops.object.light_add(type='SUN', rotation=(0.9, -0.5, 0.6)); bpy.context.active_object.data.energy = 3.5
bpy.ops.object.light_add(type='SUN', rotation=(-0.8, 0.6, -2.4)); bpy.context.active_object.data.energy = 0.8
bpy.ops.object.empty_add(location=(0, 0, -6)); tgt = bpy.context.active_object
bpy.ops.object.camera_add(location=(0, -100, -4)); cam = bpy.context.active_object
cam.data.sensor_fit = 'VERTICAL'; cam.data.angle_y = 0.733
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'; sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y = 540, 960; sc.render.filepath = out; sc.render.engine = eng
if eng == 'CYCLES': sc.cycles.device = 'CPU'; sc.cycles.samples = 64
bpy.ops.render.render(write_still=True)            # 1.ª: incluye compilación de shaders
t = time.time(); bpy.ops.render.render(write_still=True); print("SECONDS", time.time() - t)
'''


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--no-blender", action="store_true"); a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True); times = {}
    from studio.cine3d.library import compose
    from studio.cine3d.renderer import Renderer3D, export_obj, gl_info
    from studio.cine3d.looks import BASE
    root, A, _ = compose({"entities": [{"id": "emb", "type": "embryo_cs13"}, {"id": "ys", "type": "yolk_sac"}]})
    panels = []
    ref = ROOT / "docs/v8/comparativa/V8_escena1.png"
    if ref.exists():
        panels.append(("V8 · 2.5D (otro encuadre)", Image.open(ref).convert("RGB").resize((540, 960), Image.NEAREST)))
    if not a.no_blender:
        try:
            import bpy  # noqa: F401
            obj = OUT / "embrion.obj"; info = export_obj(root, obj, [-48, -58, -26], [48, 38, 26], 160)
            times["mesh_export"] = info
            cols = {k: [(c / 255) ** 2.2 for c in v[0][len(v[0]) * 2 // 3]] for k, v in BASE.items()}
            scr = OUT / "_bl.py"; scr.write_text(BLENDER_SCRIPT)
            for eng, lab in (("BLENDER_EEVEE", "Blender EEVEE"), ("CYCLES", "Blender Cycles CPU 64 spp")):
                png = OUT / f"blender_{eng.lower()}.png"
                r = subprocess.run([sys.executable, str(scr), str(obj), str(png), eng, json.dumps(cols)], capture_output=True, text=True, timeout=1800)
                s = [l for l in r.stdout.splitlines() if l.startswith("SECONDS")]
                times[eng] = round(float(s[-1].split()[1]), 2) if s else None
                if png.exists(): panels.append((f"{lab} · {times[eng]} s", Image.open(png).convert("RGB")))
            scr.unlink(); obj.unlink()
        except ImportError:
            times["blender"] = "bpy no instalado"
    for look in ("atlas", "biolum", "dramatico"):
        R = Renderer3D(root, 540, 960, look, ss=2)
        t = time.time(); R.render(0.0, EYE, TGT, fov=FOV); times[f"cine3d_{look}_first"] = round(time.time() - t, 2)
        t = time.time(); img = R.render(0.0, EYE, TGT, fov=FOV); times[f"cine3d_{look}"] = round(time.time() - t, 2)
        Image.fromarray(img).save(OUT / f"cine3d_{look}.png")
        panels.append((f"cine3d · {look} · {times[f'cine3d_{look}']} s", Image.fromarray(img).resize((540, 960), Image.NEAREST)))
    times["gl"] = gl_info()
    W = 546 * len(panels); S = Image.new("RGB", (W, 1010), (10, 8, 20)); d = ImageDraw.Draw(S)
    from studio.engine.render import font
    for i, (lab, im) in enumerate(panels):
        S.paste(im, (i * 546, 50)); d.text((i * 546 + 10, 12), lab, font=font("bold", 22), fill=(240, 230, 210))
    S.save(OUT / "comparativa.png", optimize=True)
    (OUT / "tiempos.json").write_text(json.dumps(times, indent=1, ensure_ascii=False))
    print(json.dumps(times, ensure_ascii=False))


if __name__ == "__main__":
    main()
