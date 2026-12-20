"""P02 — El descenso. Cámara entre torres de cúmulos volumétricos 3D (dominio local de ~40 km, escala 1 u = 100 m)
con cielo físico Nishita (Rayleigh/Mie) y el suelo de Thalassa entrevisto bajo las nubes.
Uso: blender -b --python studio/genesis/blender/shot_p02.py -- OUT.png [samples]"""
import sys, math
sys.path.insert(0, __file__.rsplit("/studio/", 1)[0])
import bpy
from studio.genesis.blender import common as C

args = [a for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if not a.startswith("--")]
OUT = args[0] if args else "/tmp/P02.png"; SPP = int(args[1]) if len(args) > 1 else 128
sc = C.reset(); C.use_gpu()
C.world_sky(sun_elev_deg=14, sun_rot_deg=200, air=1.0, dust=1.5, ozone=1.0, altitude=4500.0)
C.sun_dir((0.25, 0.9, -0.25), energy=4.5, color=(1.0, 0.93, 0.82))
# suelo lejano
bpy.ops.mesh.primitive_plane_add(size=800, location=(0, 0, 0)); g = bpy.context.active_object
gm = bpy.data.materials.new("ground"); gm.use_nodes = True; N = gm.node_tree.nodes; L = gm.node_tree.links
nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18; nz.inputs["Detail"].default_value = 10
cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.05, 0.09, 0.04, 1); cr.color_ramp.elements[1].color = (0.16, 0.14, 0.09, 1)
L.new(nz.outputs["Fac"], cr.inputs[0]); L.new(cr.outputs[0], N["Principled BSDF"].inputs["Base Color"]); g.data.materials.append(gm)
# banco de nubes: caja volumétrica 400x400x30 (u=100 m) entre 10 y 40 u
bpy.ops.mesh.primitive_cube_add(location=(0, 0, 25)); cl = bpy.context.active_object; cl.scale = (200, 200, 15)
m = bpy.data.materials.new("cumulus"); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; N.remove(N["Principled BSDF"])
pv = N.new("ShaderNodeVolumePrincipled"); pv.inputs["Anisotropy"].default_value = 0.6; pv.inputs["Color"].default_value = (1, 1, 1, 1)
tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
n1 = N.new("ShaderNodeTexNoise"); n1.noise_dimensions = "3D"; n1.inputs["Scale"].default_value = 1.6; n1.inputs["Detail"].default_value = 12; n1.inputs["Roughness"].default_value = 0.55
mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (6, 6, 1.6); L.new(tc.outputs["Object"], mp.inputs[0]); L.new(mp.outputs[0], n1.inputs["Vector"])
# perfil vertical: base plana, cimas en coliflor
pr = N.new("ShaderNodeMapRange"); pr.inputs["From Min"].default_value = -1.0; pr.inputs["From Max"].default_value = 1.0; pr.inputs["To Min"].default_value = 0.47; pr.inputs["To Max"].default_value = 0.72
L.new(sep.outputs["Z"], pr.inputs["Value"])
sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; L.new(n1.outputs["Fac"], sub.inputs[0]); L.new(pr.outputs[0], sub.inputs[1])
den = N.new("ShaderNodeMath"); den.operation = "MULTIPLY"; den.use_clamp = False; den.inputs[1].default_value = 30.0; L.new(sub.outputs[0], den.inputs[0])
mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; mx.inputs[1].default_value = 0.0; L.new(den.outputs[0], mx.inputs[0])
L.new(mx.outputs[0], pv.inputs["Density"]); L.new(pv.outputs[0], N["Material Output"].inputs["Volume"]); cl.data.materials.append(m)
cam = C.camera((0, -120, 36), (0, 60, 18), lens=26, roll=math.radians(3))
cam.data.clip_end = 5000
sc.cycles.volume_step_rate = 1.0; sc.cycles.volume_max_steps = 1024; sc.cycles.volume_bounces = 2
C.preview_scale(); C.render(OUT, SPP)
