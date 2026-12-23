import numpy as np

V = []
G = {}
for l in open("human.obj"):
    p = l.split()
    if not p:
        continue
    if p[0] == "v":
        V.append(list(map(float, p[1:4])))
    if p[0] == "g":
        g = G.setdefault(p[1], [])
    if p[0] == "f":
        g.append([int(q.split("/")[0]) - 1 for q in p[1:]])
V = np.array(V)[:, [0, 2, 1]] * [0.1, -0.1, 0.1]
V[:, 2] -= V[:13380, 2].min()
J = {
    k[6:]: V[np.unique(np.array(v))].mean(0)
    for k, v in G.items()
    if k.startswith("joint-")
}
import bpy as b, os

b.ops.wm.read_factory_settings(use_empty=True)
env = np.load("out/env.npy")


def make(name, verts, faces):
    mesh = b.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = b.data.objects.new(name, mesh)
    b.context.collection.objects.link(obj)
    for p in mesh.polygons:
        p.use_smooth = True
    return obj


def bind(o, r):
    o.parent = r
    o.modifiers.new("Skin", "ARMATURE").object = r


for role, ref in enumerate([8, 4]):
    name = ["Leo", "Ines"][role]
    scale = np.array([1.08, 1.04, 1.02]) if not role else np.array([0.94, 0.98, 0.98])
    b.ops.object.armature_add(enter_editmode=True)
    r = b.context.object
    r.name = name
    bones = r.data.edit_bones
    bones.remove(bones[0])
    segments = {}

    def chain(names, parent=None):
        for a, c in zip(names, names[1:]):
            bone = bones.new(c)
            bone.head = J[a] * scale
            bone.tail = J[c] * scale
            if parent:
                bone.parent = bones[parent]
            segments[c] = (J[a] * scale, J[c] * scale)
            parent = c

    chain("pelvis spine-4 spine-3 spine-2 spine-1 neck head head-2".split())
    for side in ["l-", "r-"]:
        chain(
            [side + x for x in "upper-leg knee ankle foot-1 foot-2".split()], "spine-4"
        )
        chain(
            [side + x for x in "clavicle shoulder elbow hand hand-2".split()], "spine-1"
        )
        for f in range(1, 6):
            chain([side + f"finger-{f}-{j}" for j in range(1, 5)], side + "hand-2")
    b.ops.object.mode_set(mode="OBJECT")
    v = V[:13380] * scale
    body = make(name + " Body", v, G["body"])
    bind(body, r)
    for color in [
        (0.34, 0.165, 0.092, 1),
        (0.025, 0.04, 0.055, 1) if not role else (0.18, 0.017, 0.024, 1),
        (0.02, 0.023, 0.03, 1),
    ]:
        m = b.data.materials.new(name)
        m.diffuse_color = color
        body.data.materials.append(m)
    for p in body.data.polygons:
        x, y, z = np.array(p.center) / scale
        p.material_index = 2 if z < 0.91 else int(z < 1.4 and abs(x) < 0.422)
    distances = []
    for key, (a, c) in segments.items():
        body.vertex_groups.new(name=key)
        d = c - a
        distances.append(
            np.linalg.norm(
                v - a - np.clip(((v - a) @ d) / (d @ d), 0, 1)[:, None] * d, axis=1
            )
        )
    dist = np.array(distances).T
    near = dist.argsort()[:, :3]
    weight = (np.take_along_axis(dist, near, axis=1) + 0.003) ** -5
    weight /= weight.sum(axis=1)[:, None]
    for j, row in enumerate(near):
        for h, index in enumerate(row):
            body.vertex_groups[int(index)].add([j], float(weight[j, h]), "REPLACE")
    a = np.load(f"out/v{ref}.npy")
    u = a[:, 0] / (
        470 if role else b.data.images.load(os.path.abspath("out/p8.png")).size[0]
    )
    tex = b.data.images.load(os.path.abspath(f"out/p{ref}.png"), check_existing=True)
    tex.pack()
    uv = np.stack((u, 1 - a[:, 1] / tex.size[1]), 1)
    x = a[263] - a[33]
    x /= np.linalg.norm(x)
    y = a[152] - a[10]
    z = np.cross(x, y)
    z /= np.linalg.norm(z)
    y = np.cross(z, x)
    pts = (a - (a[33] + a[263]) / 2) @ np.stack([x, z, -y], 1)
    pts *= 0.09 / np.linalg.norm(a[263] - a[33])
    pts += np.array([0, -0.154, 1.545])
    faces = [
        [int(q.split("/")[0]) - 1 for q in l.split()[1:]]
        for l in open("canonical.obj")
        if l.startswith("f ")
    ]
    face = make(name + " Face", pts * scale, faces)
    bind(face, r)
    face.vertex_groups.new(name="head-2").add(list(range(len(a))), 1, "REPLACE")
    layer = face.data.uv_layers.new()
    for l in face.data.loops:
        layer.data[l.index].uv = uv[l.vertex_index]
    m = b.data.materials.new(name + " Face")
    m.use_nodes = True
    node = m.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = tex
    m.node_tree.links.new(
        node.outputs[0], m.node_tree.nodes.get("Principled BSDF").inputs[0]
    )
    face.data.materials.append(m)
    face.shape_key_add(name="Basis")
    jaw = face.shape_key_add(name="Speech")
    for j, p in enumerate(pts):
        jaw.data[j].co.z -= 0.012 * np.clip((pts[13, 2] - p[2]) / 0.014, 0, 1)
    for k, amp in enumerate(env[:, role]):
        jaw.value = float(amp)
        jaw.keyframe_insert("value", frame=k + 1)
    r.location.x = role - 0.5
    print(name, len(r.data.bones))
b.context.scene.frame_end = len(env)
b.context.scene.render.fps = 24
b.ops.wm.save_as_mainfile(filepath=os.path.abspath("Dobles-V4.blend"), compress=True)
