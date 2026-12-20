"""Durmientes de P05: humanos MPFB posados (de lado / boca arriba / encogidos) cubiertos con una manta
simulada como tela (colisión con cuerpo y suelo). Las variantes se 'congelan' en malla para instanciarlas."""
from __future__ import annotations
import math, random
import bpy
from mathutils import Vector
from . import common as C, humans as Hm, polyhaven as ph

# Ejes calibrados del rig game_engine (MPFB): cadera X- = flexión; rodilla X+ = flexión; hombro X+ = flexión,
# hombro Z+ = aducción (ambos lados, desde la pose A); columna X+ = flexión.
POSES = {
    "side": {"thigh_l": [-30, 0, 0], "calf_l": [45, 0, 0], "thigh_r": [-55, 0, -18], "calf_r": [75, 0, 0],
             "upperarm_l": [20, 0, 38], "lowerarm_l": [0, 0, -25], "upperarm_r": [25, 0, 38], "lowerarm_r": [0, 0, -45],
             "spine_02": [15, 0, 0], "neck_01": [12, 0, 0]},
    "back": {"thigh_l": [-8, 0, 4], "calf_l": [14, 0, 0], "thigh_r": [-15, 0, -3], "calf_r": [22, 0, 0],
             "upperarm_l": [5, 0, 38], "lowerarm_l": [0, 0, -15], "upperarm_r": [5, 0, -36], "lowerarm_r": [0, 0, 15],
             "neck_01": [0, 0, 18]},
    "back_knee": {"thigh_l": [-45, 0, 6], "calf_l": [80, 0, 0], "thigh_r": [-6, 0, -3], "calf_r": [10, 0, 0],
             "upperarm_l": [10, 0, 40], "lowerarm_l": [0, 0, -40], "upperarm_r": [8, 0, -30], "lowerarm_r": [0, 0, 20],
             "neck_01": [0, 0, -15]},
    "curl": {"thigh_l": [-85, 0, 0], "calf_l": [110, 0, 0], "thigh_r": [-75, 0, 0], "calf_r": [100, 0, 0],
             "upperarm_l": [35, 0, 38], "lowerarm_l": [0, 0, -70], "upperarm_r": [40, 0, 38], "lowerarm_r": [0, 0, -75],
             "spine_01": [15, 0, 0], "spine_02": [20, 0, 0], "neck_01": [25, 0, 0]},
}
_BLANKET = {}


def blanket_material():
    if "m" not in _BLANKET:
        tex = ph.texture("hessian_230", maps=("Diffuse", "Rough", "nor_gl"))
        _BLANKET["m"] = C.pbr_material("blanket", tex, scale=5.0, tint=(0.62, 0.5, 0.38), rough_mul=1.1)
        _BLANKET["m"].node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.4
    return _BLANKET["m"]


def make_sleeper(seed, pose="side", blanket=True, cloth_frames=90, detail=1):
    rng = random.Random(seed)
    base, info, arm = Hm.make_person(seed, f"S{seed}", rigged=True, detail=detail, eyes_closed=1.0)
    P = {k: [v[0] + rng.uniform(-8, 8), v[1], v[2] + rng.uniform(-8, 8)] for k, v in POSES[pose].items()}
    Hm.pose(arm, P)
    from mathutils import Matrix
    spin = 0 if pose in ("side", "curl") else -90
    if pose.startswith("back"): spin += rng.choice([-1, 1]) * rng.uniform(8, 22)          # 0: de lado (cara hacia -Y); -90: boca arriba
    spin += rng.uniform(-12, 12)
    arm.matrix_world = Matrix.Rotation(math.radians(90), 4, "Y") @ Matrix.Rotation(math.radians(spin), 4, "Z")
    arm.location = (0, 0, 0.16 if pose == "back" else 0.2)
    bpy.context.view_layer.update()
    # apoyar en el suelo: bajar hasta que el punto más bajo toque z=0
    dg = bpy.context.evaluated_depsgraph_get(); ev = base.evaluated_get(dg)
    ws = [ev.matrix_world @ v.co for v in ev.data.vertices]
    x0, x1 = min(p.x for p in ws), max(p.x for p in ws)
    torso = [p.z for p in ws if x0 + 0.45 * (x1 - x0) < p.x < x0 + 0.8 * (x1 - x0)]   # cadera-hombros apoyados
    zmin = min(min(torso), min(p.z for p in ws) + 0.04)
    arm.location.z -= zmin - 0.004
    bpy.context.view_layer.update()
    objs = [base] + [c for c in arm.children_recursive if c.type == "MESH" and c is not base]
    if blanket:
        dg = bpy.context.evaluated_depsgraph_get(); ev = base.evaluated_get(dg)
        pts = [ev.matrix_world @ v.co for i, v in enumerate(ev.data.vertices) if i % 25 == 0]
        cx = sum(p.x for p in pts) / len(pts); cy = sum(p.y for p in pts) / len(pts); zt = max(p.z for p in pts)
        x0, x1 = min(p.x for p in pts), max(p.x for p in pts)   # pies -> cabeza (+x)
        Lb = x1 - x0; top = x1 - 0.17; bot = x0 - 0.15
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=48, y_subdivisions=36, size=1, location=((top + bot) / 2, cy, zt + 0.03))
        bl = bpy.context.active_object; bl.scale = (top - bot, 1.25, 1); bl.rotation_euler = (0, 0, rng.uniform(-0.08, 0.08))
        bpy.ops.object.transform_apply(scale=True, rotation=True)
        bl.data.materials.append(blanket_material())
        # borde superior fijado a la altura del pecho (evita que la manta resbale hacia los pies)
        chest = [p.z for p in pts if abs(p.x - top) < 0.12] or [zt]
        zc = max(chest) + 0.02
        pin = bl.vertex_groups.new(name="pin"); ids = []
        for v in bl.data.vertices:
            if v.co.x > top - 0.035:
                v.co.z = zc
                if abs(v.co.y - cy) < 0.16: ids.append(v.index)
        pin.add(ids, 1.0, "REPLACE")
        cm = bl.modifiers.new("cloth", "CLOTH"); cm.settings.quality = 6; cm.collision_settings.collision_quality = 3; cm.settings.mass = 0.4
        cm.settings.tension_stiffness = 4; cm.settings.compression_stiffness = 4; cm.settings.bending_stiffness = 0.05; cm.settings.air_damping = 0.5
        cm.collision_settings.distance_min = 0.006; cm.collision_settings.friction = 40; cm.collision_settings.use_self_collision = False
        cm.settings.vertex_group_mass = "pin"; cm.point_cache.frame_start = 1; cm.point_cache.frame_end = cloth_frames
        colm = base.modifiers.new("col", "COLLISION"); colm.settings.thickness_outer = 0.02; colm.settings.cloth_friction = 80
        bpy.ops.mesh.primitive_plane_add(size=6, location=(cx, cy, 0)); fl = bpy.context.active_object
        fl.modifiers.new("col", "COLLISION").settings.cloth_friction = 80
        sc = bpy.context.scene
        for f in range(1, cloth_frames + 1):
            sc.frame_set(f)
        bpy.context.view_layer.objects.active = bl
        bpy.ops.object.modifier_apply(modifier="cloth")
        sol = bl.modifiers.new("sol", "SOLIDIFY"); sol.thickness = 0.008
        sub = bl.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
        bpy.data.objects.remove(fl); base.modifiers.remove(base.modifiers["col"])
        sc.frame_set(1)
        objs.append(bl)
    return arm, base, objs


def freeze(objs, name):
    """Convierte cuerpo+pelo+manta (con armadura evaluada) en una sola malla estática para instanciar."""
    dg = bpy.context.evaluated_depsgraph_get(); meshes = []
    for o in objs:
        if o.type != "MESH": continue
        ev = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
        me.transform(o.matrix_world); nob = bpy.data.objects.new(o.name + "_f", me); meshes.append(nob)
        bpy.context.scene.collection.objects.link(nob)
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes: m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]; bpy.ops.object.join()
    out = bpy.context.active_object; out.name = name
    return out
