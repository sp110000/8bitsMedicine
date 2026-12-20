"""P08B — El laboratorio. Visión anticipada: un laboratorio autónomo trabaja solo; un brazo robótico pipetea
sobre placas de 96 pocillos junto a un microscopio. Iluminación de techo controlada, sin neón ni hologramas.
Uso: blender -b --python studio/genesis/blender/shot_p08b.py -- OUT.png [samples]"""
import sys, math, random
sys.path.insert(0, __file__.rsplit("/studio/", 1)[0])
import bpy
from mathutils import Vector
from studio.genesis.blender import common as C, lab, polyhaven as ph

args = [a for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if not a.startswith("--")]
OUT = args[0] if args else "/tmp/P08B.png"; SPP = int(args[1]) if len(args) > 1 else 256
sc = C.reset(); C.use_gpu(); rng = random.Random(8)
M = lab.mats()
# sala
bpy.ops.mesh.primitive_plane_add(size=12); fl = bpy.context.active_object; fl.data.materials.append(M["floor"])
for (loc, rot) in (((0, 3.0, 1.6), (math.pi / 2, 0, 0)), ((-3.0, 0, 1.6), (math.pi / 2, 0, math.pi / 2))):
    bpy.ops.mesh.primitive_plane_add(size=6, location=loc, rotation=rot); w = bpy.context.active_object
    wm, N, L, P = C.node_mat("wall"); P.inputs["Base Color"].default_value = (0.18, 0.19, 0.2, 1); P.inputs["Roughness"].default_value = 0.6
    w.data.materials.append(wm)
# mesa de acero
lab._box((1.8, 0.85, 0.04), (0, 0.3, 0.9), mat="steel_table", bevel=0.004)
for x in (-0.85, 0.85):
    for y in (-0.05, 0.65):
        lab._box((0.04, 0.04, 0.9), (x, y, 0.45), mat="alu")
# brazo, microscopio, placas, viales
arm, tool = lab.robot_arm((-0.3, 0.6, 0.92), j=(-0.55, -0.2, 1.95, 0.0, 1.35, 0.3))
mic = lab.microscope((0.55, 0.55, 0.92))
for k, liq in enumerate(["liquid_amber", "liquid_blue", "liquid_amber"]):
    lab.well_plate((-0.05 + k * 0.16, 0.18, 0.935), liq, rng=rng)
for k in range(10):
    lab._cyl(0.011, 0.075, (-0.75 + k * 0.03, 0.1, 0.96), mat="glass", v=32, bevel=0.001)
    lab._cyl(0.0105, 0.03 * rng.uniform(0.5, 1.4), (-0.75 + k * 0.03, 0.1, 0.94), mat=rng.choice(["liquid_amber", "liquid_blue"]), v=32, bevel=0.0005)
lab._box((0.18, 0.12, 0.02), (-0.6, 0.1, 0.93), mat="robot_dark")
# instrumento de fondo (lector de placas) con pantalla apagada/tenue: sin hologramas
lab._box((0.45, 0.4, 0.3), (-0.6, 0.65, 1.07), mat="robot_white")
lab._box((0.25, 0.01, 0.16), (-0.6, 0.445, 1.12), mat="robot_dark")
# iluminación: paneles de techo (área) + luz de rebote, exposición controlada
for x in (-0.8, 0.8):
    L = C.link(bpy.data.objects.new("Panel", bpy.data.lights.new("Panel", "AREA"))); L.data.shape = "RECTANGLE"; L.data.size = 1.2; L.data.size_y = 0.3
    L.data.energy = 140; L.data.color = (0.96, 0.98, 1.0); L.location = (x, 0.4, 2.6)
L = C.link(bpy.data.objects.new("Key", bpy.data.lights.new("Key", "AREA"))); L.data.size = 0.8; L.data.energy = 30; L.data.color = (1.0, 0.95, 0.88)
L.location = (1.2, -0.8, 1.6); L.rotation_euler = (Vector((0, 0.4, 1.0)) - L.location).to_track_quat("-Z", "Y").to_euler()
C.world_color((0.02, 0.022, 0.025), 1.0)
C.camera((0.25, -0.75, 1.32), (0.05, 0.35, 0.98), lens=30, fstop=2.8, focus_dist=0.95)
sc.view_settings.look = "AgX - Base Contrast"
C.preview_scale(); C.render(OUT, SPP)
