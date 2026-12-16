"""Perfil MASTER: adaptador Blender Cycles (bpy) para la comparación experimental con el SDF PBR.

Mismo sujeto, misma cámara y misma resolución que el plano declarativo:
  1. export_frame(spec, t) — en el proceso del estudio: captura poses del mundo (sin GL), malla los activos
     moleculares por marching cubes desde las MISMAS rejillas SDF (procedencia PDB), escribe scene.json + mallas .npz.
  2. render(scene_json) — en un SUBPROCESO con bpy (GPL-3.0, opcional; no se distribuye): construye la escena con
     instancias enlazadas y Principled BSDF desde data/materials/bio_pbr.json y renderiza con Cycles (CPU o GPU).
El subproceso sólo lee el JSON (datos) que se le pasa: no ejecuta código generado.

Simplificaciones declaradas: sin macromoléculas del citosol ni medio participante; la membrana mitocondrial es una
cápsula lisa; las luces se traducen de forma aproximada (sol + cielo uniforme).
"""
from __future__ import annotations

import json
import math
import os
import resource
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


class _Capture:
    """Sustituye al renderizador GL para registrar poses (set_rigid/set_seg) sin contexto gráfico."""

    def __init__(self):
        self.rig, self.seg = {}, {}

    def set_rigid(self, slot, M_local_to_world=None, visible=True):
        self.rig[slot] = (np.asarray(M_local_to_world, float) if M_local_to_world is not None else np.eye(4), bool(visible))

    def set_seg(self, slot, a, ra, b, rb):
        self.seg[slot] = (np.asarray(a, float), float(ra), np.asarray(b, float), float(rb))

    def set_instances(self, *a, **k):
        pass


def _mesh_asset(name, cache):
    """Malla (vértices xyz en nm, caras, etiqueta por cara) del activo molecular, a partir de su rejilla SDF."""
    f = cache / f"{name}.npz"
    if f.exists():
        z = np.load(f); return z["v"], z["f"], z["lab"]
    from skimage.measure import marching_cubes
    from scipy.ndimage import map_coordinates
    from ..molecular.surface import load
    G, lo, hi = load(name)
    d = G[..., 0].astype(np.float32); nz, ny, nx = d.shape
    v, fc, _, _ = marching_cubes(d, 0.0)
    lab_v = map_coordinates(G[..., 1].astype(np.float32), v.T, order=1, mode="nearest")
    sz = np.array([nz, ny, nx], float)
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    zyx = lo[::-1] + (v + 0.5) / sz * (hi[::-1] - lo[::-1])       # centros de texel, como el muestreo del shader
    xyz = zyx[:, ::-1]
    lab_f = (lab_v[fc].mean(1) > 0.5).astype(np.int8)
    cache.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(f, v=xyz.astype(np.float32), f=fc.astype(np.int32), lab=lab_f)
    return xyz, fc, lab_f


def _helix(A, B, pitch, rh, phase, k, ds=0.35):
    a, b = np.asarray(A[:3], float), np.asarray(B[:3], float); L = np.linalg.norm(b - a)
    if L < 1e-3:
        return np.zeros((0, 3))
    ax = (b - a) / L; ref = np.array([0, 1.0, 0]) if abs(ax[1]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(ax, ref); u /= np.linalg.norm(u); v = np.cross(ax, u)
    s = np.linspace(0, L, max(2, int(L / ds)))
    ph = -2 * np.pi * s / pitch + phase + k * np.pi
    return a + np.outer(s, ax) + rh * (np.outer(np.cos(ph), u) + np.outer(np.sin(ph), v))


def export_frame(spec, t, out_dir, x_window=70.0):
    """Escena de un fotograma (tiempo local t del plano) → out_dir/scene.json (+ mallas en caché)."""
    from .. import worlds
    from .shot import camera_at
    from .materials import get as mat
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    cache = Path(os.environ.get("BYSP_CACHE", Path.home() / "bysp_cache")) / "meshes"
    w = worlds.build(spec["world"]["type"], spec["world"].get("params"))
    tw = float(spec.get("t0", 0.0)) + t; st = w.state(tw)
    cap = _Capture(); w.apply(cap, st)
    eye, tgt, fov, roll, up = camera_at(spec, w, st, t)
    from ..molecular.kinesin import SLOTS, SEGS
    objs = []
    # red del microtúbulo: instancias del dímero αβ (misma fórmula que sdMT)
    v, f, lab = _mesh_asset("tubulin_ab_4hna", cache)
    R, rise, per, npf, seam = w.R, w.rise, w.per, w.npf, w.seam
    xc0 = float(eye[0] * 0.5 + tgt[0] * 0.5)
    inst = []
    for k in range(npf):
        kk = (k + seam) % npf; a = 2 * np.pi * k / npf; c, s = math.cos(a), math.sin(a)
        Rot = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
        for n in range(int((xc0 - x_window) // per) - 1, int((xc0 + x_window) // per) + 2):
            xc = n * per + kk * rise
            if not (w.p["mt_x0"] <= xc <= w.p["mt_x1"]):
                continue
            M = np.eye(4); M[:3, :3] = Rot; M[:3, 3] = Rot @ np.array([0, R, 0]) + np.array([xc, 0, 0])
            inst.append(M.round(6).tolist())
    objs.append({"kind": "mesh_instances", "asset": "tubulin_ab_4hna", "mats": ["tubulin_alpha", "tubulin_beta"], "matrices": inst})
    vh, fh, _ = _mesh_asset("kinesin_head_4hna", cache)
    for name in ("head_a", "head_b"):
        M, vis = cap.rig[SLOTS[name]]
        objs.append({"kind": "mesh_instances", "asset": "kinesin_head_4hna", "mats": ["kinesin_motor"], "matrices": [M.round(6).tolist()]})
    for name, m in (("atp", "atp"), ("adp", "adp_pi")):
        M, vis = cap.rig[SLOTS[name]]
        if vis:
            _mesh_asset("atp_pubchem_5957", cache)
            objs.append({"kind": "mesh_instances", "asset": "atp_pubchem_5957", "mats": [m], "matrices": [M.round(6).tolist()]})
    for s0 in ("nl_a0", "nl_a1", "nl_b0", "nl_b1"):
        a, ra, b, rb = cap.seg[SEGS[s0]]
        objs.append({"kind": "tube", "points": [a.tolist(), b.tolist()], "radius": ra, "mat": "kinesin_neck"})
    for s0, m in (("coil0", "kinesin_stalk"), ("coil1", "kinesin_stalk"), ("trak", "trak_adaptor")):
        a, ra, b, ph = cap.seg[SEGS[s0]]
        for k in (0, 1):
            objs.append({"kind": "tube", "points": _helix(a, b, 14.0, 0.48, ph, k).round(4).tolist(), "radius": ra, "mat": m})
    M, _ = cap.rig[SLOTS["cargo"]]
    objs.append({"kind": "capsule", "matrix": M.round(6).tolist(), "half_length": w.p["mito_half_length"], "radius": w.p["mito_radius"],
                 "mat": "mito_outer_membrane"})
    mats = {}
    for o in objs:
        for m in o.get("mats", [o.get("mat")]):
            if m:
                mats[m] = mat(m)
    env = dict(spec.get("env") or {})
    scene = {"camera": {"eye": np.asarray(eye).tolist(), "target": np.asarray(tgt).tolist(), "fov_deg": fov, "up": list(up)},
             "size": spec.get("size", [540, 960]), "objects": objs, "materials": mats, "env": env,
             "mesh_cache": str(cache), "lens": spec.get("lens"), "t": t, "spec_id": spec.get("id")}
    (out / "scene.json").write_text(json.dumps(scene))
    return out / "scene.json"


def render(scene_json, out_png, samples=64, device="CPU", engine="CYCLES", denoise=True, timeout=3600, seed=0):
    """Lanza Blender (bpy) en un subproceso aislado. Devuelve tiempos, RAM pico y estado."""
    t0 = time.time()
    cmd = [sys.executable, "-c", "import sys; sys.path.insert(0, %r); from studio.render.cycles import _bpy_main; "
           "_bpy_main(sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5], sys.argv[6] == '1', int(sys.argv[7]))" % str(ROOT),
           str(scene_json), str(out_png), str(samples), device, engine, "1" if denoise else "0", str(seed)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    rep = {"engine": engine, "device": device, "samples": samples, "denoise": denoise, "wall_s": round(time.time() - t0, 2),
           "returncode": r.returncode, "child_peak_rss_mb": round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024, 1)}
    js = Path(str(out_png) + ".json")
    if js.exists():
        rep.update(json.loads(js.read_text()))
    if r.returncode != 0:
        rep["error"] = (r.stderr or r.stdout)[-1500:]
    return rep


def _bpy_main(scene_json, out_png, samples, device, engine, denoise, seed=0):
    import bpy
    from mathutils import Matrix, Vector
    S = json.loads(Path(scene_json).read_text()); cache = Path(S["mesh_cache"])
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    W, H = S["size"]; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.resolution_percentage = 100
    sc.unit_settings.scale_length = 1e-9
    def lin(hexs):
        h = hexs.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    mats = {}
    for name, m in S["materials"].items():
        mt = bpy.data.materials.new(name); mt.use_nodes = True
        b = mt.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*lin(m["albedo"]), 1)
        b.inputs["Roughness"].default_value = float(m["roughness"])
        if "Specular IOR Level" in b.inputs:
            b.inputs["Specular IOR Level"].default_value = min(1.0, float(m["specular"]))
        if float(m.get("sss", 0)) > 0 and "Subsurface Weight" in b.inputs:
            b.inputs["Subsurface Weight"].default_value = float(m["sss"])
            b.inputs["Subsurface Radius"].default_value = tuple(0.3 * x + 0.05 for x in lin(m.get("sss_color", "#ffffff")))
            b.inputs["Subsurface Scale"].default_value = 0.5
        mats[name] = mt
    meshes = {}
    def mesh(asset, matnames):
        key = (asset, tuple(matnames))
        if key in meshes:
            return meshes[key]
        z = np.load(cache / f"{asset}.npz"); v, f, lab = z["v"], z["f"], z["lab"]
        me = bpy.data.meshes.new(asset)
        me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel())
        me.loops.add(len(f) * 3); me.loops.foreach_set("vertex_index", f.astype(np.int32).ravel())
        me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, len(f) * 3, 3, dtype=np.int32))
        me.polygons.foreach_set("loop_total", np.full(len(f), 3, np.int32))
        for mn in matnames:
            me.materials.append(mats[mn])
        if len(matnames) > 1:
            me.polygons.foreach_set("material_index", lab.astype(np.int32))
        me.update(); me.validate()
        me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
        meshes[key] = me
        return me
    n_inst = 0
    for o in S["objects"]:
        if o["kind"] == "mesh_instances":
            me = mesh(o["asset"], o["mats"])
            for M in o["matrices"]:
                ob = bpy.data.objects.new(o["asset"], me); ob.matrix_world = Matrix(M); sc.collection.objects.link(ob); n_inst += 1
        elif o["kind"] == "tube":
            cu = bpy.data.curves.new("tube", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = o["radius"]; cu.bevel_resolution = 3
            sp = cu.splines.new("POLY"); sp.points.add(len(o["points"]) - 1)
            for i, p in enumerate(o["points"]):
                sp.points[i].co = (*p, 1)
            cu.materials.append(mats[o["mat"]]); ob = bpy.data.objects.new("tube", cu); sc.collection.objects.link(ob)
        elif o["kind"] == "capsule":
            L, r = o["half_length"], o["radius"]
            bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=1.0)
            ob = bpy.context.active_object
            me = ob.data
            for vtx in me.vertices:        # esfera → cápsula: separa hemisferios a ±L
                x, y, z = vtx.co; vtx.co = Vector((x * r + (L if x > 0 else -L), y * r, z * r))
            for pg in me.polygons:
                pg.use_smooth = True
            me.materials.append(mats[o["mat"]]); ob.matrix_world = Matrix(o["matrix"])
    cam = S["camera"]; eye, tgt = Vector(cam["eye"]), Vector(cam["target"])
    cd = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cd); sc.collection.objects.link(co); sc.camera = co
    co.location = eye; d = (tgt - eye).normalized()
    # Orientación con el «up» del plano (las escenas V11 usan +Y arriba; Blender tiene +Z): ejes de cámara explícitos
    upv = Vector(cam.get("up") or [0, 1, 0]).normalized(); r = d.cross(upv)
    if r.length < 1e-6:
        r = d.orthogonal()
    r.normalize(); u = r.cross(d).normalized()
    co.rotation_euler = Matrix((r, u, -d)).transposed().to_euler()
    cd.sensor_fit = "VERTICAL"; cd.angle_y = math.radians(cam["fov_deg"]); cd.clip_start = 0.5; cd.clip_end = 5000
    lens = S.get("lens") or {}
    env = S["env"]
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = float(np.mean(env.get("sun_rgb", [5, 5, 5]))) * 0.9
    sun.color = tuple(np.array(env.get("sun_rgb", [1, 1, 1])) / max(env.get("sun_rgb", [1])))
    so = bpy.data.objects.new("sun", sun); sc.collection.objects.link(so)
    so.rotation_euler = (-Vector(env.get("sun", [-0.3, 0.75, -0.55]))).normalized().to_track_quat("-Z", "Y").to_euler()
    sun.angle = math.radians(6)
    world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
    # Luz ambiente = cielo del SDF (sky_top); lo que ve la cámara = fondo del SDF (bg). Mezcla por «Is Camera Ray».
    nt = world.node_tree; bg = nt.nodes["Background"]; out = nt.nodes["World Output"]
    sky = np.array(env.get("sky_top", [0.16, 0.19, 0.25])); back = np.array(env.get("bg", sky))
    bg.inputs["Color"].default_value = (*sky, 1); bg.inputs["Strength"].default_value = 1.0
    bg2 = nt.nodes.new("ShaderNodeBackground"); bg2.inputs["Color"].default_value = (*back, 1); bg2.inputs["Strength"].default_value = 1.0
    lp = nt.nodes.new("ShaderNodeLightPath"); mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0]); nt.links.new(bg.outputs[0], mix.inputs[1])
    nt.links.new(bg2.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
    sc.render.engine = "BLENDER_EEVEE_NEXT" if engine.upper().startswith("EEVEE") and "BLENDER_EEVEE_NEXT" in \
        [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else \
        ("BLENDER_EEVEE" if engine.upper().startswith("EEVEE") else "CYCLES")
    if sc.render.engine == "CYCLES":
        sc.cycles.device = device; sc.cycles.samples = samples; sc.cycles.use_denoising = denoise
        sc.cycles.seed = seed
    sc.view_settings.view_transform = "AgX" if "AgX" in [x.identifier for x in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    sc.view_settings.exposure = 0.6
    sc.render.image_settings.file_format = "PNG"; sc.render.filepath = str(out_png)
    t_build = time.time() - t0
    t1 = time.time(); bpy.ops.render.render(write_still=True); t_render = time.time() - t1
    Path(str(out_png) + ".json").write_text(json.dumps({
        "build_s": round(t_build, 2), "render_s": round(t_render, 2), "instances": n_inst,
        "triangles_unique": int(sum(len(m.polygons) for m in bpy.data.meshes)),
        "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
        "blender": bpy.app.version_string, "engine_used": sc.render.engine}))
