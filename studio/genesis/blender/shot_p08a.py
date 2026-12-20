"""P08A — La máquina. Macro de un computador mecánico de latón y acero: tren de engranajes engranado con
relaciones exactas y registro de cifras; profundidad de campo macro, luz de taller cálida.
Uso: blender -b --python studio/genesis/blender/shot_p08a.py -- OUT.png [samples]"""
import sys, math
sys.path.insert(0, __file__.rsplit("/studio/", 1)[0])
import bpy
from mathutils import Vector
from studio.genesis.blender import common as C, machine as M, polyhaven as ph

args = [a for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if not a.startswith("--")]
OUT = args[0] if args else "/tmp/P08A.png"; SPP = int(args[1]) if len(args) > 1 else 256
sc = C.reset(); C.use_gpu()
objs, centers = M.build(time=1.7)
C.world_hdri(ph.hdri("kloofendal_overcast_puresky"), strength=0.12)
for loc, en, col, sz in (((0.9, -0.7, 0.9), 45, (1.0, 0.78, 0.55), 0.6), ((-0.6, 0.5, 0.7), 12, (0.8, 0.88, 1.0), 0.8), ((0.3, 1.0, 0.25), 10, (1.0, 0.9, 0.8), 0.4)):
    L = C.link(bpy.data.objects.new("A", bpy.data.lights.new("A", "AREA"))); L.data.energy = en; L.data.color = col; L.data.size = sz
    L.location = loc; L.rotation_euler = (Vector((0.25, 0.05, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, -0.14)); fl = bpy.context.active_object
fl.data.materials.append(C.pbr_material("bench", ph.texture("wood_table_001", maps=("Diffuse", "Rough", "nor_gl")), scale=2))
C.camera((0.42, -0.95, 0.32), (0.0, -0.2, 0.02), lens=40, fstop=2.4, focus_dist=0.72)
C.preview_scale(); C.render(OUT, SPP)
