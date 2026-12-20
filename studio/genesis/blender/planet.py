"""Thalassa en Blender: superficie procedural (continentes, océano con reflejo especular, hielo),
nubes volumétricas, atmósfera por dispersión volumétrica y luces nocturnas opcionales."""
from __future__ import annotations
import math
import bpy
from .common import link, node_mat

R = 10.0  # radio del planeta (unidades de escena); 1 u = 637 km


def _n(N, t, **kw):
    n = N.new(t)
    for k, v in kw.items():
        if k in n.inputs.keys():
            n.inputs[k].default_value = v
        else:
            setattr(n, k, v)
    return n


def _ramp(N, stops):
    r = N.new("ShaderNodeValToRGB"); el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1)
    el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p, c in stops[1:-1]:
        e = el.new(p); e.color = (*c, 1)
    return r


def surface_material(city_lights=0.0, seed=3.7):
    m, N, Lk, P = node_mat("Thalassa_surface")
    tc = N.new("ShaderNodeTexCoord")
    off = _n(N, "ShaderNodeVectorMath", operation="ADD"); off.inputs[1].default_value = (seed, seed * 0.37, -seed * 0.61)
    Lk.new(tc.outputs["Object"], off.inputs[0])
    # continentes: ruido fractal con dominio deformado
    warp = _n(N, "ShaderNodeTexNoise", Scale=0.11, Detail=4.0, Roughness=0.5)
    Lk.new(off.outputs[0], warp.inputs["Vector"])
    mix = _n(N, "ShaderNodeMix", data_type="VECTOR"); mix.inputs[0].default_value = 0.45
    Lk.new(off.outputs[0], mix.inputs[4]); Lk.new(warp.outputs["Color"], mix.inputs[5])
    cont = _n(N, "ShaderNodeTexNoise", Scale=0.16, Detail=15.0, Roughness=0.62, Lacunarity=2.1)
    Lk.new(mix.outputs[1], cont.inputs["Vector"])
    land = _ramp(N, [(0.535, (0, 0, 0)), (0.545, (1, 1, 1))]); Lk.new(cont.outputs["Fac"], land.inputs[0])
    coast = _ramp(N, [(0.515, (0, 0, 0)), (0.545, (1, 1, 1))]); Lk.new(cont.outputs["Fac"], coast.inputs[0])
    # océano: profundo -> plataforma
    ocean = N.new("ShaderNodeMix"); ocean.data_type = "RGBA"
    ocean.inputs[6].default_value = (0.004, 0.018, 0.055, 1); ocean.inputs[7].default_value = (0.012, 0.05, 0.09, 1)
    Lk.new(coast.outputs[0], ocean.inputs[0])
    # biomas por latitud y ruido
    sep = N.new("ShaderNodeSeparateXYZ"); Lk.new(tc.outputs["Object"], sep.inputs[0])
    lat = _n(N, "ShaderNodeMath", operation="ABSOLUTE"); Lk.new(sep.outputs["Z"], lat.inputs[0])
    latn = _n(N, "ShaderNodeMath", operation="DIVIDE"); latn.inputs[1].default_value = R; Lk.new(lat.outputs[0], latn.inputs[0])
    bio = _n(N, "ShaderNodeTexNoise", Scale=0.5, Detail=10.0, Roughness=0.6); Lk.new(off.outputs[0], bio.inputs["Vector"])
    biom = _n(N, "ShaderNodeMath", operation="ADD"); Lk.new(bio.outputs["Fac"], biom.inputs[0]); Lk.new(latn.outputs[0], biom.inputs[1])
    biocol = _ramp(N, [(0.35, (0.2, 0.13, 0.05)), (0.5, (0.03, 0.075, 0.012)), (0.75, (0.02, 0.05, 0.015)),
                       (0.95, (0.12, 0.11, 0.09)), (1.1, (0.3, 0.3, 0.3))])
    bm = _n(N, "ShaderNodeMath", operation="MULTIPLY"); bm.inputs[1].default_value = 0.75; Lk.new(biom.outputs[0], bm.inputs[0])
    Lk.new(bm.outputs[0], biocol.inputs[0])
    mount = _n(N, "ShaderNodeTexNoise", Scale=2.2, Detail=15.0, Roughness=0.7); Lk.new(off.outputs[0], mount.inputs["Vector"])
    mcol = N.new("ShaderNodeMix"); mcol.data_type = "RGBA"; mcol.blend_type = "MIX"
    mr = _ramp(N, [(0.55, (0, 0, 0)), (0.75, (1, 1, 1))]); Lk.new(mount.outputs["Fac"], mr.inputs[0])
    Lk.new(mr.outputs[0], mcol.inputs[0]); Lk.new(biocol.outputs[0], mcol.inputs[6]); mcol.inputs[7].default_value = (0.11, 0.095, 0.08, 1)
    # hielo polar
    ice = _ramp(N, [(0.82, (0, 0, 0)), (0.88, (1, 1, 1))])
    icen = _n(N, "ShaderNodeMath", operation="ADD"); Lk.new(latn.outputs[0], icen.inputs[0])
    icew = _n(N, "ShaderNodeMath", operation="MULTIPLY"); icew.inputs[1].default_value = 0.08; Lk.new(bio.outputs["Fac"], icew.inputs[0])
    Lk.new(icew.outputs[0], icen.inputs[1]); Lk.new(icen.outputs[0], ice.inputs[0])
    landc = N.new("ShaderNodeMix"); landc.data_type = "RGBA"
    Lk.new(ice.outputs[0], landc.inputs[0]); Lk.new(mcol.outputs[2], landc.inputs[6]); landc.inputs[7].default_value = (0.8, 0.82, 0.85, 1)
    col = N.new("ShaderNodeMix"); col.data_type = "RGBA"
    Lk.new(land.outputs[0], col.inputs[0]); Lk.new(ocean.outputs[2], col.inputs[6]); Lk.new(landc.outputs[2], col.inputs[7])
    Lk.new(col.outputs[2], P.inputs["Base Color"])
    rough = _n(N, "ShaderNodeMapRange"); rough.inputs["To Min"].default_value = 0.16; rough.inputs["To Max"].default_value = 0.92
    Lk.new(land.outputs[0], rough.inputs["Value"]); Lk.new(rough.outputs[0], P.inputs["Roughness"])
    bump = _n(N, "ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35; bump.inputs["Distance"].default_value = 0.02
    bh = _n(N, "ShaderNodeMath", operation="MULTIPLY"); Lk.new(mount.outputs["Fac"], bh.inputs[0]); Lk.new(land.outputs[0], bh.inputs[1])
    Lk.new(bh.outputs[0], bump.inputs["Height"]); Lk.new(bump.outputs[0], P.inputs["Normal"])
    P.inputs["Specular IOR Level"].default_value = 0.5
    if city_lights > 0:
        # luces: núcleos urbanos en costas y ríos (Voronoi), solo en tierra; se ven únicamente en el lado nocturno
        vor = _n(N, "ShaderNodeTexVoronoi", Scale=9.0); Lk.new(off.outputs[0], vor.inputs["Vector"])
        vr = _ramp(N, [(0.0, (1, 1, 1)), (0.09, (0, 0, 0))]); Lk.new(vor.outputs["Distance"], vr.inputs[0])
        net = _n(N, "ShaderNodeTexNoise", Scale=14.0, Detail=12.0, Roughness=0.75); Lk.new(off.outputs[0], net.inputs["Vector"])
        nr = _ramp(N, [(0.58, (0, 0, 0)), (0.72, (1, 1, 1))]); Lk.new(net.outputs["Fac"], nr.inputs[0])
        cs = _ramp(N, [(0.535, (0, 0, 0)), (0.545, (1, 1, 1)), (0.6, (0.15, 0.15, 0.15))]); Lk.new(cont.outputs["Fac"], cs.inputs[0])
        a = _n(N, "ShaderNodeMath", operation="ADD"); Lk.new(vr.outputs[0], a.inputs[0]); Lk.new(nr.outputs[0], a.inputs[1])
        b = _n(N, "ShaderNodeMath", operation="MULTIPLY"); Lk.new(a.outputs[0], b.inputs[0]); Lk.new(cs.outputs[0], b.inputs[1])
        nolce = _n(N, "ShaderNodeMath", operation="MULTIPLY"); nolce.inputs[1].default_value = 1.0
        ic = _n(N, "ShaderNodeMath", operation="SUBTRACT"); ic.inputs[0].default_value = 1.0; Lk.new(ice.outputs[0], ic.inputs[1])
        Lk.new(b.outputs[0], nolce.inputs[0]); Lk.new(ic.outputs[0], nolce.inputs[1])
        P.inputs["Emission Color"].default_value = (1.0, 0.62, 0.28, 1)
        em = _n(N, "ShaderNodeMath", operation="MULTIPLY"); em.inputs[1].default_value = city_lights
        Lk.new(nolce.outputs[0], em.inputs[0]); Lk.new(em.outputs[0], P.inputs["Emission Strength"])
    return m


def cloud_material(coverage=0.5, density=40.0, seed=1.3):
    m = bpy.data.materials.new("Thalassa_clouds"); m.use_nodes = True
    N = m.node_tree.nodes; Lk = m.node_tree.links; N.remove(N["Principled BSDF"])
    out = N["Material Output"]; pv = N.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (1, 1, 1, 1); pv.inputs["Anisotropy"].default_value = 0.35
    tc = N.new("ShaderNodeTexCoord")
    # cáscara: densidad sólo entre R+0.02 y R+0.09, con perfil
    ln = _n(N, "ShaderNodeVectorMath", operation="LENGTH"); Lk.new(tc.outputs["Object"], ln.inputs[0])
    shell = _n(N, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP") if False else N.new("ShaderNodeFloatCurve")
    c = shell.mapping.curves[0]; c.points[0].location = (0, 0); c.points[1].location = (1, 0)
    for x, y in [(0.2, 0.0), (0.35, 1.0), (0.6, 0.7), (0.85, 0.0)]: c.points.new(x, y)
    shell.mapping.update()
    rr = _n(N, "ShaderNodeMapRange"); rr.inputs["From Min"].default_value = R + 0.01; rr.inputs["From Max"].default_value = R + 0.11
    Lk.new(ln.outputs["Value"], rr.inputs["Value"]); Lk.new(rr.outputs[0], shell.inputs["Value"])
    off = _n(N, "ShaderNodeVectorMath", operation="ADD"); off.inputs[1].default_value = (seed, -seed, seed * 2)
    Lk.new(tc.outputs["Object"], off.inputs[0])
    warp = _n(N, "ShaderNodeTexNoise", Scale=0.35, Detail=3.0); Lk.new(off.outputs[0], warp.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "VECTOR"; mx.inputs[0].default_value = 0.6
    Lk.new(off.outputs[0], mx.inputs[4]); Lk.new(warp.outputs["Color"], mx.inputs[5])
    big = _n(N, "ShaderNodeTexNoise", Scale=0.55, Detail=8.0, Roughness=0.6); Lk.new(mx.outputs[1], big.inputs["Vector"])
    fine = _n(N, "ShaderNodeTexNoise", Scale=6.0, Detail=10.0, Roughness=0.65); Lk.new(mx.outputs[1], fine.inputs["Vector"])
    comb = _n(N, "ShaderNodeMix"); comb.data_type = "FLOAT"; comb.inputs[0].default_value = 0.35
    Lk.new(big.outputs["Fac"], comb.inputs[2]); Lk.new(fine.outputs["Fac"], comb.inputs[3])
    thr = _n(N, "ShaderNodeMapRange"); thr.inputs["From Min"].default_value = 1.0 - coverage; thr.inputs["From Max"].default_value = 1.0 - coverage + 0.12
    Lk.new(comb.outputs[0], thr.inputs["Value"])
    d = _n(N, "ShaderNodeMath", operation="MULTIPLY"); Lk.new(thr.outputs[0], d.inputs[0]); Lk.new(shell.outputs[0], d.inputs[1])
    d2 = _n(N, "ShaderNodeMath", operation="MULTIPLY"); d2.inputs[1].default_value = density; Lk.new(d.outputs[0], d2.inputs[0])
    Lk.new(d2.outputs[0], pv.inputs["Density"]); Lk.new(pv.outputs[0], out.inputs["Volume"])
    return m


def atmosphere_material(density=0.035, scale_h=0.07, height=0.35):
    """Dispersión con coeficientes por canal ∝ λ^-4 (Rayleigh) y decaimiento exponencial con la altura."""
    m = bpy.data.materials.new("Thalassa_atmo"); m.use_nodes = True
    N = m.node_tree.nodes; Lk = m.node_tree.links; N.remove(N["Principled BSDF"])
    out = N["Material Output"]; tc = N.new("ShaderNodeTexCoord")
    ln = _n(N, "ShaderNodeVectorMath", operation="LENGTH"); Lk.new(tc.outputs["Object"], ln.inputs[0])
    h = _n(N, "ShaderNodeMath", operation="SUBTRACT"); h.inputs[1].default_value = R; Lk.new(ln.outputs["Value"], h.inputs[0])
    e = _n(N, "ShaderNodeMath", operation="DIVIDE"); e.inputs[1].default_value = -scale_h; Lk.new(h.outputs[0], e.inputs[0])
    ex = _n(N, "ShaderNodeMath", operation="EXPONENT"); Lk.new(e.outputs[0], ex.inputs[0])
    d = _n(N, "ShaderNodeMath", operation="MULTIPLY"); d.inputs[1].default_value = density; Lk.new(ex.outputs[0], d.inputs[0])
    # tres dispersores (R,G,B) con densidades relativas (680/λ)^4
    add = None
    for col, k in [((1, 0, 0), 1.0), ((0, 1, 0), 2.03), ((0, 0, 1), 4.3)]:
        vs = N.new("ShaderNodeVolumeScatter"); vs.inputs["Color"].default_value = (*col, 1); vs.inputs["Anisotropy"].default_value = 0.0
        kk = _n(N, "ShaderNodeMath", operation="MULTIPLY"); kk.inputs[1].default_value = k * 3; Lk.new(d.outputs[0], kk.inputs[0])
        Lk.new(kk.outputs[0], vs.inputs["Density"])
        if add is None: add = vs
        else:
            a = N.new("ShaderNodeAddShader"); Lk.new(add.outputs[0], a.inputs[0]); Lk.new(vs.outputs[0], a.inputs[1]); add = a
    Lk.new(add.outputs[0], out.inputs["Volume"])
    return m


def build(city_lights=0.0, clouds=True, coverage=0.5, segments=256, seed=3.7):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=segments // 2, radius=R)
    pl = bpy.context.active_object; pl.name = "Thalassa"; bpy.ops.object.shade_smooth()
    pl.data.materials.append(surface_material(city_lights, seed))
    objs = [pl]
    if clouds:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=R + 0.115); c = bpy.context.active_object; c.name = "Clouds"
        c.data.materials.append(cloud_material(coverage)); objs.append(c)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=R + 0.35); a = bpy.context.active_object; a.name = "Atmosphere"
    a.data.materials.append(atmosphere_material()); objs.append(a)
    return objs
