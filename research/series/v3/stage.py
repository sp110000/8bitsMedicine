"""Blender Cycles. Architectural backlight, wet floor, practicals and actors."""
import bpy,numpy as np,sys,os,math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=9
s.cycles.max_bounces=1
s.cycles.sample_clamp_indirect=1.2
s.cycles.sample_clamp_direct=2.2
s.cycles.use_denoising=False
s.render.resolution_x,s.render.resolution_y=360,640
s.render.resolution_percentage=100
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Night')
s.world.color=(.001,.002,.004)
def mat(name,col,r=.53,emit=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*col,1)
    b.inputs['Roughness'].default_value=r
    if emit:b.inputs['Emission Color'].default_value=(*col,1);b.inputs['Emission Strength'].default_value=emit
    return m
def box(loc,size,m):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    b=bpy.context.object;b.scale=size;b.data.materials.append(m)
    return b
def light(loc,target,col,power,sz):
    bpy.ops.object.light_add(type='AREA',location=loc)
    a=bpy.context.object;a.rotation_euler=(Vector(target)-a.location).to_track_quat('-Z','Y').to_euler()
    a.data.energy=power;a.data.color=col;a.data.shape='DISK';a.data.size=sz
bpy.ops.object.camera_add(location=(0,7.5,51))
cam=s.camera=bpy.context.object
cam.data.lens=60
cam.data.clip_end=300
black=mat('Tarnish',(.015,.022,.024),.33)
stone=mat('Slate',(.042,.052,.061),.22)
glass=mat('Haze',(.045,.143,.165),.6,2)
amber=mat('Amber',(1,.4,.072),.5,6)
gold=mat('Copper',(.33,.13,.04),.28)
box((0,-.15,-7),(60,.15,70),stone)
box((0,10,-26),(35,25,1),glass)
for x in (-10.6,10.6):
    box((x,10,-2),(2.1,17,9),black)
    for h in [1,2,18,19,20]:box((x,h,-2),(2.45,.23,9.25),gold)
    box((x*.803,10,-4),(.10,9.5,.2),amber)
    light((x*.71,14,-3),(x*.56,10,1),(1,.37,.086),370,4)
rng=np.random.default_rng(71)
dusk=mat('Distant',(.019,.058,.065),.6,.7)
lit=mat('Apartment',(1,.43,.11),.6,3)
blue=mat('Street',(.05,.39,.48),.6,1.8)
for x in range(-27,28,3):
    h=rng.uniform(6,16)
    box((x,h/2,-23),(1.5,h/2,.5),dusk)
    for y in np.arange(3,h-.3,1.1):
        for u in [-.91,0,.91]:
            if rng.random()<.25:box((x+u,y,-22.48),(.15,.25,.02),lit if rng.random()<.55 else blue)
for x in range(-24,25,6):box((x,11,-21),(.10,18,.3),black)
for y in [1,2,3,4,19,21,24]:box((0,y,-20),(26,.12,.28),black)
for x in range(-10,11,2):
    box((x,1.9,-12),(.046,2,.05),black)
box((0,4,-12),(17,.13,.18),black)
for y in [20,21,22]:box((0,y,-3),(14,.42,10),black)
light((0,12,-11),(0,8,0),(.18,.78,1),1850,8)
light((0,19,-1),(0,0,0),(.35,.6,.72),240,9)
def actor(w):
    vs=np.load(f'v3/body{w}-0.npy');m=bpy.data.meshes.new('skin')
    m.from_pydata(vs.tolist(),[],np.load('v3/indices.npy').tolist())
    obj=bpy.data.objects.new('Ines' if w else 'Leo',m);s.collection.objects.link(obj)
    for k,c in enumerate([(.012,.016,.021),(.19,.009,.012) if w else (.013,.016,.019),(.32,.145,.085),(.015,.009,.008),(.01,.01,.012)]):
        m.materials.append(mat(str(k),c,.38 if k==1 else .5))
    m.polygons.foreach_set('material_index',np.load(f'v3/material{w}.npy').astype('i'))
    for p in m.polygons:p.use_smooth=True
    return m
models=[actor(w) for w in [0,1]]
def oval(size,material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16)
    o=bpy.context.object;o.scale=size;o.data.materials.append(material)
    for p in o.data.polygons:p.use_smooth=True
    return o
cloth=mat('Coat',(.009,.012,.017),.65)
red=mat('Wool',(.095,.005,.006),.75)
hair=mat('Hair',(.007,.004,.003),.65)
parts=[]
for w in [0,1]:
    def item(anchor,offset,rad,m):
        parts.append((w,anchor,offset,oval(rad,m)))
    item(0,(-.38 if w else .14,.6,.0),(1.03 if w else .91,.99,.96),hair)
    if w:
        for i in range(26):
            item(0,(-.87+.15*np.sin(i),-.14+rng.normal(0,.21),.81*np.cos(i)),(.38,1.36+rng.random()*.31,.38),hair)
        item(0,(-1.26,-.68,.19),(.75,.73,.82),hair)
        item(2,(0,-.61,0),(1.44,2.1,1.93),cloth)
    item(1,(0,-.13,0),(1.13,.69,1.09),red if w else cloth)
    item(4,(0,-1.47,0),(1.38 if w else 1.57,2.56,1.78),red if w else cloth)
    if not w:item(2,(0,.57,0),(1.49,2.52,1.84),cloth)
bpy.ops.mesh.primitive_torus_add(major_radius=.17,minor_radius=.05,rotation=(1.57,0,0))
ring=bpy.context.object;ring.data.materials.append(gold)
key=box((0,0,0),(.067,.43,.057),gold)
bit=box((0,0,0),(.125,.062,.05),gold)
for f in map(int,sys.argv[sys.argv.index('--')+1:]):
    for w,m in enumerate(models):
        m.vertices.foreach_set('co',np.load(f'v3/body{w}-{f}.npy').ravel())
        m.update()
    A=[np.load(f'v3/anchors{w}-{f}.npy') for w in [0,1]]
    for w,anchor,off,o in parts:o.location=A[w][anchor]+off
    pivot=A[0][3]+[-.06,-.13,.015]
    angle=.41*np.sin(f*.31)*np.exp(-.04*(f%24))
    ring.location=pivot
    for o,length,off in [(key,.57,0),(bit,.91,-.075)]:
        o.rotation_euler[2]=angle
        o.location=pivot+[length*np.sin(angle)+off,-length*np.cos(angle),0]
    s.render.filepath=os.path.abspath(f'v3/wide{f:03d}.png')
    bpy.ops.render.render(write_still=True)
