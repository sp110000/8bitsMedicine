"""La estructura observadora: fragmento de un casco monumental, oscuro, desgastado, sin luces decorativas,
con la escuadra rota grabada. Geometría procedural (panelado, juntas, módulos en relieve)."""
from __future__ import annotations
import math, random
import bpy, bmesh
from mathutils import Vector
from . import common as C


def hull_material():
    m, N, Lk, P = C.node_mat("Hull_metal")
    tc = N.new("ShaderNodeTexCoord")
    P.inputs["Metallic"].default_value = 0.55
    base = N.new("ShaderNodeTexNoise"); base.inputs["Scale"].default_value = 0.9; base.inputs["Detail"].default_value = 12
    Lk.new(tc.outputs["Object"], base.inputs["Vector"])
    col = N.new("ShaderNodeValToRGB"); e = col.color_ramp.elements
    e[0].position, e[0].color = 0.35, (0.035, 0.034, 0.036, 1); e[1].position, e[1].color = 0.7, (0.11, 0.105, 0.1, 1)
    Lk.new(base.outputs["Fac"], col.inputs[0]); Lk.new(col.outputs[0], P.inputs["Base Color"])
    # rayaduras y micro-impactos
    scr = N.new("ShaderNodeTexWave"); scr.wave_type = "BANDS"; scr.inputs["Scale"].default_value = 40; scr.inputs["Distortion"].default_value = 18
    scr.inputs["Detail"].default_value = 6; Lk.new(tc.outputs["Object"], scr.inputs["Vector"])
    pits = N.new("ShaderNodeTexVoronoi"); pits.inputs["Scale"].default_value = 90; Lk.new(tc.outputs["Object"], pits.inputs["Vector"])
    pr = N.new("ShaderNodeMapRange"); pr.inputs["From Min"].default_value = 0.0; pr.inputs["From Max"].default_value = 0.12
    Lk.new(pits.outputs["Distance"], pr.inputs["Value"])
    rough = N.new("ShaderNodeMapRange"); rough.inputs["To Min"].default_value = 0.22; rough.inputs["To Max"].default_value = 0.62
    Lk.new(base.outputs["Fac"], rough.inputs["Value"]); Lk.new(rough.outputs[0], P.inputs["Roughness"])
    h = N.new("ShaderNodeMath"); h.operation = "MULTIPLY"; Lk.new(scr.outputs["Fac"], h.inputs[0]); h.inputs[1].default_value = 0.15
    h2 = N.new("ShaderNodeMath"); h2.operation = "ADD"; Lk.new(h.outputs[0], h2.inputs[0]); Lk.new(pr.outputs[0], h2.inputs[1])
    bmp = N.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = 0.25; bmp.inputs["Distance"].default_value = 0.002
    Lk.new(h2.outputs[0], bmp.inputs["Height"]); Lk.new(bmp.outputs[0], P.inputs["Normal"])
    return m


def build_hull(length=16.0, width=3.4, thick=0.9, seed=11, bend_deg=14):
    rng = random.Random(seed)
    bm = bmesh.new()
    def box(c, s):
        g = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        for v in g:
            v.co = Vector((v.co.x * s[0] + c[0], v.co.y * s[1] + c[1], v.co.z * s[2] + c[2]))
    # placas principales con juntas (huecos de 1.5 cm)
    nx, ny = 9, 3; gap = 0.03
    pw, ph = length / nx, width / ny
    for i in range(nx):
        for j in range(ny):
            dz = rng.uniform(-0.015, 0.02)
            box((-length / 2 + (i + .5) * pw, -width / 2 + (j + .5) * ph, dz), (pw - gap, ph - gap, thick))
    # núcleo para que las juntas sean oscuras pero sin agujeros
    box((0, 0, -0.06), (length * 0.995, width * 0.995, thick * 0.9))
    # módulos en relieve
    for _ in range(70):
        sx, sy = rng.uniform(0.15, 1.2), rng.uniform(0.08, 0.6)
        box((rng.uniform(-length / 2 + 1, length / 2 - 1), rng.uniform(-width / 2 + .3, width / 2 - .3), thick / 2 + 0.03),
            (sx, sy, rng.uniform(0.02, 0.09)))
    # costillas transversales
    for i in range(nx + 1):
        box((-length / 2 + i * pw, 0, thick / 2 + 0.02), (0.08, width, 0.08))
    me = bpy.data.meshes.new("Hull"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = False
    hull = C.link(bpy.data.objects.new("Hull", me))
    bev = hull.modifiers.new("bevel", "BEVEL"); bev.width = 0.008; bev.segments = 2; bev.limit_method = "ANGLE"
    bend = hull.modifiers.new("bend", "SIMPLE_DEFORM"); bend.deform_method = "BEND"; bend.deform_axis = "Y"; bend.angle = math.radians(bend_deg)
    hull.data.materials.append(hull_material())
    # escuadra rota hundida en una placa limpia
    sq = C.broken_square_mesh("BrokenSquare", size=1.9, bar=0.22, depth=0.06)
    sm, sN, sL, sP = C.node_mat("Square_metal")
    sP.inputs["Base Color"].default_value = (0.42, 0.4, 0.37, 1); sP.inputs["Metallic"].default_value = 1.0; sP.inputs["Roughness"].default_value = 0.38
    sq.data.materials.append(sm); sq.parent = hull
    sq.location = (-length * 0.08, 0.35, thick / 2 + 0.03); sq.rotation_euler = (0, 0, math.radians(180))
    return hull, sq
