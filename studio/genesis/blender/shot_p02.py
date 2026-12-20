"""P02 — El descenso. Por encima del techo de nubes de Thalassa: curvatura, capas atmosféricas (Rayleigh) y
nubes volumétricas tridimensionales iluminadas por un sol bajo.
Uso: blender -b --python studio/genesis/blender/shot_p02.py -- OUT.png [samples]"""
import sys, math
sys.path.insert(0, __file__.rsplit("/studio/", 1)[0])
import bpy
from mathutils import Vector
from studio.genesis.blender import common as C, planet

args = [a for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if not a.startswith("--")]
OUT = args[0] if args else "/tmp/P02.png"; SPP = int(args[1]) if len(args) > 1 else 128
sc = C.reset(); C.use_gpu()
C.star_field(0.6)
planet.build(coverage=0.62, segments=512)
C.sun_dir((-0.25, 0.95, -0.18), energy=5.0, color=(1.0, 0.9, 0.78))
R = planet.R
cam = C.camera((0, -R * 0.15, R + 0.16), (0, R * 0.55, R * 0.86), lens=22, roll=math.radians(4))
cam.data.clip_start = 0.0005
sc.cycles.volume_step_rate = 0.5; sc.cycles.volume_max_steps = 2048
C.preview_scale(); C.render(OUT, SPP)
