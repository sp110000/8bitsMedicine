"""P06 — Ama. Primerísimo plano: las manos de Ama, ahuecadas, recogen agua del Aurel por primera vez.
Manos MPFB (subdivisión 2, piel SSS), dedos posados, superficie de río con oleaje, chorro y gotas que caen,
lecho de cantos rodados visible por refracción.
Uso: blender -b --python studio/genesis/blender/shot_p06.py -- OUT.png [samples]"""
import sys, math, random
sys.path.insert(0, __file__.rsplit("/studio/", 1)[0])
import bpy, bmesh
from mathutils import Vector, Matrix
from studio.genesis.blender import common as C, humans as Hm, polyhaven as ph

args = [a for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if not a.startswith("--")]
OUT = args[0] if args else "/tmp/P06.png"; SPP = int(args[1]) if len(args) > 1 else 256
sc = C.reset(); C.use_gpu()
rng = random.Random(4117)

# Ama: zurda, cicatriz en el antebrazo izquierdo (ver CHARACTER_SHEETS); piel de ascendencia mixta
base, info, arm = Hm.make_person(4117, "Ama", female=True, rigged=True, detail=2, hair="short02", skin="middleage_african_female")
cup = {}
for side in ("l", "r"):
    for f, curl in (("index", 22), ("middle", 26), ("ring", 30), ("pinky", 34)):
        for k, c in zip(("01", "02", "03"), (curl, curl * 0.8, curl * 0.6)):
            cup[f"{f}_{k}_{side}"] = [c, 0, 0]
    cup[f"thumb_01_{side}"] = [0, 0, 15 if side == "l" else -15]; cup[f"thumb_02_{side}"] = [10, 0, 0]
cup["spine_02"] = [35, 0, 0]; cup["spine_03"] = [20, 0, 0]; cup["neck_01"] = [10, 0, 0]
Hm.pose(arm, cup)
Hm.ik_arm(arm, "l", (0.065, -0.46, 0.80), pole=(0.6, -0.1, 0.5))
Hm.ik_arm(arm, "r", (-0.065, -0.46, 0.80), pole=(-0.6, -0.1, 0.5))
PALM = sys.argv[sys.argv.index("--palm") + 1] if "--palm" in sys.argv else "TRACK_Z"
Hm.aim_hand(arm, "l", (0.0, -0.72, 0.80), palm_up_to=(0.065, -0.55, 1.5), palm_axis=PALM)
Hm.aim_hand(arm, "r", (0.0, -0.72, 0.80), palm_up_to=(-0.065, -0.55, 1.5), palm_axis=PALM)
hand = arm.matrix_world @ arm.pose.bones["hand_l"].head
hand_r = arm.matrix_world @ arm.pose.bones["hand_r"].head
fing = [arm.matrix_world @ arm.pose.bones[f"middle_02_{sd}"].head for sd in ("l", "r")]
mid = (fing[0] + fing[1]) / 2
print("HANDS", hand, hand_r, "FING", fing)
# el agua a la altura de las yemas
WZ = mid.z - 0.02

# --- río ---
bpy.ops.mesh.primitive_grid_add(x_subdivisions=400, y_subdivisions=400, size=4, location=(mid.x, mid.y + 0.6, WZ))
water = bpy.context.active_object; water.name = "Water"
oc = water.modifiers.new("ocean", "OCEAN"); oc.geometry_mode = "DISPLACE"; oc.spatial_size = 4; oc.resolution = 14
oc.wave_scale = 0.012; oc.choppiness = 0.9; oc.wind_velocity = 3.0; oc.wave_alignment = 0.6; oc.random_seed = 7; oc.time = 3.0
# anillos de perturbación donde los dedos rompen la superficie
ng = bpy.data.node_groups.new("ripples", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
N = ng.nodes; L = ng.links; gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
pos = N.new("GeometryNodeInputPosition"); sp = N.new("GeometryNodeSetPosition")
acc = None
for c in (hand, hand_r, mid):
    d = N.new("ShaderNodeVectorMath"); d.operation = "DISTANCE"; d.inputs[1].default_value = (c.x, c.y, WZ); L.new(pos.outputs[0], d.inputs[0])
    w = N.new("ShaderNodeMath"); w.operation = "MULTIPLY"; w.inputs[1].default_value = 90.0; L.new(d.outputs["Value"], w.inputs[0])
    sn = N.new("ShaderNodeMath"); sn.operation = "SINE"; L.new(w.outputs[0], sn.inputs[0])
    ex = N.new("ShaderNodeMath"); ex.operation = "MULTIPLY"; ex.inputs[1].default_value = -9.0; L.new(d.outputs["Value"], ex.inputs[0])
    e2 = N.new("ShaderNodeMath"); e2.operation = "EXPONENT"; L.new(ex.outputs[0], e2.inputs[0])
    a = N.new("ShaderNodeMath"); a.operation = "MULTIPLY"; L.new(sn.outputs[0], a.inputs[0]); L.new(e2.outputs[0], a.inputs[1])
    acc = a if acc is None else (lambda x, y: (lambda m: (L.new(x.outputs[0], m.inputs[0]), L.new(y.outputs[0], m.inputs[1]), m)[2])(N.new("ShaderNodeMath")))(acc, a)
amp = N.new("ShaderNodeMath"); amp.operation = "MULTIPLY"; amp.inputs[1].default_value = 0.0035; L.new(acc.outputs[0], amp.inputs[0])
cv = N.new("ShaderNodeCombineXYZ"); L.new(amp.outputs[0], cv.inputs["Z"])
L.new(gi.outputs[0], sp.inputs["Geometry"]); L.new(cv.outputs[0], sp.inputs["Offset"]); L.new(sp.outputs[0], go.inputs[0])
water.modifiers.new("rip", "NODES").node_group = ng
bpy.ops.object.shade_smooth()
wm, wN, wL, wP = C.node_mat("river_close")
wP.inputs["Base Color"].default_value = (0.8, 0.9, 0.88, 1); wP.inputs["Roughness"].default_value = 0.0
wP.inputs["Transmission Weight"].default_value = 1.0; wP.inputs["IOR"].default_value = 1.333
water.data.materials.append(wm)
# volumen del agua (absorción verdosa)
bpy.ops.mesh.primitive_cube_add(size=1, location=(mid.x, mid.y + 0.6, WZ - 0.11)); vol = bpy.context.active_object
vol.scale = (4, 4, 0.2)
vm = bpy.data.materials.new("river_vol"); vm.use_nodes = True; vN = vm.node_tree.nodes; vN.remove(vN["Principled BSDF"])
va = vN.new("ShaderNodeVolumeAbsorption"); va.inputs["Color"].default_value = (0.55, 0.75, 0.62, 1); va.inputs["Density"].default_value = 6.0
vm.node_tree.links.new(va.outputs[0], vN["Material Output"].inputs["Volume"]); vol.data.materials.append(vm)
# lecho de cantos rodados
bpy.ops.mesh.primitive_plane_add(size=4, location=(mid.x, mid.y + 0.6, WZ - 0.2)); bed = bpy.context.active_object
bs = bed.modifiers.new("s", "SUBSURF"); bs.subdivision_type = "SIMPLE"; bs.levels = 6; bs.render_levels = 7
bed.data.materials.append(C.pbr_material("riverbed", ph.texture("river_small_rocks"), scale=3.0, disp=0.04, tint=(0.7, 0.75, 0.65)))
# rocas emergentes al fondo
rocks = [o for o in C.append_objects(ph.model("rock_moss_set_01")) if o.type == "MESH"]
for k, r in enumerate(rocks[:4]):
    C.link(r); r.location = (mid.x + rng.uniform(-0.8, 0.8), mid.y + 0.9 + k * 0.35, WZ - 0.06); r.scale = (0.6,) * 3
    r.rotation_euler = (0, 0, rng.uniform(0, 6.28))

# --- chorro que cae entre los dedos y gotas ---
wd, dN, dL, dP = C.node_mat("drop"); dP.inputs["Transmission Weight"].default_value = 1.0; dP.inputs["Roughness"].default_value = 0.0; dP.inputs["IOR"].default_value = 1.333
pts = [mid + Vector((0.005 * math.sin(k), 0.0, -0.012 * k)) for k in range(0, 7)]
for k in range(len(pts) - 1):
    a, b = pts[k], pts[k + 1]
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.0042 * (1 - k * 0.1), depth=(b - a).length, location=(a + b) / 2)
    s = bpy.context.active_object; s.data.materials.append(wd); bpy.ops.object.shade_smooth()
for i in range(70):
    o = mid + Vector((rng.gauss(0, 0.03), rng.gauss(0, 0.02), -rng.uniform(0.0, abs(mid.z - WZ))))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=rng.uniform(0.0008, 0.0025), segments=16, ring_count=8, location=o)
    d = bpy.context.active_object; d.scale = (1, 1, rng.uniform(1.0, 1.6)); d.data.materials.append(wd); bpy.ops.object.shade_smooth()

# --- luz ---
C.world_hdri(ph.hdri("kloofendal_overcast_puresky"), strength=0.9, rot_deg=110)
C.sun_dir((-0.4, 0.75, -0.5), energy=2.4, angle=math.radians(3), color=(1.0, 0.86, 0.7))
cam = C.camera(tuple(mid + Vector((0.30, -0.12, 0.30))), tuple(mid + Vector((0.05, 0.02, -0.03))), lens=42, fstop=3.5, focus_dist=0.43)
sc.cycles.max_bounces = 16; sc.cycles.transmission_bounces = 12; sc.cycles.transparent_max_bounces = 12
C.preview_scale(); C.render(OUT, SPP)
