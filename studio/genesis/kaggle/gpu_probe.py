# Kernel de Kaggle: comprueba GPU, instala Blender 4.2 y mide un render Cycles en GPU.
import subprocess, time, json, os
def sh(c): print("$", c); r = subprocess.run(c, shell=True, capture_output=True, text=True); print(r.stdout[-3000:], r.stderr[-2000:]); return r.stdout
rep = {}
rep["nvidia"] = sh("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader")
t = time.time()
sh("cd /kaggle/working && wget -q https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz && tar xf blender-4.2.3-linux-x64.tar.xz && rm blender-4.2.3-linux-x64.tar.xz")
rep["install_s"] = time.time() - t
open("/kaggle/working/t.py", "w").write('''
import bpy, time
p = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA"):
    try:
        p.compute_device_type = kind; p.get_devices(); break
    except Exception as e: print(e)
for d in p.devices: d.use = d.type != "CPU"; print("DEV", d.name, d.type, d.use)
s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "GPU"; s.cycles.samples = 256
s.render.resolution_x, s.render.resolution_y = 1080, 1920
bpy.ops.mesh.primitive_monkey_add(); bpy.ops.object.shade_smooth()
s.render.filepath = "/kaggle/working/probe.png"; t = time.time(); bpy.ops.render.render(write_still=True); print("RENDER_S", time.time() - t, p.compute_device_type)
''')
rep["render"] = sh("/kaggle/working/blender-4.2.3-linux-x64/blender -b --factory-startup --python /kaggle/working/t.py 2>&1 | grep -E 'DEV|RENDER_S|rror'")
json.dump(rep, open("/kaggle/working/probe.json", "w"), indent=1); print(rep)
