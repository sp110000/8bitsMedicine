"""Run in Blender 4.3 with the private V4 file open."""

import bpy as b, numpy as np, json, os, math, sys
from mathutils import Vector, Euler
from math import sin, cos

s = b.context.scene
s.frame_start = 1
s.frame_end = 744
s.render.fps = 24
events = json.load(open("take/phonemes.json"))


def keyed(o, prop, val, k):
    setattr(o, prop, val)
    o.keyframe_insert(prop, frame=k + 1)


def pulse(t, c, w):
    return math.exp(-(((t - c) / w) ** 2))


def ramp(t, a, d):
    f = np.clip((t - a) / d, 0, 1)
    return f * f * (3 - 2 * f)


def sphere(name, p, r, col, rig, bone):
    b.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=24, location=p)
    o = b.context.object
    o.name = name
    o.scale = r
    b.ops.object.transform_apply(location=True, rotation=False, scale=True)
    m = b.data.materials.new(name)
    m.diffuse_color = (*col, 1)
    o.data.materials.append(m)
    o.parent = rig
    o.vertex_groups.new(name=bone).add(list(range(len(o.data.vertices))), 1, "REPLACE")
    o.modifiers.new("Bind", "ARMATURE").object = rig
    return o


def points(i):
    a = np.load("out/v%d.npy" % i)
    x = a[263] - a[33]
    x /= np.linalg.norm(x)
    z = np.cross(x, a[152] - a[10])
    z /= np.linalg.norm(z)
    q = (a - (a[33] + a[263]) / 2) @ np.stack([x, z, -np.cross(z, x)], 1)
    return q * (0.101 / np.linalg.norm(a[263] - a[33])), a


for role, name in enumerate(["Leo", "Ines"]):
    r = b.data.objects[name]
    body = b.data.objects[name + " Body"]
    f = b.data.objects[name + " Face"]
    r.location = (0.32 if not role else -0.32, 0, 0)
    side = 1 if role else -1
    r.rotation_euler.z = side * 0.87
    scale = 0.98 if role else 1.02
    ref = 2 if role else 6
    p, a = points(ref)
    p = 0.68 * p + 0.32 * points(4 if role else 8)[0]
    origin = np.array([0, -0.139, 1.545]) * scale
    p = p * scale + origin
    f.shape_key_clear()
    for j, v in enumerate(f.data.vertices):
        v.co = p[j]
    tex = b.data.images.load(os.path.abspath(f"out/p{ref}.png"))
    tex.pack()
    node = next(n for n in f.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE")
    node.image = tex
    for l in f.data.loops:
        u, v = a[l.vertex_index, :2]
        f.data.uv_layers.active.data[l.index].uv = (u / 470, 1 - v / 836)
    f.shape_key_add(name="Basis")
    keys = {}
    for label in ["Open", "Round", "Spread", "Seal", "Bite", "Blink", "Brow", "Frown"]:
        sh = f.shape_key_add(name=label)
        keys[label] = sh
        for j, (x, y, z) in enumerate(p):
            d = z - p[13, 2]
            u = x - p[13, 0]
            lip = math.exp(-((u / 0.031) ** 2) - (d / 0.021) ** 2)
            lower = np.clip((p[13, 2] - z) / max(0.004, p[13, 2] - p[14, 2]), 0, 1)
            co = sh.data[j].co
            if label == "Open":
                co.z -= 0.012 * lower * math.exp(-((u / 0.046) ** 2))
            if label == "Seal":
                co.z += 0.009 * lip * (lower - 0.23)
            if label == "Round":
                co.x -= u * lip * 0.55
                co.y -= 0.006 * lip
            if label == "Spread":
                co.x += u * lip * 0.36
            if label == "Bite":
                co.z += 0.005 * lip * lower
                co.y += 0.004 * lip * lower
            if label in ["Brow", "Frown"]:
                w = pulse(abs(x), 0.031, 0.028) * pulse(z - origin[2], 0.024, 0.014)
                co.z += w * (0.008 if label == "Brow" else -0.005)
                if label == "Frown":
                    co.x -= x * 0.16 * w
        if label == "Blink":
            for top, bot in zip(
                [246, 161, 160, 159, 158, 157, 173, 398, 384, 385, 386, 387, 388, 466],
                [7, 163, 144, 145, 153, 154, 155, 382, 381, 380, 374, 373, 390, 249],
            ):
                sh.data[top].co = 0.14 * Vector(p[top]) + 0.86 * Vector(p[bot])
    for v in body.data.vertices:
        x, y, z = v.co
        if z > 1.418 * scale and y < -0.028:
            v.co.y = -0.028 + (y + 0.028) * 0.35
        if 0.89 < z < 1.39 and abs(x) < 0.205:
            v.co.x *= 1.1
            v.co.y *= 1.32
            if y < -0.04 and 1.09 < z < 1.33:
                v.co.y = -0.134 + 0.18 * (v.co.y + 0.134)
    for sign in [-1, 1]:
        sphere(
            name + " Shoulder",
            (0.144 * sign, -0.018, 1.309 * scale),
            (0.087, 0.082, 0.081),
            (0.21, 0.032, 0.021) if role else (0.024, 0.044, 0.061),
            r,
            ("l-" if sign > 0 else "r-") + "shoulder",
        )
    for pol in body.data.polygons:
        x, y, z = pol.center
        pol.material_index = (
            2
            if z < 0.93
            else int(z < 1.41 * scale and not (abs(x) > 0.39 and y < -0.13))
        )
    hair = (0.024, 0.014, 0.012)
    sphere(
        name + " Crown",
        (0, -0.018 * scale, 1.596 * scale),
        (0.091, 0.111, 0.077),
        hair,
        r,
        "head-2",
    )
    for sign in [-1, 1]:
        sphere(
            name + " Temple",
            (0.078 * sign, -0.041, 1.557 * scale),
            (0.017, 0.065, 0.095 if role else 0.05),
            hair,
            r,
            "head-2",
        )
        if role:
            sphere(
                name + " Locks",
                (0.084 * sign, 0.004, 1.476 * scale),
                (0.035, 0.08, 0.155),
                hair,
                r,
                "head-2",
            )
    sphere(
        name + " Collar",
        (0, 0, 1.371 * scale),
        (0.105, 0.118, 0.082),
        (0.055, 0.034, 0.03) if role else (0.018, 0.029, 0.038),
        r,
        "neck",
    )
    sphere(
        name + " Nape",
        (0, -0.069, 1.505 * scale),
        (0.076, 0.059, 0.105),
        (0.13, 0.061, 0.032),
        r,
        "head-2",
    )
    sphere(
        name + " Mouth",
        tuple(p[13] + [0, 0.017, -0.006]),
        (0.019, 0.003, 0.008),
        (0.004, 0.001, 0.001),
        r,
        "head-2",
    )
    rng = np.random.default_rng(61)
    verts = []
    polys = []
    for strand in range(1700 if role else 1050):
        phi = rng.uniform(-math.pi, math.pi)
        length = rng.uniform(1.25, 1.66) + 0.37 * abs(sin(phi))
        width = rng.uniform(0.00045, 0.0017)
        radius = rng.uniform(0.99, 1.065)
        base = len(verts)
        for h in range(11):
            t = h / 10
            th = 0.08 + length * t
            ang = phi + 0.26 * t + 0.027 * sin(7 * t + phi * 15)
            for sign in [-1, 1]:
                x = 0.097 * radius * sin(th) * sin(ang) + sign * width * cos(ang)
                y = (
                    -0.018 * scale
                    - 0.121 * radius * sin(th) * cos(ang)
                    + sign * width * sin(ang)
                )
                z = (
                    1.596 * scale
                    + 0.08 * radius * cos(th)
                    + 0.002 * sin(12 * t + phi * 8)
                )
                if role and abs(sin(phi)) > 0.68:
                    z -= (0.15 + 0.09 * radius + 0.025 * sin(phi * 15)) * t**4
                    x += 0.015 * sin(15 * t + phi) * t
                verts.append((x, y, z))
            if h:
                j = base + h * 2
                polys.append((j - 2, j - 1, j + 1, j))
    mesh = b.data.meshes.new("Fibers")
    mesh.from_pydata(verts, [], polys)
    mesh.update()
    hairObj = b.data.objects.new(name + " Hair", mesh)
    s.collection.objects.link(hairObj)
    hairObj.parent = r
    mesh.materials.append(b.data.objects[name + " Crown"].data.materials[0])
    hairObj.vertex_groups.new(name="head-2").add(list(range(len(verts))), 1, "REPLACE")
    hairObj.modifiers.new("Bind", "ARMATURE").object = r
    for k in range(744):
        t = k / 24
        vals = dict.fromkeys(keys, 0.0)
        for who, ph, a0, a1 in events:
            if who != role or t < a0 - 0.085 or t > a1 + 0.08 or ph in " ˈˌ^$.,?!_":
                continue
            w = pulse(t + 0.022, (a0 + a1) / 2, max(0.043, (a1 - a0) * 0.67))
            for label, amp in [
                (
                    "Open",
                    (
                        0.94
                        if ph in "aá"
                        else 0.57 if ph in "eoɛɔ" else 0.22 if ph in "iu" else 0.09
                    ),
                ),
                ("Round", ph in "ouw"),
                ("Spread", ph in "iejs"),
                ("Seal", ph in "mpbβ"),
                ("Bite", ph in "fv"),
            ]:
                vals[label] = max(vals[label], amp * w)
        vals["Open"] *= 1 - vals["Seal"]
        vals["Blink"] = max(
            pulse(t, c + 0.23 * role, 0.065)
            for c in [1.2, 4.1, 7.7, 11.5, 15.3, 19.7, 24.2, 26.9]
        )
        vals["Brow"] = max(
            pulse(t, c, 0.62)
            for c in ([1.4, 9.5, 17.6, 24.6] if role else [5.4, 11.8, 22.4, 24.2])
        )
        vals["Frown"] = pulse(t, 2.5, 1.2) + pulse(t, 18.7, 1.1)
        for label, v in vals.items():
            keyed(keys[label], "value", float(v), k)
        if k % 2:
            continue
        look = ramp(t, 13.5, 0.9) - ramp(t, 19.7, 0.8)
        scare = ramp(t, 23.65, 0.68)
        lean = 0.064 * sin(t * 1.8) + 0.12 * look - 0.15 * scare
        for bn, angles in [
            ("spine-2", (lean * 0.44, side * 0.042 * sin(t), 0.015 * cos(t))),
            ("spine-1", (0.024 * sin(t * 2.6), side * 0.06 * look, 0)),
            (
                "head-2",
                (
                    0.22 * look + 0.045 * sin(t * 3.3) + 0.07 * vals["Open"],
                    side
                    * (0.18 + 0.09 * sin(t * 1.6) + (0.52 if role else 0.21) * scare),
                    0.056 * sin(t * 1.2),
                ),
            ),
        ]:
            pb = r.pose.bones[bn]
            pb.rotation_mode = "XYZ"
            keyed(pb, "rotation_euler", angles, k)
        for arm, sg in [("l-", 1), ("r-", -1)]:
            lift = (
                (ramp(t, 12, 0.93) - ramp(t, 20, 1.1))
                if not role and sg == -1
                else pulse(t, 2.4 if role else 5.5, 1.7) * 0.42
            )
            from mathutils import Quaternion

            prev = Quaternion()
            for bn, direction in [
                ("elbow", (sg * 0.26, -0.15 - 0.52 * lift, -1)),
                (
                    "hand",
                    (
                        -sg * (0.12 + 0.39 * lift),
                        -0.34 - 0.65 * lift,
                        -0.92 + 1.74 * lift,
                    ),
                ),
                ("hand-2", (-sg * 0.23, -0.43, -0.8 + 1.65 * lift)),
            ]:
                pb = r.pose.bones[arm + bn]
                rest = pb.bone.matrix_local.to_quaternion()
                world = (rest @ Vector((0, 1, 0))).rotation_difference(
                    Vector(direction).normalized()
                )
                pb.rotation_mode = "QUATERNION"
                keyed(
                    pb,
                    "rotation_quaternion",
                    rest.inverted() @ prev.inverted() @ world @ rest,
                    k,
                )
                prev = world
            for finger in range(1, 6):
                pb = r.pose.bones[arm + "finger-%d-2" % finger]
                pb.rotation_mode = "XYZ"
                keyed(pb, "rotation_euler", (0.14 + 0.35 * lift, 0, 0), k)
s.frame_set(346)
r = b.data.objects["Leo"]
b.ops.mesh.primitive_cube_add(location=(-0.065, -0.111, 1.395))
phone = b.context.object
phone.name = "Phone"
phone.dimensions = (0.014, 0.084, 0.166)
phone.rotation_euler.z = 0.62
b.ops.object.transform_apply(location=False, rotation=False, scale=True)
m = b.data.materials.new("Graphite")
m.diffuse_color = (0.009, 0.016, 0.023, 1)
phone.data.materials.append(m)
bev = phone.modifiers.new("Edge", "BEVEL")
bev.width = 0.005
bev.segments = 3
world = phone.matrix_world.copy()
phone.parent = r
phone.parent_type = "BONE"
phone.parent_bone = "r-hand-2"
phone.matrix_world = world
for k, value in [(1, 0.001), (277, 0.001), (288, 1), (493, 1), (507, 0.001)]:
    keyed(phone, "scale", (value,) * 3, k)
for obj in b.data.objects:
    if obj.type == "MESH":
        for pol in obj.data.polygons:
            pol.use_smooth = True
for pos, color, power in [
    ((-2, -2, 2.7), (1, 0.53, 0.22), 110),
    ((1, 1, 2.4), (0.2, 0.64, 1), 155),
    ((0.2, -2, 1.7), (0.59, 0.77, 1), 35),
]:
    b.ops.object.light_add(type="AREA", location=pos)
    light = b.context.object
    light.data.energy = power
    light.data.color = color
    light.data.size = 1.4
    light.rotation_euler = (
        (Vector((0, 0, 1.38)) - light.location).to_track_quat("-Z", "Y").to_euler()
    )
b.ops.object.camera_add(location=(0, -2.9, 1.09))
s.camera = b.context.object
s.camera.rotation_euler = (math.pi / 2, 0, 0)
s.camera.data.lens = 52
s.render.resolution_x = 720
s.render.resolution_y = 1280
s.render.resolution_percentage = 100
s.render.engine = "CYCLES"
s.cycles.samples = 24
s.render.use_sequencer = False
s.frame_set(1)
s.sequence_editor_create().sequences.new_sound(
    "Dialog", os.path.abspath("take/mix.wav"), 1, 1
)
b.ops.file.pack_all()
b.ops.wm.save_as_mainfile(filepath=os.path.abspath("La-Llave-V5.blend"), compress=True)
