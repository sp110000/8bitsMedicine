"""P07 — La primera supervivencia. Mañana en la llanura del Aurel: una mujer coloca una rama en el refugio,
un hombre en cuclillas aviva el fuego con una vara, una mujer sentada sostiene ramas secas, al fondo alguien
trae leña. Humo volumétrico, valle y bruma.
Uso: blender -b --python studio/genesis/blender/shot_p07.py -- OUT.png [samples]"""
import sys, math, random
sys.path.insert(0, __file__.rsplit("/studio/", 1)[0])
import bpy
from mathutils import Vector, Matrix
from studio.genesis.blender import common as C, terrain as T, humans as Hm, camp, scatter, polyhaven as ph

args = [a for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if not a.startswith("--")]
OUT = args[0] if args else "/tmp/P07.png"; SPP = int(args[1]) if len(args) > 1 else 128
sc = C.reset(); C.use_gpu()
X0 = T.river_x(-1200) - 150; Y0 = -1200 + 320       # en el borde norte del campo de P05
Z = lambda x, y: T.height_at(x, y)
ter = T.build_terrain(); T.build_river(); T.add_forest(ter, density=0.03, clear=(X0, Y0 - 170, 260))
# suelo local
bpy.ops.mesh.primitive_grid_add(x_subdivisions=120, y_subdivisions=120, size=1); g = bpy.context.active_object
for v in g.data.vertices:
    v.co.x = X0 + v.co.x * 60; v.co.y = Y0 + v.co.y * 60; v.co.z = Z(v.co.x, v.co.y) + 0.22
g.data.update(); g.data.materials.append(C.pbr_material("camp_ground", ph.texture("forrest_ground_01"), scale=0.8, tint=(0.85, 0.85, 0.7)))
grass = [o for o in C.append_objects(ph.model("grass_medium_01")) if o.name.endswith("LOD1") and "geonodes" not in o.name]
scatter.scatter(g, scatter.collection_of(grass, "grass"), density=30, scale=(0.7, 1.2), seed=11)
gz = Z(X0, Y0) + 0.22

def place(arm, base, x, y, rot):
    arm.matrix_world = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rot, 4, "Z")
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); ev = base.evaluated_get(dg)
    zmin = min((ev.matrix_world @ v.co).z for v in ev.data.vertices)
    arm.location.z += gz - zmin
    bpy.context.view_layer.update()

shel_c = Vector((X0 - 1.4, Y0 + 2.6, gz)); fire_c = Vector((X0 + 0.3, Y0 + 1.2, gz))
camp.shelter(shel_c, radius=1.15, height=2.0, n=12, seed=7, open_side=-1.2)
camp.fire(fire_c, 1.0)

people = []
# 1) mujer de pie colocando una rama en lo alto del refugio
b1, _, a1 = Hm.make_person(501, "Builder", female=True, rigged=True, clothes=["mycenaean_tunic"], hair="braid01")
place(a1, b1, X0 - 0.55, Y0 + 2.2, math.radians(140))
held = camp.branch(shel_c + Vector((0.55, -0.35, 1.55)), shel_c + Vector((-0.1, 0.15, 2.25)), 0.03, 0.012, 77, 0.02, 2)
Hm.ik_arm(a1, "l", tuple(shel_c + Vector((0.45, -0.28, 1.62))), pole=tuple(shel_c + Vector((1.5, -1.0, 0.8))))
Hm.ik_arm(a1, "r", tuple(shel_c + Vector((0.3, -0.12, 1.8))), pole=tuple(shel_c + Vector((0.5, -1.5, 1.0))))
Hm.pose(a1, {"spine_02": [-8, 0, 0], "neck_01": [-20, 0, 0]})
people.append(a1)
# 2) hombre en cuclillas avivando el fuego
b2, _, a2 = Hm.make_person(502, "Kindler", female=False, rigged=True, clothes=["tunicviking/tunicviking.mhclo"])
Hm.pose(a2, {"thigh_l": [-115, 0, 8], "calf_l": [135, 0, 0], "thigh_r": [-100, 0, -8], "calf_r": [125, 0, 0],
             "foot_l": [-30, 0, 0], "foot_r": [-30, 0, 0], "spine_01": [20, 0, 0], "spine_02": [20, 0, 0], "neck_01": [10, 0, 0]})
place(a2, b2, fire_c.x + 0.95, fire_c.y - 0.55, math.radians(-120))
stick = camp.branch(fire_c + Vector((0.75, -0.42, 0.55)), fire_c + Vector((0.12, -0.05, 0.12)), 0.012, 0.008, 88, 0.01, 0)
Hm.ik_arm(a2, "r", tuple(fire_c + Vector((0.68, -0.38, 0.55))), pole=tuple(fire_c + Vector((1.5, -1.5, 0.2))))
Hm.ik_arm(a2, "l", tuple(fire_c + Vector((0.78, -0.18, 0.62))), pole=tuple(fire_c + Vector((1.6, 0.5, 0.3))))
people.append(a2)
# 3) mujer sentada con ramas secas en el regazo, mirando el fuego
b3, _, a3 = Hm.make_person(503, "Sitter", female=True, rigged=True, clothes=["jesus_rag", "mycenaean_tunic"], hair="long01")
Hm.pose(a3, {"thigh_l": [-90, 0, 20], "calf_l": [110, 0, 0], "thigh_r": [-85, 0, -20], "calf_r": [100, 0, 0], "spine_02": [15, 0, 0]})
place(a3, b3, fire_c.x - 0.9, fire_c.y - 0.75, math.radians(-50))
Hm.ik_arm(a3, "l", tuple(fire_c + Vector((-0.55, -0.6, gz * 0 + 0.48))), pole=tuple(fire_c + Vector((-1.5, -0.5, 0.0))))
Hm.ik_arm(a3, "r", tuple(fire_c + Vector((-0.6, -0.4, 0.5))), pole=tuple(fire_c + Vector((-1.2, 0.5, 0.0))))
people.append(a3)
# 4) al fondo, alguien trae leña
b4, _, a4 = Hm.make_person(504, "Carrier", female=False, rigged=True, clothes=["tunicviking/tunicviking.mhclo"])
Hm.pose(a4, {"thigh_l": [-25, 0, 0], "calf_l": [20, 0, 0], "thigh_r": [12, 0, 0], "calf_r": [25, 0, 0], "spine_02": [10, 0, 0],
             "upperarm_l": [60, 0, 30], "lowerarm_l": [0, 0, -60], "upperarm_r": [60, 0, -30], "lowerarm_r": [0, 0, 60]})
place(a4, b4, X0 + 2.8, Y0 + 7.5, math.radians(200))
for k in range(4):
    camp.branch(Vector((X0 + 2.55, Y0 + 7.15 + k * 0.03, gz + 1.15)), Vector((X0 + 3.1, Y0 + 7.0 + k * 0.05, gz + 1.25)), 0.02, 0.01, 60 + k, 0.02, 1)
people.append(a4)
for k, p in enumerate(people):
    camp.rustic_clothes(p, k)

C.world_sky(sun_elev_deg=9, sun_rot_deg=-35, strength=0.45, air=1.2, dust=2.0)
C.sun_dir((0.5, 0.8, -0.2), energy=3.2, angle=math.radians(0.6), color=(1.0, 0.8, 0.6))
T.valley_fog(z_top=160, density=0.0025)
cam = C.camera((X0 + 1.9, Y0 - 3.4, gz + 1.45), (X0 - 0.4, Y0 + 2.0, gz + 0.95), lens=30, fstop=4.0, focus_dist=4.6)
cam.data.clip_end = 20000
sc.cycles.volume_step_rate = 2.0
C.preview_scale(); C.render(OUT, SPP)
