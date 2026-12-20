"""Elementos del primer campamento: ramas con corteza, refugio cónico, fogata volumétrica (llama de cuerpo negro
procedural + humo), anillo de piedras, vestuario rústico (reteñido de prendas CC0)."""
from __future__ import annotations
import math, random
import bpy
from mathutils import Vector
from . import common as C, polyhaven as ph

_M = {}


def bark():
    if "bark" not in _M:
        _M["bark"] = C.pbr_material("bark", ph.texture("bark_brown_02", maps=("Diffuse", "Rough", "nor_gl")), scale=1.0, tint=(0.8, 0.75, 0.7))
    return _M["bark"]


def branch(p0, p1, r0=0.035, r1=0.012, seed=0, wobble=0.04, twigs=3):
    """Rama como curva con bisel cónico y ligeras torsiones; ramillas laterales."""
    rng = random.Random(seed)
    cu = bpy.data.curves.new("branch", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 1.0; cu.bevel_resolution = 3
    cu.use_fill_caps = True
    sp = cu.splines.new("NURBS"); n = 6; sp.points.add(n - 1)
    a, b = Vector(p0), Vector(p1)
    for i in range(n):
        t = i / (n - 1); p = a.lerp(b, t) + Vector((rng.gauss(0, wobble), rng.gauss(0, wobble), rng.gauss(0, wobble))) * (0 < i < n - 1)
        sp.points[i].co = (*p, 1); sp.points[i].radius = r0 * (1 - t) + r1 * t
    sp.use_endpoint_u = True; sp.order_u = 4
    o = C.link(bpy.data.objects.new("Branch", cu)); o.data.materials.append(bark())
    out = [o]
    for k in range(twigs):
        t = rng.uniform(0.35, 0.85); q = a.lerp(b, t); d = (b - a).normalized()
        side = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).cross(d).normalized()
        out += branch(q, q + (d * 0.4 + side * 0.6).normalized() * rng.uniform(0.15, 0.4), r1 * 0.9, r1 * 0.3, seed + 100 + k, wobble * 0.5, 0)
    return out


def shelter(center, radius=1.2, height=2.1, n=13, seed=3, open_side=0.0):
    rng = random.Random(seed); c = Vector(center); apex = c + Vector((0, 0, height))
    objs = []
    for i in range(n):
        a = open_side + 0.5 + i / n * (2 * math.pi - 1.0)
        base = c + Vector((math.cos(a) * radius * rng.uniform(0.9, 1.1), math.sin(a) * radius * rng.uniform(0.9, 1.1), -0.05))
        top = apex + Vector((rng.gauss(0, 0.08), rng.gauss(0, 0.08), rng.uniform(0.1, 0.45)))
        objs += branch(base, top, rng.uniform(0.028, 0.045), 0.012, seed + i, 0.03, rng.randint(1, 3))
    return objs


def fire(center, scale=1.0):
    c = Vector(center)
    # leños
    for k in range(6):
        a = k / 6 * 2 * math.pi
        p0 = c + Vector((math.cos(a) * 0.35, math.sin(a) * 0.35, 0.02)) * scale
        p1 = c + Vector((math.cos(a) * 0.05, math.sin(a) * 0.05, 0.22)) * scale
        branch(p0, p1, 0.035 * scale, 0.025 * scale, 900 + k, 0.01, 0)
    # piedras
    stones = [o for o in C.append_objects(ph.model("namaqualand_stones_01")) if o.type == "MESH"]
    rng = random.Random(5)
    for k in range(12):
        s = stones[k % len(stones)].copy(); C.link(s); a = k / 12 * 2 * math.pi
        s.location = c + Vector((math.cos(a) * 0.55, math.sin(a) * 0.55, 0.0)) * scale
        sz = 0.18 / max(s.dimensions) * rng.uniform(0.8, 1.3) * scale; s.scale = (sz, sz, sz); s.rotation_euler = (0, 0, rng.uniform(0, 6.3))
    # llama: volumen con emisión de cuerpo negro y ruido ascendente
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.32 * scale, depth=0.9 * scale, location=c + Vector((0, 0, 0.47 * scale)))
    fl = bpy.context.active_object; fl.name = "Flame"
    m = bpy.data.materials.new("flame"); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; N.remove(N["Principled BSDF"])
    pv = N.new("ShaderNodeVolumePrincipled"); tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (3, 3, 1.2); L.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 4.0; nz.inputs["Detail"].default_value = 8; nz.inputs["Distortion"].default_value = 1.5
    L.new(mp.outputs[0], nz.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    hz = N.new("ShaderNodeMath"); hz.operation = "SUBTRACT"; hz.inputs[0].default_value = 1.0; L.new(sep.outputs["Z"], hz.inputs[1])
    rad = N.new("ShaderNodeVectorMath"); rad.operation = "DISTANCE"; rad.inputs[1].default_value = (0.5, 0.5, 0); L.new(tc.outputs["Generated"], rad.inputs[0])
    # núcleo más denso en el centro y abajo
    core = N.new("ShaderNodeMapRange"); core.inputs["From Min"].default_value = 0.45; core.inputs["From Max"].default_value = 0.0
    L.new(rad.outputs["Value"], core.inputs["Value"])
    d1 = N.new("ShaderNodeMath"); d1.operation = "MULTIPLY"; L.new(core.outputs[0], d1.inputs[0]); L.new(hz.outputs[0], d1.inputs[1])
    d2 = N.new("ShaderNodeMath"); d2.operation = "MULTIPLY"; L.new(d1.outputs[0], d2.inputs[0]); L.new(nz.outputs["Fac"], d2.inputs[1])
    thr = N.new("ShaderNodeMapRange"); thr.inputs["From Min"].default_value = 0.06; thr.inputs["From Max"].default_value = 0.5
    L.new(d2.outputs[0], thr.inputs["Value"])
    L.new(thr.outputs[0], pv.inputs["Blackbody Intensity"])
    tmp = N.new("ShaderNodeMapRange"); tmp.inputs["To Min"].default_value = 1100; tmp.inputs["To Max"].default_value = 1900
    L.new(thr.outputs[0], tmp.inputs["Value"]); L.new(tmp.outputs[0], pv.inputs["Temperature"])
    pv.inputs["Density"].default_value = 0.0
    em = N.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = 80.0; L.new(thr.outputs[0], em.inputs[0])
    L.new(em.outputs[0], pv.inputs["Blackbody Intensity"])
    L.new(pv.outputs[0], N["Material Output"].inputs["Volume"]); fl.data.materials.append(m)
    # luz puntual cálida que representa la iluminación del fuego (parpadeo se anima en la versión final)
    lt = C.link(bpy.data.objects.new("FireLight", bpy.data.lights.new("FireLight", "POINT")))
    lt.data.energy = 220 * scale; lt.data.color = (1.0, 0.55, 0.22); lt.data.shadow_soft_size = 0.25; lt.location = c + Vector((0, 0, 0.35 * scale))
    # humo
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.9 * scale, depth=6 * scale, location=c + Vector((0.6, 0.3, 3.6)) * 1)
    sm = bpy.context.active_object; sm.name = "Smoke"; sm.rotation_euler = (0.18, -0.25, 0)
    m2 = bpy.data.materials.new("smoke"); m2.use_nodes = True; N = m2.node_tree.nodes; L = m2.node_tree.links; N.remove(N["Principled BSDF"])
    pv = N.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (0.55, 0.55, 0.56, 1)
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.5; nz.inputs["Detail"].default_value = 6; nz.inputs["Distortion"].default_value = 2
    L.new(tc.outputs["Generated"], nz.inputs["Vector"])
    rad = N.new("ShaderNodeVectorMath"); rad.operation = "DISTANCE"; rad.inputs[1].default_value = (0.5, 0.5, 0); L.new(tc.outputs["Generated"], rad.inputs[0])
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    wid = N.new("ShaderNodeMath"); wid.operation = "MULTIPLY_ADD"; wid.inputs[1].default_value = 0.32; wid.inputs[2].default_value = 0.08
    L.new(sep.outputs["Z"], wid.inputs[0])
    ins = N.new("ShaderNodeMath"); ins.operation = "LESS_THAN"; L.new(rad.outputs["Value"], ins.inputs[0]); L.new(wid.outputs[0], ins.inputs[1])
    fade = N.new("ShaderNodeMath"); fade.operation = "SUBTRACT"; fade.inputs[0].default_value = 1.0; L.new(sep.outputs["Z"], fade.inputs[1])
    a = N.new("ShaderNodeMath"); a.operation = "MULTIPLY"; L.new(ins.outputs[0], a.inputs[0]); L.new(nz.outputs["Fac"], a.inputs[1])
    b = N.new("ShaderNodeMath"); b.operation = "MULTIPLY"; L.new(a.outputs[0], b.inputs[0]); L.new(fade.outputs[0], b.inputs[1])
    th = N.new("ShaderNodeMapRange"); th.inputs["From Min"].default_value = 0.3; th.inputs["From Max"].default_value = 0.7; th.inputs["To Max"].default_value = 0.9
    L.new(b.outputs[0], th.inputs["Value"]); L.new(th.outputs[0], pv.inputs["Density"])
    L.new(pv.outputs[0], N["Material Output"].inputs["Volume"]); sm.data.materials.append(m2)
    return fl, lt, sm


def rustic_clothes(root, seed=0):
    """Reasigna a las prendas MPFB un tejido rústico (arpillera / lana) de color tierra."""
    rng = random.Random(seed)
    tints = [(0.55, 0.45, 0.34), (0.45, 0.38, 0.3), (0.6, 0.52, 0.4), (0.38, 0.34, 0.28), (0.5, 0.42, 0.33)]
    key = f"cloth{seed % 5}"
    if key not in _M:
        tex = ph.texture(rng.choice(["hessian_230", "wool_boucle", "rough_linen"]), maps=("Diffuse", "Rough", "nor_gl"))
        _M[key] = C.pbr_material(key, tex, scale=4.0, tint=tints[seed % 5], rough_mul=1.1)
    for o in root.children_recursive:
        if o.type == "MESH" and any(k in o.name.lower() for k in ("tunic", "rag", "germanic", "dress")):
            o.data.materials.clear(); o.data.materials.append(_M[key])
