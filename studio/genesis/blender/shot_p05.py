"""P05 — La multitud. Amanecer en la llanura del Aurel: diez mil personas dormidas bajo mantas rudimentarias.
Primer término: durmientes 'héroe' a resolución completa (rostro, pelo, párpados cerrados, manta simulada).
Fondo: variantes congeladas instanciadas por Geometry Nodes (LOD), sin cuerpos idénticos contiguos.
Uso: blender -b --python studio/genesis/blender/shot_p05.py -- OUT.png [samples]"""
import sys, math, random
sys.path.insert(0, __file__.rsplit("/studio/", 1)[0])
import bpy
import numpy as np
from mathutils import Vector, Matrix
from studio.genesis.blender import common as C, terrain as T, sleepers as S, scatter, polyhaven as ph

args = [a for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if not a.startswith("--")]
OUT = args[0] if args else "/tmp/P05.png"; SPP = int(args[1]) if len(args) > 1 else 128
NVAR = int(args[2]) if len(args) > 2 else 8
sc = C.reset(); C.use_gpu()
rng = random.Random(5)

# --- variantes congeladas para la multitud (se construyen en el origen y se apartan) ---
variants = []
poses = ["side", "back", "curl", "side", "back", "side", "curl", "back", "side", "back", "curl", "side"]
for k in range(NVAR):
    arm, base, objs = S.make_sleeper(100 + k, poses[k % len(poses)], detail=0)
    fr = S.freeze(objs, f"V{k}")
    for o in objs + [arm]:
        bpy.data.objects.remove(o, do_unlink=True)
    # centrar en el origen (x,y) para instanciar
    ws = [v.co for v in fr.data.vertices]; cx = sum(v.x for v in ws) / len(ws); cy = sum(v.y for v in ws) / len(ws)
    fr.data.transform(Matrix.Translation((-cx, -cy, 0)))
    bpy.context.scene.collection.objects.unlink(fr)
    variants.append(fr)
crowd = scatter.collection_of(variants, "crowd")

# --- terreno y llanura ---
X0 = T.river_x(-1200) - 150; Y0 = -1200          # campamento al oeste del río
ter = T.build_terrain(); T.build_river()
T.add_forest(ter, density=0.03, clear=(X0, Y0 + 150, 260))
z0 = T.height_at(X0, Y0)
# llanura local de alta resolución, ajustada a la altura del valle
bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=320, size=1, location=(0, 0, 0))
mead = bpy.context.active_object; mead.name = "Meadow"
for v in mead.data.vertices:
    v.co.x *= 110; v.co.y *= 300
    wx, wy = X0 + v.co.x, Y0 + 140 + v.co.y
    v.co.x, v.co.y, v.co.z = wx, wy, T.height_at(wx, wy) + 0.25
mead.data.update()
mead.data.materials.append(C.pbr_material("meadow_ground", ph.texture("forrest_ground_01"), scale=0.4, tint=(0.8, 0.85, 0.6)))
grass = [o for o in C.append_objects(ph.model("grass_medium_01")) if o.name.endswith("LOD1") and "geonodes" not in o.name]
scatter.scatter(mead, scatter.collection_of(grass, "grass"), density=45, scale=(0.6, 1.1), seed=3)
# multitud: puntos sobre la llanura con exclusión de primer término y separación mínima
bpy.ops.mesh.primitive_plane_add(size=1); spots = bpy.context.active_object; spots.name = "CrowdSpots"
for v in spots.data.vertices:
    pass
spots.data.clear_geometry() if hasattr(spots.data, "clear_geometry") else None
pts = []; prng = np.random.default_rng(9)
for i in range(9000):
    x = X0 + prng.uniform(-52, 52); y = Y0 + prng.uniform(6, 290)
    pts.append((x, y, T.height_at(x, y) + 0.2))
me = bpy.data.meshes.new("spots"); me.from_pydata(pts, [], []); me.update()
spots.data = me
ng = bpy.data.node_groups.new("crowd_inst", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
N = ng.nodes; L = ng.links; gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
ci = N.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = crowd
ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
inst = N.new("GeometryNodeInstanceOnPoints"); inst.inputs["Pick Instance"].default_value = True
ri = N.new("FunctionNodeRandomValue"); ri.data_type = "INT"; ri.inputs["Max"].default_value = 999
rr = N.new("FunctionNodeRandomValue"); rr.data_type = "FLOAT_VECTOR"; rr.inputs["Min"].default_value = (0, 0, -0.5); rr.inputs["Max"].default_value = (0, 0, 0.5)
rs = N.new("FunctionNodeRandomValue"); rs.data_type = "FLOAT"; rs.inputs["Min"].default_value = 0.92; rs.inputs["Max"].default_value = 1.08
L.new(gi.outputs[0], inst.inputs["Points"]); L.new(ci.outputs[0], inst.inputs["Instance"]); L.new(ri.outputs["Value"], inst.inputs["Instance Index"])
L.new(rr.outputs["Value"], inst.inputs["Rotation"]); L.new(rs.outputs["Value"], inst.inputs["Scale"])
L.new(inst.outputs[0], go.inputs[0])
spots.modifiers.new("crowd", "NODES").node_group = ng

# --- durmientes héroe en primer término ---
heroes = []
for k, (dx, dy, rot, pose) in enumerate([(-0.5, 2.8, 0.15, "side"), (1.4, 4.6, -0.35, "back"), (-1.7, 6.0, 0.5, "side")]):
    arm, base, objs = S.make_sleeper(300 + k, pose, detail=1)
    root = C.link(bpy.data.objects.new(f"Hero{k}", None))
    for o in [arm] + [o for o in objs if o.parent is None and o is not arm]:
        mw = o.matrix_world.copy(); o.parent = root; o.matrix_world = mw
    x, y = X0 + dx, Y0 + dy
    root.location = (x, y, T.height_at(x, y) + 0.25); root.rotation_euler = (0, 0, rot + math.pi / 2)
    heroes.append(base)

# --- luz de amanecer y bruma ---
C.world_sky(sun_elev_deg=3.0, sun_rot_deg=0, strength=0.5, air=1.3, dust=3.0)
C.sun_dir((0.0, -0.995, -0.06), energy=3.0, angle=math.radians(0.6), color=(1.0, 0.66, 0.38))
fog = T.valley_fog(z_top=140, density=0.0035)
cam = C.camera((X0 + 0.6, Y0 - 1.2, z0 + 1.55), (X0 - 0.2, Y0 + 40, z0 + 2.0), lens=30, fstop=4.0, focus_dist=3.6)
cam.data.clip_end = 20000
sc.cycles.volume_step_rate = 3.0
C.preview_scale(); C.render(OUT, SPP)
