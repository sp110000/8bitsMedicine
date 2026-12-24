"""Utilidades comunes para las escenas Blender de GÉNESIS (se ejecutan dentro de Blender)."""
from __future__ import annotations
import math, os, sys, time, json
import bpy, bmesh
from mathutils import Vector

W, H = 1080, 1920


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.render.fps = 24
    return sc


def use_gpu():
    """Activa OptiX/CUDA si existe (Kaggle); si no, CPU."""
    try:
        p = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA"):
            try:
                p.compute_device_type = kind; p.get_devices()
                gpus = [d for d in p.devices if d.type == kind]
                if gpus:
                    for d in p.devices: d.use = d.type == kind
                    bpy.context.scene.cycles.device = "GPU"; return kind
            except TypeError:
                pass
    except Exception:
        pass
    bpy.context.scene.cycles.device = "CPU"; return "CPU"


def link(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj); return obj


def camera(loc, look_at, lens=35, sensor=36, dof_obj=None, fstop=2.8, focus_dist=None, roll=0.0):
    cam = link(bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM")))
    cam.location = loc; cam.data.lens = lens; cam.data.sensor_width = sensor; cam.data.clip_start = 0.005; cam.data.clip_end = 1e5
    d = Vector(look_at) - Vector(loc)
    q = d.to_track_quat("-Z", "Y"); cam.rotation_euler = q.to_euler(); cam.rotation_euler.rotate_axis("Z", roll)
    if focus_dist or dof_obj:
        cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = fstop
        if dof_obj: cam.data.dof.focus_object = dof_obj
        else: cam.data.dof.focus_distance = focus_dist
    bpy.context.scene.camera = cam
    return cam


def sun(rot, energy=4.0, angle=0.0093, color=(1, 0.96, 0.9)):
    L = link(bpy.data.objects.new("SUN", bpy.data.lights.new("SUN", "SUN")))
    L.data.energy = energy; L.data.angle = angle; L.data.color = color; L.rotation_euler = rot
    return L


def world_color(c=(0, 0, 0), strength=1.0):
    w = bpy.data.worlds.new("W"); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (*c, 1); bg.inputs[1].default_value = strength
    return w


def world_sky(sun_elev_deg=8, sun_rot_deg=0, strength=1.0, altitude=0, air=1.0, dust=1.0, ozone=1.0):
    w = bpy.data.worlds.new("W"); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; sky = nt.nodes.new("ShaderNodeTexSky"); sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(sun_elev_deg); sky.sun_rotation = math.radians(sun_rot_deg)
    sky.altitude = altitude; sky.air_density = air; sky.dust_density = dust; sky.ozone_density = ozone
    sky.sun_disc = False
    bg = nt.nodes["Background"]; bg.inputs[1].default_value = strength
    nt.links.new(sky.outputs[0], bg.inputs[0]); return w


def star_field(strength=1.0, density=0.9985):
    """Fondo de estrellas procedural (Voronoi), sin texturas externas."""
    w = bpy.data.worlds.new("W"); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes; Lk = nt.links
    coord = N.new("ShaderNodeTexCoord"); vor = N.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 900
    vor.feature = "DISTANCE_TO_EDGE" if False else "F1"
    ramp = N.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    ramp.color_ramp.elements[1].position = 0.06; ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    noise = N.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 400
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.62
    Lk.new(coord.outputs["Generated"], vor.inputs["Vector"]); Lk.new(coord.outputs["Generated"], noise.inputs["Vector"])
    Lk.new(vor.outputs["Distance"], ramp.inputs["Fac"]); Lk.new(noise.outputs["Fac"], gt.inputs[0])
    Lk.new(ramp.outputs["Color"], mul.inputs[0]); Lk.new(gt.outputs[0], mul.inputs[1])
    bg = N["Background"]; Lk.new(mul.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
    return w


def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def animate_camera(n, dolly):
    """Travelling lineal de la cámara a lo largo de su eje de visión (dolly) durante n fotogramas."""
    sc = bpy.context.scene; cam = sc.camera
    fwd = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    if cam.parent: fwd = cam.parent.matrix_world.to_quaternion().inverted() @ fwd
    sc.frame_start, sc.frame_end = 1, n
    p0 = cam.location.copy(); cam.location = p0; cam.keyframe_insert("location", frame=1)
    cam.location = p0 + fwd * dolly; cam.keyframe_insert("location", frame=n)
    if cam.data.dof.use_dof and cam.data.dof.focus_object is None:
        f0 = cam.data.dof.focus_distance; cam.data.dof.keyframe_insert("focus_distance", frame=1)
        cam.data.dof.focus_distance = max(0.01, f0 - dolly); cam.data.dof.keyframe_insert("focus_distance", frame=n)
    for fc in (cam.animation_data.action.fcurves if cam.animation_data else []):
        for k in fc.keyframe_points: k.interpolation = "BEZIER"; k.easing = "EASE_IN_OUT"
    cam.location = p0


def render(path, samples=128, time_limit=0, adaptive=0.01):
    if os.environ.get("GENESIS_ANIM"):
        return render_anim(path, samples, int(os.environ["GENESIS_ANIM"]), float(os.environ.get("GENESIS_DOLLY", "0")))
    sc = bpy.context.scene; sc.cycles.samples = samples; sc.cycles.adaptive_threshold = adaptive
    if time_limit: sc.cycles.time_limit = time_limit
    sc.render.filepath = path; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"
    t = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t
    print(f"RENDER_DONE {path} {dt:.1f}s device={sc.cycles.device}")
    meta = {"path": path, "seconds": round(dt, 1), "samples": samples, "device": sc.cycles.device}
    json.dump(meta, open(os.path.splitext(path)[0] + ".json", "w"))
    return dt


def render_anim(path, samples, n, dolly):
    """Renderiza la secuencia; reanuda saltando fotogramas ya existentes (checkpoint)."""
    sc = bpy.context.scene; sc.cycles.samples = samples; sc.cycles.adaptive_threshold = 0.02
    animate_camera(n, dolly); base = os.path.splitext(path)[0]
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"
    t0 = time.time(); done = 0
    for f in range(1, n + 1):
        out = f"{base}_{f:04d}.png"
        if os.path.exists(out): continue
        sc.frame_set(f); sc.render.filepath = out; t = time.time(); bpy.ops.render.render(write_still=True); done += 1
        print(f"FRAME {out} {time.time() - t:.1f}s", flush=True)
    dt = time.time() - t0; print(f"RENDER_DONE {base} {n} frames {dt:.1f}s device={sc.cycles.device}")
    json.dump({"path": base, "frames": n, "rendered": done, "seconds": round(dt, 1), "samples": samples, "dolly": dolly},
              open(base + ".json", "w"))
    return dt


def broken_square_mesh(name, size=1.0, bar=0.12, depth=0.04, gap=0.08):
    """La escuadra rota: dos brazos en ángulo recto (girados 45°) y uno de ellos partido por una grieta.
    Diseño original de la serie (no reproduce ningún emblema real)."""
    bm = bmesh.new()
    def box(cx, cy, sx, sy, rot):
        r = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        for v in r:
            v.co.x *= sx; v.co.y *= sy; v.co.z *= depth
            x, y = v.co.x, v.co.y; c, s = math.cos(rot), math.sin(rot)
            v.co.x, v.co.y = x * c - y * s + cx, x * s + y * c + cy
    L = size; a = math.radians(45)
    # brazo izquierdo completo (de la esquina hacia abajo-izquierda)
    box(-L * 0.5 * math.sin(a), -L * 0.5 * math.cos(a), bar, L, -a)
    # brazo derecho partido en dos tramos con un hueco inclinado
    seg1 = L * 0.48; seg2 = L - seg1 - gap
    d1 = seg1 * 0.5; d2 = seg1 + gap + seg2 * 0.5
    box(d1 * math.sin(a), -d1 * math.cos(a), bar, seg1, a)
    box(d2 * math.sin(a) + bar * 0.18, -d2 * math.cos(a) - bar * 0.1, bar, seg2, a + math.radians(4))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return link(bpy.data.objects.new(name, me))


def sun_dir(direction, energy=4.0, angle=0.0093, color=(1, 0.96, 0.9)):
    """Sol cuya luz viaja en la dirección dada (vector mundo)."""
    d = Vector(direction).normalized()
    L = link(bpy.data.objects.new("SUN", bpy.data.lights.new("SUN", "SUN")))
    L.data.energy = energy; L.data.angle = angle; L.data.color = color
    L.rotation_euler = (-d).to_track_quat("Z", "Y").to_euler()
    return L


def preview_scale():
    p = int(os.environ.get("GENESIS_PREVIEW", "100"))
    bpy.context.scene.render.resolution_percentage = p
    return p


def pbr_material(name, tex, scale=1.0, disp=0.0, tint=None, rough_mul=1.0, metallic=0.0):
    """Material PBR a partir de mapas Poly Haven (Diffuse, Rough, nor_gl, Displacement)."""
    m, N, Lk, P = node_mat(name)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    Lk.new(tc.outputs["UV"] if not os.environ.get("GENESIS_TRIPLANAR") else tc.outputs["Object"], mp.inputs["Vector"])
    def img(key, non_color=False):
        if key not in tex: return None
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(tex[key], check_existing=True)
        if non_color: t.image.colorspace_settings.name = "Non-Color"
        Lk.new(mp.outputs[0], t.inputs["Vector"]); return t
    d = img("Diffuse")
    if d:
        if tint:
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
            mx.inputs[7].default_value = (*tint, 1); Lk.new(d.outputs[0], mx.inputs[6]); Lk.new(mx.outputs[2], P.inputs["Base Color"])
        else:
            Lk.new(d.outputs[0], P.inputs["Base Color"])
    r = img("Rough", True)
    if r:
        mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = rough_mul
        Lk.new(r.outputs[0], mm.inputs[0]); Lk.new(mm.outputs[0], P.inputs["Roughness"])
    n = img("nor_gl", True)
    if n:
        nm = N.new("ShaderNodeNormalMap"); Lk.new(n.outputs[0], nm.inputs["Color"]); Lk.new(nm.outputs[0], P.inputs["Normal"])
    if disp and "Displacement" in tex:
        dt = img("Displacement", True); dn = N.new("ShaderNodeDisplacement"); dn.inputs["Scale"].default_value = disp
        Lk.new(dt.outputs[0], dn.inputs["Height"]); Lk.new(dn.outputs[0], N["Material Output"].inputs["Displacement"])
        m.cycles.displacement_method = "BOTH"
    P.inputs["Metallic"].default_value = metallic
    return m


def world_hdri(path, strength=1.0, rot_deg=0.0):
    w = bpy.data.worlds.new("W"); bpy.context.scene.world = w; w.use_nodes = True
    N = w.node_tree.nodes; Lk = w.node_tree.links
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot_deg))
    env = N.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(path, check_existing=True)
    Lk.new(tc.outputs["Generated"], mp.inputs["Vector"]); Lk.new(mp.outputs[0], env.inputs["Vector"])
    bg = N["Background"]; Lk.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
    return w


def append_objects(blend_path, coll_name=None):
    """Importa todos los objetos de un .blend; devuelve la lista (sin enlazar a escena)."""
    with bpy.data.libraries.load(blend_path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    return [o for o in dst.objects if o is not None]
