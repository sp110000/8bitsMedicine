"""P04 — Los sensores. Macro a ras de hierba con rocío; un sensor de la entidad, en foco; otros desenfocados detrás.
Uso: blender -b --python studio/genesis/blender/shot_p04.py -- OUT.png [samples]"""
import sys, math, random
sys.path.insert(0, __file__.rsplit("/studio/", 1)[0])
import bpy
from mathutils import Vector
from studio.genesis.blender import common as C, polyhaven as ph, scatter, sensor

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = args[0] if args else "/tmp/P04.png"; SPP = int(args[1]) if len(args) > 1 else 256
sc = C.reset(); C.use_gpu()
C.world_hdri(ph.hdri("misty_pines"), strength=0.8, rot_deg=40)
C.sun_dir((-0.55, 0.8, -0.22), energy=3.2, angle=math.radians(1.5), color=(1.0, 0.82, 0.62))

# suelo húmedo con desplazamiento real
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 1.5, 0)); g = bpy.context.active_object
sub = g.modifiers.new("s", "SUBSURF"); sub.subdivision_type = "SIMPLE"; sub.levels = 6; sub.render_levels = 7
g.data.materials.append(C.pbr_material("mud", ph.texture("brown_mud_leaves_01"), scale=4.0, disp=0.03, rough_mul=0.55))
g.cycles.use_adaptive_subdivision = False

# hierba: clumps LOD0 de Poly Haven + gotas de rocío (esferas de agua) sobre las hojas
grass = [o for o in C.append_objects(ph.model("grass_medium_01")) if o.name.endswith("LOD0") and "geonodes" not in o.name and "tiny" not in o.name]
gcol = scatter.collection_of(grass, "grass")
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0012, segments=12, ring_count=8); drop = bpy.context.active_object
drop.scale = (1, 1, 0.8)
wm, N, Lk, P = C.node_mat("water"); P.inputs["Transmission Weight"].default_value = 1.0; P.inputs["Roughness"].default_value = 0.0
P.inputs["IOR"].default_value = 1.333; drop.data.materials.append(wm); drop.hide_render = True; drop.hide_viewport = True
# parche cercano (con rocío) y parche lejano (sin rocío) para contener el coste
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0.62, 0.002)); near = bpy.context.active_object; near.scale = (1.0, 0.8, 1)
near.data.materials.append(g.data.materials[0])
scatter.scatter(near, gcol, density=110, scale=(0.55, 1.0), seed=4, droplets=(drop, 900))
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 3.0, 0.002)); far = bpy.context.active_object; far.scale = (7, 4.2, 1)
far.data.materials.append(g.data.materials[0])
scatter.scatter(far, gcol, density=90, scale=(0.7, 1.4), seed=9)

# sensores
s1 = sensor.build("Sensor_A", 1, 1.0); s1.location = (0.02, 0.62, -0.012); s1.rotation_euler = (0.03, -0.04, math.radians(14))
s2 = sensor.build("Sensor_B", 2, 1.0); s2.location = (0.55, 2.4, -0.01); s2.rotation_euler = (0, 0.05, math.radians(-40))
s3 = sensor.build("Sensor_C", 3, 1.0); s3.location = (-0.75, 3.6, -0.01); s3.rotation_euler = (0.04, 0, math.radians(70))

# niebla baja de valle
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 6, 0.6)); fog = bpy.context.active_object; fog.scale = (20, 10, 1.4)
fm = bpy.data.materials.new("fog"); fm.use_nodes = True; fN = fm.node_tree.nodes; fN.remove(fN["Principled BSDF"])
pv = fN.new("ShaderNodeVolumePrincipled"); pv.inputs["Density"].default_value = 0.08; pv.inputs["Color"].default_value = (0.85, 0.88, 0.92, 1)
fm.node_tree.links.new(pv.outputs[0], fN["Material Output"].inputs["Volume"]); fog.data.materials.append(fm)

C.camera((0.0, 0.0, 0.13), (0.02, 0.62, 0.14), lens=50, fstop=2.0, focus_dist=0.63)
sc.cycles.max_bounces = 10; sc.cycles.transmission_bounces = 8; sc.cycles.volume_bounces = 1
C.preview_scale(); C.render(OUT, SPP)
