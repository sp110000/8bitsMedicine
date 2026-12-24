"""Máquina de cálculo mecánica (P08A): engranajes rectos con perfil de evolvente aproximado, módulo común,
relaciones de transmisión exactas (ω2 = -ω1·N1/N2), ejes, cojinetes, ruedas de cifras con acarreo, bastidor.
Latón y acero con desgaste y película de lubricante."""
from __future__ import annotations
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
from . import common as C

MOD = 0.02   # módulo (m por diente): radio primitivo = MOD*N/2
_M = {}


def mats():
    if _M: return _M
    for name, col, rough, met in (("brass", (0.78, 0.56, 0.28), 0.32, 1.0), ("steel", (0.62, 0.62, 0.64), 0.28, 1.0),
                                  ("darksteel", (0.12, 0.12, 0.13), 0.4, 1.0), ("ivory", (0.85, 0.8, 0.68), 0.45, 0.0)):
        m, N, L, P = C.node_mat(name)
        P.inputs["Base Color"].default_value = (*col, 1); P.inputs["Metallic"].default_value = met
        tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40; nz.inputs["Detail"].default_value = 10
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = rough * 0.6; mr.inputs["To Max"].default_value = rough * 1.6
        L.new(nz.outputs["Fac"], mr.inputs["Value"]); L.new(mr.outputs[0], P.inputs["Roughness"])
        sc = N.new("ShaderNodeTexWave"); sc.inputs["Scale"].default_value = 120; sc.inputs["Distortion"].default_value = 25
        L.new(tc.outputs["Object"], sc.inputs["Vector"])
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08; L.new(sc.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs[0], P.inputs["Normal"])
        if met > 0:
            P.inputs["Coat Weight"].default_value = 0.25; P.inputs["Coat Roughness"].default_value = 0.08   # película de aceite
        _M[name] = m
    return _M


def gear(N, width=0.03, bore=0.012, spokes=5, mat="brass", name="Gear"):
    """Engranaje recto: perfil con addendum = m, dedendum = 1.25 m, flanco curvo aproximando la evolvente."""
    r = MOD * N / 2; ra = r + MOD; rf = r - 1.25 * MOD
    pts = []
    for i in range(N):
        a0 = 2 * math.pi * i / N; t = 2 * math.pi / N
        prof = [(rf, -0.5), (rf, -0.36), (r - 0.2 * MOD, -0.29), (r, -0.25), (ra - 0.3 * MOD, -0.18), (ra, -0.13),
                (ra, 0.13), (ra - 0.3 * MOD, 0.18), (r, 0.25), (r - 0.2 * MOD, 0.29), (rf, 0.36)]
        for rr, f in prof:
            a = a0 + f * t; pts.append((rr * math.cos(a), rr * math.sin(a)))
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, -width / 2)) for x, y in pts]
    face = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    for v in [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z += width
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = C.link(bpy.data.objects.new(name, me)); o.data.materials.append(mats()[mat])
    # aligeramientos (radios) y buje mediante booleanas
    if N >= 24 and spokes:
        for k in range(spokes):
            a = 2 * math.pi * k / spokes
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=(rf - bore * 2.2) * 0.32, depth=width * 3,
                                                location=(math.cos(a) * (rf + bore * 2) / 2, math.sin(a) * (rf + bore * 2) / 2, 0))
            cut = bpy.context.active_object; b = o.modifiers.new(f"cut{k}", "BOOLEAN"); b.object = cut; b.operation = "DIFFERENCE"; cut.hide_render = True; cut.hide_viewport = True
            cut.parent = o
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=bore, depth=width * 3); hb = bpy.context.active_object
    b = o.modifiers.new("bore", "BOOLEAN"); b.object = hb; b.operation = "DIFFERENCE"; hb.hide_render = True; hb.hide_viewport = True; hb.parent = o
    bev = o.modifiers.new("bev", "BEVEL"); bev.width = 0.0012; bev.segments = 2; bev.limit_method = "ANGLE"
    o["teeth"] = N
    return o


def shaft(p0, p1, r=0.011, mat="steel"):
    a, b = Vector(p0), Vector(p1); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r, depth=d.length, location=(a + b) / 2)
    o = bpy.context.active_object; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); o.data.materials.append(mats()[mat])
    bpy.ops.object.shade_smooth(); return o


def digit_wheel(loc, axis_rot, value, radius=0.05, width=0.04):
    """Rueda de cifras (0-9) con dígitos en relieve."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=radius, depth=width, location=loc)
    w = bpy.context.active_object; w.rotation_euler = axis_rot; w.data.materials.append(mats()["ivory"]); bpy.ops.object.shade_smooth()
    for d in range(10):
        a = 2 * math.pi * (d - value) / 10
        cu = bpy.data.curves.new(f"d{d}", "FONT"); cu.body = str(d); cu.size = 0.026; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = 0.0008
        t = C.link(bpy.data.objects.new(f"digit{d}", cu)); t.data.materials.append(mats()["darksteel"])
        t.parent = w
        t.location = (radius * math.cos(a) * 1.002, radius * math.sin(a) * 1.002, 0)
        t.rotation_euler = (math.pi / 2, 0, a + math.pi / 2)
        t.rotation_euler.rotate_axis("X", 0); t.rotation_euler.rotate_axis("Z", 0)
        t.rotation_mode = "XYZ"; t.rotation_euler = (0, math.pi / 2, 0); t.rotation_euler.rotate_axis("X", -a)
    return w


def build_train(seed=2, time=0.0, origin=(0, 0, 0), teeth=(40, 24, 60, 16, 48), mats_cycle=('brass', 'steel')):
    """Tren de engranajes y registro de cifras; time (s) fija la fase cinemáticamente coherente."""
    rng = random.Random(seed); objs = []
    w1 = 0.8  # rad/s de la rueda motriz
    train = [(n, None) for n in teeth]
    pos = Vector(origin); prev = None; phase = w1 * time; z = 0.0
    centers = []
    for k, (N, _) in enumerate(train):
        g = gear(N, width=0.03 if k % 2 == 0 else 0.026, name=f"G{k}_{N}", mat=mats_cycle[k % len(mats_cycle)])
        if prev is not None:
            Np, cp, ang_p = prev
            dirn = rng.uniform(-0.6, 0.6) + (0 if k % 2 else math.pi * 0.15)
            dist = MOD * (Np + N) / 2
            pos = cp + Vector((math.cos(dirn), math.sin(dirn), 0)) * dist
            # fase: ω_k = -ω_{k-1} N_{k-1}/N_k ; alinear diente con hueco en la línea de centros
            ang = -ang_p * Np / N + math.pi / N + dirn * (1 + Np / N)
        else:
            ang = phase
        g.location = pos; g.rotation_euler = (0, 0, ang)
        centers.append((pos.copy(), N)); prev = (N, pos.copy(), ang); objs.append(g)
        objs.append(shaft(pos + Vector((0, 0, -0.18)), pos + Vector((0, 0, 0.16))))
    return objs, centers


def build(seed=2, time=0.0):
    """Máquina completa: tres trenes en niveles distintos, registro de 8 cifras, bastidor con columnas."""
    objs, centers = [], []
    for k, (org, teeth, sd) in enumerate([((0, 0, 0), (40, 24, 60, 16, 48), 2), ((0.1, 0.32, 0.07), (36, 18, 54, 30), 5),
                                          ((-0.2, -0.25, -0.07), (48, 20, 32, 64), 9)]):
        o, c = build_train(sd, time, org, teeth, ("brass", "steel") if k != 1 else ("steel", "brass"))
        for g in o:
            if g.name.startswith("G"): g.location.z = org[2]
        objs += o; centers += c
    for zz in (-0.13,):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0.15, 0.05, zz)); pl = bpy.context.active_object
        pl.scale = (1.6, 1.4, 0.014); pl.data.materials.append(mats()["darksteel"])
    for (x, y) in ((-0.55, -0.6), (0.85, -0.6), (-0.55, 0.75), (0.85, 0.75)):
        shaft((x, y, -0.13), (x, y, 0.35), 0.022, "brass")
    # registro de cifras en primer término (eje horizontal)
    reg = Vector((0.05, -0.42, 0.06))
    for k in range(8):
        digit_wheel((reg.x - 0.2 + k * 0.052, reg.y, reg.z), (0, math.pi / 2, 0), (3 + 7 * k) % 10, radius=0.055, width=0.042)
    shaft((reg.x - 0.27, reg.y, reg.z), (reg.x + 0.25, reg.y, reg.z), 0.009)
    # palanca de acarreo
    bpy.ops.mesh.primitive_cube_add(size=1, location=(reg.x + 0.27, reg.y + 0.03, reg.z + 0.09)); lv = bpy.context.active_object
    lv.scale = (0.012, 0.012, 0.2); lv.rotation_euler = (0.4, 0, 0); lv.data.materials.append(mats()["steel"])
    return objs, centers
