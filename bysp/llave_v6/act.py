"""Run in Blender 4.3 with the private V4 file open."""

import bpy as b, numpy as np, json, os, math, sys
from mathutils import Vector, Euler
from math import sin, cos

s = b.context.scene
s.frame_start = 1
s.frame_end = 744
s.render.fps = 24
events = json.load(open("take6/phonemes.json"))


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
    # Continue the actual boundary loops to the occiput with shared vertices.
    rim = [
        10,
        338,
        297,
        332,
        284,
        251,
        389,
        356,
        454,
        323,
        361,
        288,
        397,
        365,
        379,
        378,
        400,
        377,
        152,
        148,
        176,
        149,
        150,
        136,
        172,
        58,
        132,
        93,
        234,
        127,
        162,
        21,
        54,
        103,
        67,
        109,
    ]
    original = [tuple(poly.vertices) for poly in f.data.polygons]
    f.data.clear_geometry()
    vs = list(p)
    uv = list(a[:, :2])
    fade = [1.0] * 468
    last = rim
    for row in range(1, 17):
        ids = []
        for j, index in enumerate(rim):
            angle = math.pi * j / 18
            x, y, z = p[index] - origin
            t = row / 16
            # Arc around ears, base of jaw and hairline
            h = math.sin(math.pi * t)
            w = math.cos(t * math.pi / 2)
            pt = origin + np.array(
                [
                    x * w + 0.023 * h * sin(angle),
                    y * (1 - t) + 0.168 * t + 0.028 * t * t,
                    z * w + 0.025 * h * cos(angle) + 0.039 * t,
                ]
            )
            ids.append(len(vs))
            vs.append(pt)
            extent = min(1, row / 3)
            q = (
                a[index, :2]
                + np.array(
                    [sin(angle) * 22, -cos(angle) * (49 if cos(angle) > 0.3 else 17)]
                )
                * extent
            )
            uv.append(np.clip(q, [1, 1], [468, 834]))
            fade.append(max(0, 1 - row / 4))
        for j in range(36):
            original.append((last[j - 1], last[j], ids[j], ids[j - 1]))
        last = ids
    original.append(tuple(last))
    p = np.array(vs)
    a = np.array(uv)
    f.data.from_pydata(vs, [], original)
    f.data.update()
    if not f.data.uv_layers.active:
        f.data.uv_layers.new()
    f.vertex_groups.new(name="head-2").add(list(range(len(vs))), 1.0, "REPLACE")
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
                co.z -= fade[j] * 0.009 * lower * math.exp(-((u / 0.046) ** 2))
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
    rig = r

    def accessory(label, verts, faces, color, bone):
        data = b.data.meshes.new(label)
        data.from_pydata(verts, [], faces)
        data.update()
        obj = b.data.objects.new(name + " " + label, data)
        s.collection.objects.link(obj)
        obj.parent = rig
        mat = b.data.materials.new(label)
        mat.diffuse_color = (*color, 1)
        data.materials.append(mat)
        obj.vertex_groups.new(name=bone).add(list(range(len(verts))), 1, "REPLACE")
        obj.modifiers.new("Skin", "ARMATURE").object = rig
        return obj

    def shell(label, profile, color, bone, fold=0.002):
        verts = []
        faces = []
        for ix, (z, rx, ry, offset) in enumerate(profile):
            for j in range(80):
                th = j * math.pi / 40
                d = fold * (sin(9 * th + ix * 0.38) + 0.28 * sin(26 * th - ix * 0.45))
                verts.append(
                    ((rx + d) * sin(th), offset - (ry + d) * cos(th), z * scale)
                )
                k = len(verts) - 1
                if ix:
                    faces.append(
                        (
                            k - 80,
                            k - 80 + (1 if j < 79 else -79),
                            k + (1 if j < 79 else -79),
                            k,
                        )
                    )
        return accessory(label, verts, faces, color, bone)

    coat = (0.115, 0.012, 0.008) if role else (0.011, 0.018, 0.023)
    for v in body.data.vertices:
        x, y, z = v.co
        if z > 1.41 * scale:
            v.co.x *= 0.59
            v.co.y *= 0.49
        if 0.88 < z < 1.39 and abs(x) < 0.198:
            v.co.x *= 0.91
            v.co.y *= 0.92
        if abs(x) > 0.34 and y < -0.14:
            # compress palm and digit spread around the hand's longitudinal axis
            sg = np.sign(x)
            center = np.array([sg * 0.44, -0.188, 1.024]) * np.array(
                [0.94, 0.98, 0.98] if role else [1.08, 1.04, 1.02]
            )
            axis = np.array([sg * 0.031, -0.113, -0.077])
            axis /= np.linalg.norm(axis)
            d = np.array(v.co) - center
            v.co = Vector(center + d - 0.14 * (d - axis * (axis @ d)))
    body.modifiers["Skin"].use_deform_preserve_volume = True
    for pol in body.data.polygons:
        x, y, z = pol.center
        pol.material_index = (
            0
            if z > 1.405 * scale or (abs(x) > 0.375 and y < -0.18)
            else (2 if z < 0.9 else 1)
        )
    body.data.materials[1].diffuse_color = (*coat, 1)
    shell(
        "Overcoat",
        [
            (0.806, 0.177, 0.144, 0),
            (0.816, 0.18, 0.145, 0),
            (0.93, 0.168, 0.139, 0),
            (1.01, 0.15, 0.122, 0),
            (1.095, 0.157, 0.127, 0),
            (1.14, 0.172, 0.138, -0.008),
            (1.207, 0.19, 0.15, -0.01),
            (1.261, 0.201, 0.144, -0.009),
            (1.32, 0.215, 0.124, -0.01),
            (1.354, 0.173, 0.106, -0.01),
            (1.395, 0.076, 0.081, -0.011),
        ],
        coat,
        "spine-1",
        0.004,
    )
    shell(
        "Ribbing",
        [
            (1.36, 0.1, 0.108, -0.01),
            (1.38, 0.091, 0.097, -0.011),
            (1.40, 0.077, 0.084, -0.014),
            (1.416, 0.078, 0.088, -0.015),
            (1.419, 0.071, 0.082, -0.014),
        ],
        (0.132, 0.015, 0.01) if role else (0.016, 0.025, 0.031),
        "neck",
        0.0014,
    )
    shell(
        "Neck",
        [
            (1.352, 0.068, 0.061, -0.041),
            (1.408, 0.057, 0.068, -0.045),
            (1.451, 0.055, 0.067, -0.052),
            (1.51, 0.066, 0.067, -0.049),
        ],
        (0.154, 0.057, 0.023),
        "neck",
        0,
    )
    for sign in (-1, 1):
        sidebone = ("l-" if sign > 0 else "r-") + "shoulder"
        sphere(
            name + " Sleeve",
            (sign * 0.166, -0.016, 1.312 * scale),
            (0.058, 0.082, 0.069),
            coat,
            r,
            sidebone,
        )
        # Sleeve follows the upper arm, with a rolled wool cuff at the wrist.
        for armPart, radius in [("elbow", 0.069), ("hand", 0.053)]:
            bone = ("l-" if sign > 0 else "r-") + armPart
            rest = r.data.bones[bone]
            verts = []
            quads = []
            for h in range(22):
                t = h / 21
                for j in range(36):
                    angle = j * math.pi / 18
                    rr = (
                        radius * (1 - 0.22 * t) * (0.8 + 0.2 * min(1, t * 7))
                        + 0.002 * sin(5 * angle + 2 * t)
                        + 0.0025 * cos(29 * t + sin(angle * 3))
                    )
                    if h in (18, 20):
                        rr += 0.003
                    coords = Vector(
                        (
                            rr * cos(angle),
                            rest.length * (t * 1.03 - 0.03),
                            rr * sin(angle),
                        )
                    )
                    verts.append(rest.matrix_local @ coords)
                    n = len(verts) - 1
                    if h:
                        nex = n + (1 if j < 35 else -35)
                        quads.append((n - 36, nex - 36, nex, n))
            accessory("Sleeve fold", verts, quads, coat, bone)
        if not role:
            pts = [
                (sign * x, y, z * scale)
                for x, y, z in [
                    (0.105, -0.09, 1.424),
                    (0.155, -0.108, 1.354),
                    (0.115, -0.146, 1.288),
                    (0.147, -0.142, 1.276),
                    (0.011, -0.17, 1.094),
                    (0.061, -0.172, 1.287),
                ]
            ]
            accessory(
                "Lapel",
                pts,
                [(0, 1, 2, 5), (2, 3, 4, 5)],
                (0.034, 0.049, 0.056),
                "spine-1",
            )
        sphere(
            name + " Ear",
            (sign * 0.076, -0.066, 1.53 * scale),
            (0.012, 0.019, 0.032),
            (0.17, 0.056, 0.024),
            r,
            "head-2",
        )
    if not role:
        shell(
            "Jacket trim",
            [
                (1.383, 0.111, 0.093, -0.018),
                (1.416, 0.116, 0.102, -0.019),
                (1.434, 0.122, 0.107, -0.019),
            ],
            coat,
            "neck",
        )
    hair = (0.008, 0.004, 0.002)
    sphere(
        name + " Crown",
        (0, -0.041, 1.599 * scale),
        (0.086, 0.101, 0.069),
        hair,
        r,
        "head-2",
    )
    sphere(
        name + " Mouth",
        tuple(p[13] + [0, 0.021, -0.006]),
        (0.016, 0.003, 0.008),
        (0.003, 0.0004, 0.0003),
        r,
        "head-2",
    )
    rng = np.random.default_rng(626)
    verts = []
    polys = []
    # Each lock shares a curved guide with individual offset, taper and length.
    for lock in range(290 if role else 240):
        phi = rng.uniform(-math.pi, math.pi)
        front = max(cos(phi), 0.0)
        for strand in range(7):
            a0 = phi + rng.normal(0, 0.034)
            reach = rng.uniform(0.955, 1.045)
            width = rng.uniform(0.00034, 0.00145)
            base = len(verts)
            for h in range(12):
                t = h / 11
                th = (0.08 + t * (1.82 - 0.44 * front**5 + 0.38 * (1 - front))) * reach
                ang = (
                    a0
                    + (0.29 if role else 0.16) * (1 - t)
                    + 0.04 * sin(6 * t + 4 * phi)
                )
                x = 0.095 * reach * sin(th) * sin(ang)
                y = -0.041 - 0.124 * reach * sin(th) * cos(ang)
                z = (
                    1.596 * scale
                    + 0.077 * reach * cos(th)
                    + 0.002 * sin(11 * t + 7 * phi)
                )
                if role and abs(phi) < 0.75:
                    x += 0.025 * sin(phi * 3 + 0.4) * t**2
                    z -= 0.006 * t**3 * (1 + 0.56 * sin(phi * 13))
                if role and abs(phi) > 0.56:
                    drop = (0.11 + 0.076 * cos(5 * phi) ** 2) * t**3
                    x += (
                        np.sign(phi)
                        * (0.018 * sin(1.8 * t) + 0.009 * sin(11 * t + phi * 4))
                        * t
                    )
                    y += 0.018 * sin(7 * t + phi * 8) * t
                    z -= drop
                if not role and abs(phi) < 0.78:
                    z += 0.004 * sin(phi * 40 + t * 4) + 0.004 * rng.uniform(-1, 1)
                for sign in (-1, 1):
                    d = sign * width * (1 - 0.91 * t**4)
                    verts.append((x + d * cos(ang), y + d * sin(ang), z))
                if h:
                    j = base + 2 * h
                    polys.append((j - 2, j - 1, j + 1, j))
    accessory("Hair", verts, polys, hair, "head-2")
    # Narrow strands soften the transition at the forehead and temples.
    verts = []
    quads = []
    for h in range(238):
        phi = rng.uniform(-1.21, 1.21)
        span = rng.uniform(0.014, 0.029) if not role else rng.uniform(0.013, 0.034)
        x0 = 0.083 * sin(phi)
        base = len(verts)
        for j in range(8):
            t = j / 7
            x = (
                x0
                + t * (0.011 if not role else 0.027 * sin(3 * phi + 0.65))
                + 0.001 * sin(6 * t + phi)
            )
            y = -0.164 + 0.071 * (x / 0.082) ** 2 - 0.004 * sin(math.pi * t)
            z = (
                1.619 * scale
                - 0.045 * (x / 0.083) ** 2
                - t * span
                + 0.003 * sin(10 * phi)
            )
            for sg in (-1, 1):
                verts.append((x + sg * 0.00042 * (1 - 0.93 * t), y, z))
            if j:
                n = base + 2 * j
                quads.append((n - 2, n - 1, n + 1, n))
    accessory("Hairline", verts, quads, hair, "head-2")
    if role:
        verts = []
        quads = []
        for i in range(40):
            ph = rng.normal(0, 0.0026)
            sign = 1 if i < 24 else -1
            length = rng.uniform(0.084, 0.175)
            for j in range(23):
                t = j / 22
                x = sign * (0.029 + 0.036 * sin(t * 2.6) + 0.005 * sin(13 * t) + ph)
                y = -0.159 + 0.055 * (x / 0.082) ** 2 - 0.017 * sin(3 * t) + ph
                z = 1.628 * scale - t * length
                for sg in (-1, 1):
                    verts.append((x + sg * 0.00036 * (1 - 0.93 * t), y, z))
                if j:
                    n = len(verts) - 2
                    quads.append((n - 2, n - 1, n + 1, n))
        accessory("Tendrils", verts, quads, hair, "head-2")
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
        lean = 0.025 * sin(t * 1.8) + 0.12 * look - 0.15 * scare
        for bn, angles in [
            ("spine-2", (lean * 0.44, side * 0.042 * sin(t), 0.015 * cos(t))),
            ("spine-1", (0.024 * sin(t * 2.6), side * 0.06 * look, 0)),
            (
                "head-2",
                (
                    0.22 * look + 0.045 * sin(t * 3.3) + 0.026 * vals["Open"],
                    side
                    * (0.18 + 0.09 * sin(t * 1.6) + (0.33 if role else 0.21) * scare),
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
                ("elbow", (sg * 0.285, -0.08 - 0.52 * lift, -1)),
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
                grip = lift if not role and sg == -1 else 0.09
                for joint in (2, 3, 4):
                    pb = r.pose.bones[arm + f"finger-{finger}-{joint}"]
                    pb.rotation_mode = "XYZ"
                    bend = (0.21 + 0.045 * finger + 0.15 * grip) * [
                        0,
                        0,
                        0.74,
                        1.0,
                        0.57,
                    ][joint]
                    if finger == 1:
                        bend = -0.08 - 0.16 * grip
                    keyed(
                        pb, "rotation_euler", (bend, 0, -sg * (finger - 3) * 0.042), k
                    )
s.frame_set(346)
r = b.data.objects["Leo"]
b.ops.mesh.primitive_cube_add(location=(-0.036, -0.092, 1.412))
phone = b.context.object
phone.name = "Phone"
phone.dimensions = (0.014, 0.084, 0.166)
phone.rotation_euler.z = 1.79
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
# Insert a recessed photograph in the prop, facing Ines.
screen = b.data.meshes.new("Glass")
screen.from_pydata(
    [
        (-0.0073, y, z)
        for y, z in [(-0.037, -0.076), (0.037, -0.076), (0.037, 0.076), (-0.037, 0.076)]
    ],
    [],
    [(3, 2, 1, 0)],
)
panel = b.data.objects.new("Display", screen)
s.collection.objects.link(panel)
panel.parent = phone
layer = screen.uv_layers.new()
for loop in screen.loops:
    layer.data[loop.index].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][loop.vertex_index]
m = b.data.materials.new("Photo")
m.use_nodes = True
screen.materials.append(m)
node = m.node_tree.nodes.new("ShaderNodeTexImage")
node.image = b.data.images.load(os.path.abspath("out/p5.png"))
node.image.pack()
m.node_tree.links.new(
    node.outputs[0], m.node_tree.nodes.get("Principled BSDF").inputs[0]
)
# Use the glass plane and lateral rails as constraints for the grip.
for digit in range(1, 6):
    pb = r.pose.bones[f"r-finger-{digit}-4"]
    target = b.data.objects.new("Grip %d" % digit, None)
    s.collection.objects.link(target)
    target.parent = phone
    target.location = [
        (-0.012, -0.04, -0.013),
        (0.014, -0.018, 0.041),
        (0.014, 0.031, 0.038),
        (0.012, 0.044, 0.014),
        (0.011, 0.045, -0.015),
    ][digit - 1]
    target.empty_display_size = 0.003
    ik = pb.constraints.new("IK")
    ik.target = target
    ik.chain_count = 3
    ik.use_stretch = False
    ik.iterations = 28
    for k, weight in [(1, 0), (289, 0), (310, 0.94), (479, 0.94), (493, 0)]:
        keyed(ik, "influence", weight, k)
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
s.render.resolution_x = 1080
s.render.resolution_y = 1920
s.render.resolution_percentage = 100
s.render.engine = "CYCLES"
s.cycles.samples = 24
s.render.use_sequencer = False
s.frame_set(1)
s.sequence_editor_create().sequences.new_sound(
    "Dialog", os.path.abspath("take6/mix.wav"), 1, 1
)
b.ops.file.pack_all()
b.ops.wm.save_as_mainfile(filepath=os.path.abspath("La-Llave-V6.blend"), compress=True)
