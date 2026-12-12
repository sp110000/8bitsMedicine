"""Prueba de concepto Blender · paso 2 (dentro de Blender, sin interfaz):
    blender -b -P scripts/blender/render_cs16.py -- <dir> <malla.obj> <salida.png> <CYCLES|BLENDER_EEVEE_NEXT> <muestras> <escala_res>
Material biológico físico (Principled BSDF con dispersión subsuperficial, relieve procedural, capa húmeda),
luz de estudio de tres puntos con áreas suaves, mundo azul marino tenue; cámara idéntica a la del motor."""
import bpy, json, sys, time, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; d, obj, out, engine, spp, sc = a[0], a[1], a[2], a[3], int(a[4]), float(a[5])
cam = json.load(open(f"{d}/camara.json"))
bpy.ops.wm.read_factory_settings(use_empty=True)
def Y2Z(p): return Vector((p[0], -p[2], p[1]))  # motor (Y arriba) → Blender (Z arriba)
bpy.ops.wm.obj_import(filepath=f"{d}/{obj}", forward_axis="NEGATIVE_Z", up_axis="Y")
ob = bpy.context.selected_objects[0]; bpy.ops.object.shade_smooth()
def piel():
    m = bpy.data.materials.new("piel_embrionaria"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.78, 0.42, 0.37, 1); b.inputs["Roughness"].default_value = 0.42
    b.inputs["Subsurface Weight"].default_value = 1.0; b.inputs["Subsurface Radius"].default_value = (1.0, 0.38, 0.22)
    b.inputs["Subsurface Scale"].default_value = 0.6; b.inputs["Coat Weight"].default_value = 0.25; b.inputs["Coat Roughness"].default_value = 0.2
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.6; n.inputs["Detail"].default_value = 8
    n2 = nt.nodes.new("ShaderNodeTexVoronoi"); n2.inputs["Scale"].default_value = 9.0
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12; bp.inputs["Distance"].default_value = 0.05
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "ADD"
    nt.links.new(n.outputs["Fac"], mx.inputs[0]); nt.links.new(n2.outputs["Distance"], mx.inputs[1])
    nt.links.new(mx.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.62, 0.30, 0.28, 1); cr.color_ramp.elements[1].color = (0.86, 0.52, 0.45, 1)
    nt.links.new(n.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    return m
def simple(name, rgb, rough=0.3):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough; return m
sk = piel(); eye = simple("pigmento_retiniano", (0.03, 0.02, 0.03), 0.15)
if len(ob.material_slots) == 0: ob.data.materials.append(sk)
for s in ob.material_slots:
    s.material = eye if (s.material and ("retina" in s.material.name or "lens" in s.material.name)) else sk
C = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.scene.collection.objects.link(C)
C.location = Y2Z(cam["eye"]); C.rotation_mode = "QUATERNION"
C.rotation_quaternion = (Y2Z(cam["target"]) - C.location).to_track_quat("-Z", "Y")
C.data.sensor_fit = "VERTICAL"; C.data.angle_y = math.radians(cam["fov_v"])
C.data.dof.use_dof = True; C.data.dof.focus_distance = (Y2Z(cam["target"]) - C.location).length; C.data.dof.aperture_fstop = 2.8
sc_ = bpy.context.scene; sc_.camera = C
tgt = Y2Z(cam["target"]); fw = (tgt - C.location).normalized()
def area(name, pos, power, size, col):
    L = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA")); L.data.energy = power; L.data.size = size; L.data.color = col
    L.location = pos; L.rotation_mode = "QUATERNION"; L.rotation_quaternion = (tgt - pos).to_track_quat("-Z", "Y"); sc_.collection.objects.link(L)
rt = fw.cross(Vector((0, 0, 1))).normalized(); upv = rt.cross(fw)
area("clave", tgt - fw * 60 - rt * 45 + upv * 50, 60000, 40, (1.0, 0.95, 0.88))
area("relleno", tgt - fw * 50 + rt * 55 - upv * 10, 12000, 50, (0.75, 0.85, 1.0))
area("contra", tgt + fw * 45 + upv * 30 + rt * 20, 40000, 25, (1.0, 0.8, 0.7))
w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.006, 0.009, 0.018, 1); sc_.world = w
sc_.render.engine = engine; sc_.render.resolution_x = int(cam["res"][0] * sc); sc_.render.resolution_y = int(cam["res"][1] * sc)
sc_.view_settings.view_transform = "AgX"; sc_.view_settings.look = "AgX - Medium High Contrast"
if engine == "CYCLES":
    import os; gpu = os.environ.get("BYSP_GPU")  # "OPTIX" o "CUDA" (p. ej. Google Colab con T4); por defecto CPU
    if gpu:
        pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = gpu; pr.get_devices()
        for dv in pr.devices: dv.use = dv.type == gpu
    sc_.cycles.device = "GPU" if gpu else "CPU"; sc_.cycles.samples = spp; sc_.cycles.use_denoising = True; sc_.cycles.max_bounces = 6
else:
    sc_.eevee.taa_render_samples = spp
sc_.render.filepath = out; t0 = time.time(); bpy.ops.render.render(write_still=True)
print(f"TIEMPO_RENDER {time.time() - t0:.1f}s")
