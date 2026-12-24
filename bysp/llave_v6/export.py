import bpy as b, numpy as np, sys, os

s = b.context.scene
os.makedirs("cache6", exist_ok=True)
objs = [o for o in b.data.objects if o.type == "MESH"]


def arr(seq, attr, n, dtype="f"):
    a = np.empty((len(seq), n), dtype)
    seq.foreach_get(attr, a.ravel())
    return a


for k in ([24, 120, 345, 532, 608] if "test" in sys.argv else range(0, 666)):
    s.frame_set(k + 1)
    dg = b.context.evaluated_depsgraph_get()
    xyz = []
    attr = []
    ix = []
    base = 0
    for o in objs:
        ob = o.evaluated_get(dg)
        m = ob.data
        v = arr(m.vertices, "co", 3)
        mat = np.array(ob.matrix_world)
        xyz.append(
            np.hstack(
                [
                    v @ mat[:3, :3].T + mat[:3, 3],
                    arr(m.vertices, "normal", 3) @ mat[:3, :3].T,
                ]
            )
        )
        if k == 0 or ("test" in sys.argv and k == 24):
            tri = arr(m.loop_triangles, "vertices", 3, "i")
            ix.append(tri + base)
            base += len(v)
            attrs = np.zeros((len(v), 6))
            attrs[:, :3] = o.data.materials[0].diffuse_color[:3]
            if o.name.endswith("Face"):
                attrs[arr(m.loops, "vertex_index", 1, "i").ravel(), 3:5] = arr(
                    m.uv_layers.active.data, "uv", 2
                )
                attrs[:, 4] = 1 - attrs[:, 4]
                attrs[:, 5] = 1 if o.name.startswith("Leo") else 2
                attrs[468:, 5] += 0.1
            elif o.name.endswith("Body"):
                colors = np.array(
                    [
                        [0.31, 0.152, 0.08],
                        (
                            [0.21, 0.032, 0.021]
                            if "Ines" in o.name
                            else [0.024, 0.044, 0.061]
                        ),
                        [0.013, 0.023, 0.034],
                    ]
                )
                attrs[tri.ravel(), :3] = colors[
                    arr(m.loop_triangles, "material_index", 1, "i").ravel().repeat(3)
                ]
            if any(
                label in o.name
                for label in ["Overcoat", "Ribbing", "Lapel", "Sleeve", "trim"]
            ):
                attrs[:, 5] = -1 if o.name.startswith("Ines") else -2
                attrs[:, 3:5] = np.column_stack([v[:, 0] + v[:, 1] * 0.34, v[:, 2]])
            elif "Neck" in o.name:
                attrs[:, 5] = -3
            if o.name == "Display":
                attrs[:, 5] = 3
                attrs[:, 3:5] = [[0, 1], [1, 1], [1, 0], [0, 0]]
            attr.append(attrs)
    if attr:
        np.savez(
            "cache6/top.npz",
            attr=np.vstack(attr).astype("f"),
            ix=np.vstack(ix).astype("i"),
        )
    np.save("cache6/%d" % k, np.vstack(xyz).astype("f"))
