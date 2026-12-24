"""Sensor de la entidad observadora: cuerpo cilíndrico de metal envejecido, módulos, varilla, tornillería,
lente ámbar mínima y la escuadra rota en relieve. Todo procedural + texturas CC0."""
from __future__ import annotations
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
from . import common as C, polyhaven as ph

_MATS = {}


def _mats():
    if _MATS: return _MATS
    rust = ph.texture("rusty_metal_02")
    _MATS["body"] = C.pbr_material("sensor_body", rust, scale=1.6, tint=(0.55, 0.52, 0.5), metallic=0.75, rough_mul=0.9)
    dark = ph.texture("metal_plate", maps=("Diffuse", "Rough", "nor_gl"))
    _MATS["dark"] = C.pbr_material("sensor_dark", dark, scale=3.0, tint=(0.25, 0.25, 0.26), metallic=0.9)
    m, N, Lk, P = C.node_mat("sensor_lens")
    P.inputs["Base Color"].default_value = (0.02, 0.01, 0.0, 1); P.inputs["Roughness"].default_value = 0.05
    P.inputs["Emission Color"].default_value = (1.0, 0.45, 0.08, 1); P.inputs["Emission Strength"].default_value = 6.0
    _MATS["lens"] = m
    return _MATS


def build(name="Sensor", seed=1, scale=1.0):
    rng = random.Random(seed); M = _mats()
    parts = []
    def cyl(r, h, z, mat, verts=48, loc=(0, 0)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=(loc[0], loc[1], z))
        o = bpy.context.active_object; o.data.materials.append(M[mat]); bpy.ops.object.shade_smooth()
        bev = o.modifiers.new("b", "BEVEL"); bev.width = min(r, h) * 0.06; bev.segments = 3; bev.limit_method = "ANGLE"
        parts.append(o); return o
    def box(s, loc, mat, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.active_object; o.scale = s
        o.data.materials.append(M[mat]); bev = o.modifiers.new("b", "BEVEL"); bev.width = min(s) * 0.12; bev.segments = 2
        parts.append(o); return o
    cyl(0.085, 0.02, 0.01, "dark")                    # base
    cyl(0.075, 0.13, 0.085, "body")                   # cuerpo
    for k in range(3):                                # anillos
        cyl(0.078, 0.006, 0.04 + k * 0.045, "dark")
    cyl(0.06, 0.03, 0.165, "dark")                    # cabeza
    cyl(0.03, 0.02, 0.19, "body")
    cyl(0.005, 0.22, 0.3, "dark", 16)                 # varilla
    cyl(0.009, 0.01, 0.41, "dark", 16)
    for i in range(12):                               # tornillos
        a = i / 12 * 2 * math.pi
        cyl(0.0045, 0.006, 0.02, "dark", 12, (0.079 * math.cos(a), 0.079 * math.sin(a)))
    box((0.04, 0.012, 0.03), (0.0, -0.078, 0.12), "dark")                  # módulo frontal
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.006, location=(0.0, -0.086, 0.122)); lz = bpy.context.active_object
    lz.data.materials.append(M["lens"]); parts.append(lz)
    for i in range(3):                                # rejilla lateral
        box((0.004, 0.03, 0.05), (0.072 * math.cos(1.0 + i * 0.12), 0.072 * math.sin(1.0 + i * 0.12) - 0.0, 0.09), "dark",
            (0, 0, 1.0 + i * 0.12))
    sq = C.broken_square_mesh("sq", size=0.045, bar=0.007, depth=0.003)
    sq.data.materials.append(M["dark"]); sq.location = (0.0, -0.0765, 0.07); sq.rotation_euler = (math.radians(90), 0, 0)
    parts.append(sq)
    for p in parts:
        bpy.context.view_layer.objects.active = p
        for md in list(p.modifiers):
            bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[1]
    bpy.ops.object.join(); o = bpy.context.active_object; o.name = name
    o.scale = (scale, scale, scale)
    return o
