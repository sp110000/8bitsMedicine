"""P01 — El objeto. Thalassa desde órbita; estructura monumental oscura con la escuadra rota en primer término.
Uso: blender -b --python studio/genesis/blender/shot_p01.py -- OUT.png [samples]"""
import sys, math
sys.path.insert(0, __file__.rsplit("/studio/", 1)[0])
import bpy
from mathutils import Vector
from studio.genesis.blender import common as C, planet

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = args[0] if args else "/tmp/P01.png"; SPP = int(args[1]) if len(args) > 1 else 128
NIGHT = "--night" in sys.argv

sc = C.reset(); dev = C.use_gpu()
C.star_field(1.0)
planet.build(city_lights=6.0 if NIGHT else 0.0, coverage=0.48)
# sol: ilumina desde la derecha-atrás para un terminador visible
C.sun_dir((0.8, 0.35, -0.48) if not NIGHT else (-0.6, -0.2, -0.3), energy=5.0)

from studio.genesis.blender import structure
hull, sq = structure.build_hull()

# composición (referencia P01): casco en diagonal arriba-izquierda, planeta abajo con su limbo hacia arriba-derecha
cam_pos = Vector((0.0, -planet.R * 2.45, planet.R * 0.75))
cam = C.camera(tuple(cam_pos), (0.0, 0.0, planet.R * 0.85), lens=28, roll=math.radians(-8))
bpy.context.view_layer.update()
M = cam.matrix_world
hull.parent = cam
hull.location = (-2.5, 6.6, -13.0)          # espacio de cámara: franja superior, diagonal
hull.rotation_euler = (math.radians(-35), math.radians(0), math.radians(-24))
sq.rotation_euler = (0, 0, 0)
# luz reflejada por el planeta sobre la cara inferior del casco (azulada, suave)
ps = C.link(bpy.data.objects.new("Planetshine", bpy.data.lights.new("Planetshine", "AREA")))
ps.data.shape = "DISK"; ps.data.size = 12; ps.data.energy = 4000 if not NIGHT else 60; ps.data.color = (0.55, 0.7, 1.0)
ps.parent = cam; ps.location = (-2.0, -2.0, -9.0); ps.rotation_euler = (math.radians(-70), 0, 0)
C.preview_scale(); C.render(OUT, SPP)
