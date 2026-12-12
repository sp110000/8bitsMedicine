"""Prueba de concepto Blender · paso 2 (dentro de Blender, sin interfaz):
    blender -b -P scripts/blender/render_cs16.py -- <dir> <malla.obj> <salida.png> <CYCLES|BLENDER_EEVEE_NEXT> <muestras> <escala_res>
Material biológico físico (Principled BSDF con dispersión subsuperficial, relieve procedural, capa húmeda),
luz de estudio de tres puntos con áreas suaves, mundo azul marino tenue; cámara idéntica a la del motor."""
import bpy, json, sys, time, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; d, obj, out, engine, spp, sc = a[0], a[1], a[2], a[3], int(a[4]), float(a[5])
den = a[6] if len(a) > 6 else "OIDN"  # OIDN | OPTIX | NONE
import os; VAR = os.environ.get("BYSP_VARIANTE", "referencia")  # referencia | bysp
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
def piel_bysp():
    """Material biológico propio BySP (variante de trabajo): piel embrionaria mate y translúcida, variación cromática a
    varias escalas, tinte vascular subcutáneo ILUSTRATIVO y pigmento retiniano en el ojo (UNSW16: «pigmento retiniano
    visible» en CS16; tamaño ilustrativo, pendiente de validación). La geometría NIH no se modifica."""
    m = bpy.data.materials.new("bysp_piel_cs16"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.62; b.inputs["Specular IOR Level"].default_value = 0.3
    b.inputs["Coat Weight"].default_value = 0.06; b.inputs["Coat Roughness"].default_value = 0.35
    b.inputs["Subsurface Weight"].default_value = 1.0; b.inputs["Subsurface Radius"].default_value = (1.0, 0.42, 0.26)
    b.inputs["Subsurface Scale"].default_value = 1.1
    co = N.new("ShaderNodeTexCoord")
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.35; n1.inputs["Detail"].default_value = 4
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 3.5; n2.inputs["Detail"].default_value = 10; n2.inputs["Roughness"].default_value = 0.6
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 14.0; vo.feature = "DISTANCE_TO_EDGE"
    ve = N.new("ShaderNodeTexNoise"); ve.inputs["Scale"].default_value = 1.2; ve.inputs["Detail"].default_value = 6
    for n in (n1, n2, vo, ve): Lk(co.outputs["Object"], n.inputs["Vector"])
    vr = N.new("ShaderNodeValToRGB"); vr.color_ramp.elements[0].position = 0.47; vr.color_ramp.elements[1].position = 0.5
    vr.color_ramp.elements[0].color = (0, 0, 0, 1); vr.color_ramp.elements[1].color = (1, 1, 1, 1)
    vr2 = N.new("ShaderNodeValToRGB"); vr2.color_ramp.elements[0].position = 0.5; vr2.color_ramp.elements[1].position = 0.53
    vr2.color_ramp.elements[0].color = (1, 1, 1, 1); vr2.color_ramp.elements[1].color = (0, 0, 0, 1)
    Lk(ve.outputs["Fac"], vr.inputs["Fac"]); Lk(ve.outputs["Fac"], vr2.inputs["Fac"])
    vm = N.new("ShaderNodeMath"); vm.operation = "MULTIPLY"; Lk(vr.outputs["Color"], vm.inputs[0]); Lk(vr2.outputs["Color"], vm.inputs[1])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.66, 0.33, 0.29, 1); cr.color_ramp.elements[1].color = (0.86, 0.55, 0.47, 1)
    Lk(n1.outputs["Fac"], cr.inputs["Fac"])
    mv = N.new("ShaderNodeMix"); mv.data_type = "RGBA"; mv.inputs[7].default_value = (0.55, 0.16, 0.16, 1)
    vf = N.new("ShaderNodeMath"); vf.operation = "MULTIPLY"; vf.inputs[1].default_value = 0.35; Lk(vm.outputs[0], vf.inputs[0])
    Lk(vf.outputs[0], mv.inputs[0]); Lk(cr.outputs["Color"], mv.inputs[6])
    col = mv.outputs[2]
    if os.path.exists(f"{d}/anclas_nih.json"):  # pigmento retiniano: máscara por distancia al ancla ocular
        ojo = json.load(open(f"{d}/anclas_nih.json"))["ojo"]
        dist = N.new("ShaderNodeVectorMath"); dist.operation = "DISTANCE"; dist.inputs[1].default_value = ob.matrix_world.inverted() @ Y2Z(ojo)
        Lk(co.outputs["Object"], dist.inputs[0])
        er = N.new("ShaderNodeMapRange"); er.inputs[1].default_value = 0.6; er.inputs[2].default_value = 0.9
        Lk(dist.outputs["Value"], er.inputs[0])
        me = N.new("ShaderNodeMix"); me.data_type = "RGBA"; me.inputs[6].default_value = (0.05, 0.03, 0.035, 1)
        Lk(er.outputs[0], me.inputs[0]); Lk(col, me.inputs[7]); col = me.outputs[2]
    Lk(col, b.inputs["Base Color"])
    h = N.new("ShaderNodeMath"); h.operation = "ADD"; Lk(n2.outputs["Fac"], h.inputs[0])
    h2 = N.new("ShaderNodeMath"); h2.operation = "MULTIPLY"; h2.inputs[1].default_value = 0.25; Lk(vo.outputs["Distance"], h2.inputs[0]); Lk(h2.outputs[0], h.inputs[1])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.22; bp.inputs["Distance"].default_value = 0.04
    Lk(h.outputs[0], bp.inputs["Height"]); Lk(bp.outputs["Normal"], b.inputs["Normal"])
    return m
sk = piel_bysp() if VAR == "bysp" else piel(); eye = simple("pigmento_retiniano", (0.03, 0.02, 0.03), 0.15)
if len(ob.material_slots) == 0: ob.data.materials.append(sk)
for s in ob.material_slots:
    s.material = eye if (s.material and ("retina" in s.material.name or "lens" in s.material.name)) else sk
C = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.scene.collection.objects.link(C)
import os; _k = float(os.environ.get("BYSP_DIST", "1")); C.location = Y2Z(cam["target"]) + (Y2Z(cam["eye"]) - Y2Z(cam["target"])) * _k; C.rotation_mode = "QUATERNION"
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
    sc_.cycles.device = "GPU" if gpu else "CPU"; sc_.cycles.samples = spp; sc_.cycles.use_denoising = den != "NONE"; sc_.cycles.denoiser = "OPTIX" if den == "OPTIX" else "OPENIMAGEDENOISE"; sc_.cycles.max_bounces = 6
else:
    sc_.eevee.taa_render_samples = spp
sc_.render.filepath = out
if os.environ.get("BYSP_SECUENCIA"):
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ep00_secuencia.py")).read()); raise SystemExit(0)
from bpy_extras.object_utils import world_to_camera_view as _w2c
_an = f"{d}/anclas_nih.json"
if os.path.exists(_an) and obj.endswith("nih_cs16.obj"):
    bpy.context.view_layer.update(); _A = json.load(open(_an)); _r = {}
    for _k2, _v in _A.items():
        if isinstance(_v, list) and len(_v) == 3:
            _p = Y2Z(_v); _c = _w2c(sc_, C, _p); _q = Y2Z(_v) + Vector((1 / _A["mm_per_unit"], 0, 0))
            _c2 = _w2c(sc_, C, _q); _r[_k2] = [_c.x, 1 - _c.y, _c2.x, 1 - _c2.y]
    json.dump(_r, open(out + ".anclas.json", "w"), indent=1)
t0 = time.time(); bpy.ops.render.render(write_still=True)
print(f"TIEMPO_RENDER {time.time() - t0:.1f}s"); print(f"CONFIG {engine} {spp} {den} {VAR} {sc_.render.resolution_x}x{sc_.render.resolution_y}")
