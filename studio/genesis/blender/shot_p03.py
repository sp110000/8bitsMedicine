"""P03 — El valle. Plano aéreo del valle del Aurel: río meandriforme, laderas boscosas, roca estratificada,
cumbres nevadas, niebla en el fondo del valle. También base de P10 (--dawn).
Uso: blender -b --python studio/genesis/blender/shot_p03.py -- OUT.png [samples] [--dawn]"""
import sys, math
sys.path.insert(0, __file__.rsplit("/studio/", 1)[0])
import bpy
from studio.genesis.blender import common as C, terrain as T

args = [a for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if not a.startswith("--")]
OUT = args[0] if args else "/tmp/P03.png"; SPP = int(args[1]) if len(args) > 1 else 128
DAWN = "--dawn" in sys.argv
sc = C.reset(); C.use_gpu()
ter = T.build_terrain(); T.build_river()
if "--noforest" not in sys.argv: T.add_forest(ter, density=0.04)
T.valley_fog(z_top=260 if DAWN else 160, density=0.0016 if DAWN else 0.0004)
if DAWN:
    C.world_sky(sun_elev_deg=2.5, sun_rot_deg=180, strength=0.6, air=1.4, dust=2.5)
    C.sun_dir((0.05, -0.99, -0.045), energy=3.5, angle=math.radians(0.6), color=(1.0, 0.62, 0.34))
    cam = C.camera((T.river_x(-2600) - 180, -2600, 360), (T.river_x(1800), 1800, 300), lens=26)
else:
    C.world_sky(sun_elev_deg=28, sun_rot_deg=150, strength=0.55, air=1.0, dust=1.2)
    C.sun_dir((0.45, -0.7, -0.47), energy=4.0, angle=math.radians(0.6), color=(1.0, 0.93, 0.84))
    cam = C.camera((T.river_x(-2700) + 60, -2700, 820), (T.river_x(-400), -400, 120), lens=24)
cam.data.clip_end = 20000
sc.cycles.volume_step_rate = 4.0
C.preview_scale(); C.render(OUT, SPP)
