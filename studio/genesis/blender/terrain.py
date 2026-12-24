"""Valle del Aurel: localización recurrente. Heightfield determinista (numpy) con fBm crestado, deformación de
dominio, valle glaciar en U excavado a lo largo del río meandriforme, llanura aluvial y erosión térmica.
Materiales por pendiente/altura (hierba, roca, nieve) con proyección triplanar; río, árboles y rocas instanciados.
Unidades: metros. El río corre a lo largo de +Y. height_at(x, y) permite posar personajes y objetos."""
from __future__ import annotations
import math
import numpy as np
import bpy
from . import common as C, polyhaven as ph, scatter

SIZE = 6000.0       # lado del terreno (m)
RES = 900           # vértices por lado
_H = {}


def _fbm(x, y, octaves, seed, ridged=False, lac=2.03, gain=0.5):
    rng = np.random.default_rng(seed)
    out = np.zeros_like(x); amp = 1.0; f = 1.0; norm = 0
    for o in range(octaves):
        ph_ = rng.uniform(0, 1000, 2); ang = rng.uniform(0, 6.28)
        xr = (x * math.cos(ang) - y * math.sin(ang)) * f + ph_[0]; yr = (x * math.sin(ang) + y * math.cos(ang)) * f + ph_[1]
        n = _value_noise(xr, yr, seed + o)
        if ridged: n = 1 - np.abs(n * 2 - 1); n = n * n
        out += n * amp; norm += amp; amp *= gain; f *= lac
    return out / norm


def _value_noise(x, y, seed):
    xi = np.floor(x).astype(np.int64); yi = np.floor(y).astype(np.int64); xf = x - xi; yf = y - yi
    def h(i, j):
        v = (i * 374761393 + j * 668265263 + seed * 2147483647) & 0xFFFFFFFF
        v = (v ^ (v >> 13)) * 1274126177 & 0xFFFFFFFF
        return (v & 0xFFFF) / 65535.0
    u = xf * xf * xf * (xf * (xf * 6 - 15) + 10); v = yf * yf * yf * (yf * (yf * 6 - 15) + 10)
    a = h(xi, yi); b = h(xi + 1, yi); c = h(xi, yi + 1); d = h(xi + 1, yi + 1)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


def river_x(y):
    """Trazado del río (meandros), en metros."""
    return 140 * np.sin(y / 420.0) + 60 * np.sin(y / 170.0 + 1.3) + 25 * np.sin(y / 61.0 + 0.4)


def heightfield(seed=7, res=RES, size=SIZE):
    if (seed, res) in _H: return _H[(seed, res)]
    lin = np.linspace(-size / 2, size / 2, res); X, Y = np.meshgrid(lin, lin)
    s = 1 / 1300.0
    wx = _fbm(X * s * 0.7, Y * s * 0.7, 4, seed + 11) - 0.5; wy = _fbm(X * s * 0.7 + 5, Y * s * 0.7 + 9, 4, seed + 12) - 0.5
    Xw, Yw = X + wx * 900, Y + wy * 900
    ridges = _fbm(Xw * s, Yw * s, 9, seed, ridged=True, gain=0.52)
    hills = _fbm(Xw * s * 2.2, Yw * s * 2.2, 7, seed + 3)
    h = 1650 * ridges ** 1.35 + 260 * hills
    # valle en U a lo largo del río
    d = np.abs(X - river_x(Y))
    floor_w, wall = 170.0, 950.0
    t = np.clip((d - floor_w) / wall, 0, 1); u = t * t * (3 - 2 * t)
    floor = 40 + Y * 0.012 + 6 * (_fbm(X / 300, Y / 300, 4, seed + 5) - 0.5)
    h = floor + (h - floor).clip(0) * u ** 1.15 + 18 * u
    # cauce
    ch = np.clip(1 - d / 22.0, 0, 1); h -= 3.2 * ch * ch * (3 - 2 * ch)
    # erosión térmica
    talus = 0.9 * (size / res)
    for _ in range(25):
        for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = np.roll(np.roll(h, sx, 1), sy, 0); dh = h - nb
            mv = np.where(dh > talus, (dh - talus) * 0.12, 0)
            h -= mv; h += np.roll(np.roll(mv, -sx, 1), -sy, 0)
    _H[(seed, res)] = (lin, h)
    return lin, h


def height_at(x, y, seed=7):
    lin, h = heightfield(seed); n = len(lin); step = lin[1] - lin[0]
    fx = (x - lin[0]) / step; fy = (y - lin[0]) / step
    i = int(np.clip(np.floor(fx), 0, n - 2)); j = int(np.clip(np.floor(fy), 0, n - 2)); a = fx - i; b = fy - j
    return float(h[j, i] * (1 - a) * (1 - b) + h[j, i + 1] * a * (1 - b) + h[j + 1, i] * (1 - a) * b + h[j + 1, i + 1] * a * b)


def _triplanar_mat(name, layers):
    """layers: [(tex, scale)] = hierba, roca, nieve; mezcla por pendiente (normal Z) y altura."""
    m, N, Lk, P = C.node_mat(name)
    tc = N.new("ShaderNodeTexCoord"); geo = N.new("ShaderNodeNewGeometry")
    def tex_set(tex, scale, prefix):
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,) * 3; Lk.new(tc.outputs["Object"], mp.inputs["Vector"])
        out = {}
        for k in ("Diffuse", "Rough", "nor_gl"):
            if k not in tex: continue
            t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(tex[k], check_existing=True)
            t.projection = "BOX"; t.projection_blend = 0.5
            if k != "Diffuse": t.image.colorspace_settings.name = "Non-Color"
            Lk.new(mp.outputs[0], t.inputs["Vector"]); out[k] = t.outputs[0]
        return out
    g, r, s = [tex_set(t, sc, i) for i, (t, sc) in enumerate(layers)]
    sep = N.new("ShaderNodeSeparateXYZ"); Lk.new(geo.outputs["Normal"], sep.inputs[0])
    slope = N.new("ShaderNodeMapRange"); slope.inputs["From Min"].default_value = 0.72; slope.inputs["From Max"].default_value = 0.86
    Lk.new(sep.outputs["Z"], slope.inputs["Value"])                    # 1 = llano (hierba), 0 = pared (roca)
    noise = N.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 0.004; noise.inputs["Detail"].default_value = 8
    Lk.new(tc.outputs["Object"], noise.inputs["Vector"])
    hz = N.new("ShaderNodeSeparateXYZ"); Lk.new(tc.outputs["Object"], hz.inputs[0])
    hadd = N.new("ShaderNodeMath"); hadd.operation = "MULTIPLY_ADD"; hadd.inputs[1].default_value = 260.0
    Lk.new(noise.outputs["Fac"], hadd.inputs[0]); Lk.new(hz.outputs["Z"], hadd.inputs[2])
    snow = N.new("ShaderNodeMapRange"); snow.inputs["From Min"].default_value = 1250; snow.inputs["From Max"].default_value = 1350
    Lk.new(hadd.outputs[0], snow.inputs["Value"])
    sflat = N.new("ShaderNodeMapRange"); sflat.inputs["From Min"].default_value = 0.45; sflat.inputs["From Max"].default_value = 0.65
    Lk.new(sep.outputs["Z"], sflat.inputs["Value"])
    smask = N.new("ShaderNodeMath"); smask.operation = "MULTIPLY"; Lk.new(snow.outputs[0], smask.inputs[0]); Lk.new(sflat.outputs[0], smask.inputs[1])
    treeline = N.new("ShaderNodeMapRange"); treeline.inputs["From Min"].default_value = 1100; treeline.inputs["From Max"].default_value = 900
    Lk.new(hadd.outputs[0], treeline.inputs["Value"])
    gmask = N.new("ShaderNodeMath"); gmask.operation = "MULTIPLY"; Lk.new(slope.outputs[0], gmask.inputs[0]); Lk.new(treeline.outputs[0], gmask.inputs[1])
    def mix3(key, nc=False):
        a = N.new("ShaderNodeMix"); a.data_type = "RGBA"; Lk.new(gmask.outputs[0], a.inputs[0])
        Lk.new(r[key], a.inputs[6]); Lk.new(g[key], a.inputs[7])
        b = N.new("ShaderNodeMix"); b.data_type = "RGBA"; Lk.new(smask.outputs[0], b.inputs[0])
        Lk.new(a.outputs[2], b.inputs[6]); Lk.new(s[key], b.inputs[7])
        return b.outputs[2]
    diff = mix3("Diffuse")
    tint = N.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"
    Lk.new(gmask.outputs[0], tint.inputs[0]); Lk.new(diff, tint.inputs[6])
    macro = N.new("ShaderNodeTexNoise"); macro.inputs["Scale"].default_value = 0.0025; macro.inputs["Detail"].default_value = 6
    Lk.new(tc.outputs["Object"], macro.inputs["Vector"])
    mr = N.new("ShaderNodeValToRGB"); e = mr.color_ramp.elements
    e[0].position, e[0].color = 0.35, (0.45, 0.75, 0.25, 1); e[1].position, e[1].color = 0.65, (0.75, 0.85, 0.4, 1)
    Lk.new(macro.outputs["Fac"], mr.inputs[0]); Lk.new(mr.outputs[0], tint.inputs[7])
    Lk.new(tint.outputs[2], P.inputs["Base Color"])
    rr = N.new("ShaderNodeSeparateColor"); Lk.new(mix3("Rough"), rr.inputs[0]); Lk.new(rr.outputs[0], P.inputs["Roughness"])
    nm = N.new("ShaderNodeNormalMap"); Lk.new(mix3("nor_gl"), nm.inputs["Color"]); Lk.new(nm.outputs[0], P.inputs["Normal"])
    return m


def build_terrain(seed=7, res=RES, size=SIZE):
    lin, h = heightfield(seed, res, size)
    n = len(lin); X, Y = np.meshgrid(lin, lin)
    verts = np.stack([X.ravel(), Y.ravel(), h.ravel()], 1)
    ii, jj = np.meshgrid(np.arange(n - 1), np.arange(n - 1)); a = (jj * n + ii).ravel()
    quads = np.stack([a, a + 1, a + n + 1, a + n], 1)
    me = bpy.data.meshes.new("Valley")
    me.vertices.add(len(verts)); me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    me.loops.add(quads.size); me.loops.foreach_set("vertex_index", quads.astype(np.int32).ravel())
    me.polygons.add(len(quads)); me.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(quads), 4, np.int32)); me.update(); me.validate()
    me.shade_smooth()
    t = C.link(bpy.data.objects.new("Valley", me))
    t.data.materials.append(_triplanar_mat("valley", [(ph.texture("aerial_grass_rock"), 0.05), (ph.texture("aerial_rocks_02"), 0.02),
                                                      (ph.texture("snow_02"), 0.05)]))
    return t


def build_river(seed=7, y0=-3000, y1=3000, step=6.0, width=34.0):
    ys = np.arange(y0, y1, step); xs = river_x(ys)
    verts, faces = [], []
    for k, (x, y) in enumerate(zip(xs, ys)):
        dx = (river_x(y + 1) - river_x(y - 1)) / 2; nrm = np.array([1, -dx]) / math.hypot(1, dx)
        w = width * (0.85 + 0.3 * math.sin(y / 230.0))
        zc = height_at(x, y, seed) + 2.4
        for sgn in (-1, 1):
            verts.append((x + sgn * nrm[0] * w / 2, y + sgn * nrm[1] * w / 2, zc))
        if k: faces.append((2 * k - 2, 2 * k - 1, 2 * k + 1, 2 * k))
    me = bpy.data.meshes.new("River"); me.from_pydata(verts, [], faces); me.update(); me.shade_smooth()
    r = C.link(bpy.data.objects.new("River", me))
    m, N, Lk, P = C.node_mat("river_water")
    P.inputs["Base Color"].default_value = (0.008, 0.016, 0.018, 1); P.inputs["Roughness"].default_value = 0.06
    P.inputs["Transmission Weight"].default_value = 0.0; P.inputs["IOR"].default_value = 1.333
    tc = N.new("ShaderNodeTexCoord"); wv = N.new("ShaderNodeTexNoise"); wv.inputs["Scale"].default_value = 0.12; wv.inputs["Detail"].default_value = 10
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 0.35, 1); Lk.new(tc.outputs["Object"], mp.inputs["Vector"])
    Lk.new(mp.outputs[0], wv.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; Lk.new(wv.outputs["Fac"], bp.inputs["Height"]); Lk.new(bp.outputs[0], P.inputs["Normal"])
    r.data.materials.append(m)
    return r


def tree_mask_vgroup(t, seed=7, clear=None):
    """Grupo de vértices 'trees': laderas moderadas, por debajo del límite forestal, fuera de la llanura y con claros."""
    lin, h = heightfield(seed); n = len(lin)
    gy, gx = np.gradient(h, lin[1] - lin[0]); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    X, Y = np.meshgrid(lin, lin); d = np.abs(X - river_x(Y))
    patch = _fbm(X / 260, Y / 260, 5, seed + 21)
    w = np.clip((46 - slope) / 10, 0, 1) * np.clip((1150 - h) / 150, 0, 1) * np.clip((d - 60) / 120, 0, 1) * np.clip((patch - 0.42) * 5, 0, 1)
    if clear:
        cx, cy, cr = clear; w *= np.clip((np.hypot(X - cx, Y - cy) - cr) / 60, 0, 1)
    vg = t.vertex_groups.new(name="trees")
    for idx, val in enumerate(w.ravel()):
        if val > 0.01: vg.add([idx], float(val), "REPLACE")
    return vg


def add_forest(t, density=0.004, seed=7, models=("fir_tree_01", "pine_tree_01"), clear=None):
    objs = []
    for mname in models:
        objs += [o for o in C.append_objects(ph.model(mname)) if o.type == "MESH" and "LOD" not in o.name or o.name.endswith("LOD1")]
    col = scatter.collection_of(objs, "trees")
    tree_mask_vgroup(t, seed, clear)
    return scatter.scatter(t, col, density=density, scale=(0.8, 1.5), seed=seed, mask_vgroup="trees")


def valley_fog(z_top=220.0, density=0.0009, color=(0.82, 0.86, 0.92)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, z_top / 2)); f = bpy.context.active_object; f.name = "ValleyFog"
    f.scale = (SIZE, SIZE, z_top)
    m = bpy.data.materials.new("valley_fog"); m.use_nodes = True; N = m.node_tree.nodes; Lk = m.node_tree.links; N.remove(N["Principled BSDF"])
    pv = N.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (*color, 1)
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); Lk.new(tc.outputs["Generated"], sep.inputs[0])
    fall = N.new("ShaderNodeMath"); fall.operation = "POWER"; fall.inputs[1].default_value = 2.0
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; Lk.new(sep.outputs["Z"], inv.inputs[1])
    Lk.new(inv.outputs[0], fall.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 4; Lk.new(tc.outputs["Generated"], nz.inputs["Vector"])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; Lk.new(fall.outputs[0], mul.inputs[0]); Lk.new(nz.outputs["Fac"], mul.inputs[1])
    d = N.new("ShaderNodeMath"); d.operation = "MULTIPLY"; d.inputs[1].default_value = density * 2; Lk.new(mul.outputs[0], d.inputs[0])
    Lk.new(d.outputs[0], pv.inputs["Density"]); Lk.new(pv.outputs[0], N["Material Output"].inputs["Volume"])
    f.data.materials.append(m); return f
