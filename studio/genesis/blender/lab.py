"""Laboratorio autónomo (P08B): brazo robótico articulado de 6 ejes (geometría con carcasas, juntas, cableado),
microscopio, placas de 96 pocillos con líquido, viales, mesa de acero, iluminación de techo controlada."""
from __future__ import annotations
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
from . import common as C, polyhaven as ph

_M = {}


def mats():
    if _M: return _M
    def pm(name, col, rough, met=0.0, coat=0.0, trans=0.0, ior=1.45):
        m, N, L, P = C.node_mat(name); P.inputs["Base Color"].default_value = (*col, 1); P.inputs["Roughness"].default_value = rough
        P.inputs["Metallic"].default_value = met; P.inputs["Coat Weight"].default_value = coat; P.inputs["Transmission Weight"].default_value = trans
        P.inputs["IOR"].default_value = ior; _M[name] = m
    pm("robot_white", (0.82, 0.83, 0.84), 0.35, 0.0, 0.4)
    pm("robot_dark", (0.03, 0.03, 0.035), 0.45, 0.2)
    pm("alu", (0.75, 0.76, 0.78), 0.22, 1.0)
    pm("glass", (1, 1, 1), 0.0, 0, 0, 1.0, 1.5)
    pm("plastic_clear", (0.95, 0.97, 1.0), 0.08, 0, 0, 0.9, 1.49)
    pm("liquid_amber", (1.0, 0.7, 0.2), 0.0, 0, 0, 1.0, 1.34)
    pm("liquid_blue", (0.35, 0.6, 1.0), 0.0, 0, 0, 1.0, 1.34)
    pm("rubber", (0.02, 0.02, 0.02), 0.6)
    m, N, L, P = C.node_mat("steel_table")                       # acero inoxidable cepillado (anisotrópico)
    P.inputs["Base Color"].default_value = (0.7, 0.71, 0.72, 1); P.inputs["Metallic"].default_value = 1.0
    P.inputs["Roughness"].default_value = 0.28; P.inputs["Anisotropic"].default_value = 0.8
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 400, 1)
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs[0], nz.inputs["Vector"]); nz.inputs["Scale"].default_value = 3
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.05; L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs[0], P.inputs["Normal"])
    _M["steel_table"] = m
    _M["floor"] = C.pbr_material("lab_floor", ph.texture("brushed_concrete", maps=("Diffuse", "Rough", "nor_gl")), scale=0.6, tint=(0.75, 0.76, 0.78))
    return _M


def _cyl(r, h, loc, rot=(0, 0, 0), mat="robot_white", v=64, bevel=0.004, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object; o.data.materials.append(mats()[mat]); bpy.ops.object.shade_smooth()
    b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 3; b.limit_method = "ANGLE"
    if parent: o.parent = parent
    return o


def _box(s, loc, mat="robot_white", rot=(0, 0, 0), bevel=0.006, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.active_object; o.scale = s
    o.data.materials.append(mats()[mat]); b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 4
    bpy.ops.object.shade_auto_smooth()
    if parent: o.parent = parent
    return o


def robot_arm(base_loc, j=(0.6, -0.9, 1.7, 0.0, 0.9, 0.0), name="Arm"):
    """Brazo 6R: jerarquía de empties como articulaciones; eslabones con carcasa capsular."""
    def joint(parent, loc, axis):
        e = C.link(bpy.data.objects.new(f"{name}_J", None)); e.parent = parent; e.location = loc; return e
    root = C.link(bpy.data.objects.new(name, None)); root.location = base_loc
    _cyl(0.11, 0.06, (0, 0, 0.03), mat="robot_dark", parent=root)
    j1 = joint(root, (0, 0, 0.06), "Z"); j1.rotation_euler = (0, 0, j[0])
    _cyl(0.085, 0.16, (0, 0, 0.08), parent=j1)
    _cyl(0.075, 0.12, (0, 0, 0.2), rot=(math.pi / 2, 0, 0), parent=j1)
    j2 = joint(j1, (0, 0, 0.2), "Y"); j2.rotation_euler = (0, j[1], 0)
    _box((0.09, 0.1, 0.42), (0, -0.07, 0.21), parent=j2)
    _cyl(0.065, 0.11, (0, -0.07, 0.42), rot=(math.pi / 2, 0, 0), parent=j2)
    j3 = joint(j2, (0, 0, 0.42), "Y"); j3.rotation_euler = (0, j[2], 0)
    _box((0.07, 0.075, 0.36), (0, 0.0, 0.18), parent=j3)
    j4 = joint(j3, (0, 0, 0.36), "Z"); j4.rotation_euler = (0, 0, j[3])
    _cyl(0.045, 0.08, (0, 0, 0.04), parent=j4)
    j5 = joint(j4, (0, 0, 0.08), "Y"); j5.rotation_euler = (0, j[4], 0)
    _cyl(0.042, 0.07, (0, 0, 0.0), rot=(math.pi / 2, 0, 0), mat="robot_dark", parent=j5)
    _cyl(0.036, 0.08, (0, 0, 0.05), parent=j5)
    j6 = joint(j5, (0, 0, 0.09), "Z"); j6.rotation_euler = (0, 0, j[5])
    _cyl(0.03, 0.02, (0, 0, 0.01), mat="alu", parent=j6)
    # pinza de pipeteo multicanal
    _box((0.09, 0.025, 0.05), (0, 0, 0.045), mat="robot_dark", parent=j6)
    for k in range(8):
        _cyl(0.0035, 0.06, (-0.0315 + k * 0.009, 0, 0.1), mat="plastic_clear", v=16, bevel=0.0005, parent=j6)
    # cableado
    cu = bpy.data.curves.new("cable", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.008; sp = cu.splines.new("BEZIER"); sp.bezier_points.add(2)
    for i, p in enumerate([(0.0, 0.09, 0.05), (0.03, 0.12, 0.25), (0.0, 0.06, 0.4)]):
        sp.bezier_points[i].co = p; sp.bezier_points[i].handle_left_type = sp.bezier_points[i].handle_right_type = "AUTO"
    cb = C.link(bpy.data.objects.new("Cable", cu)); cb.parent = j2; cb.data.materials.append(mats()["rubber"])
    return root, j6


def well_plate(loc, liquid="liquid_amber", rows=8, cols=12, fill=0.8, rng=None):
    rng = rng or random.Random(0)
    plate = _box((0.1276, 0.0855, 0.0144), loc, mat="plastic_clear", bevel=0.002)
    for r in range(rows):
        for c in range(cols):
            if rng.random() > fill: continue
            x = loc[0] - 0.0495 + c * 0.009; y = loc[1] - 0.0315 + r * 0.009
            _cyl(0.0032, 0.006 * rng.uniform(0.6, 1.0), (x, y, loc[2] + 0.002), mat=liquid, v=16, bevel=0.0003)
    return plate


def microscope(loc):
    root = C.link(bpy.data.objects.new("Microscope", None)); root.location = loc
    _box((0.22, 0.28, 0.04), (0, 0, 0.02), mat="robot_dark", parent=root)
    _box((0.06, 0.08, 0.38), (0, 0.1, 0.21), mat="robot_white", parent=root)
    _box((0.07, 0.24, 0.07), (0, 0.0, 0.42), mat="robot_white", rot=(0.0, 0, 0), parent=root)
    _box((0.14, 0.12, 0.015), (0, -0.02, 0.15), mat="alu", parent=root)
    for k in range(4):
        a = k / 4 * 2 * math.pi
        _cyl(0.01, 0.06, (0.025 * math.cos(a), -0.06 + 0.025 * math.sin(a), 0.22), mat="alu", v=24, parent=root)
    _cyl(0.035, 0.05, (0, -0.06, 0.37), mat="robot_dark", parent=root)
    _cyl(0.016, 0.12, (0, 0.05, 0.5), rot=(-0.5, 0, 0), mat="robot_dark", parent=root)
    return root
