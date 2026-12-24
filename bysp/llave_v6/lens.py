import moderngl as gl, numpy as np, cv2, sys, math

ctx = gl.create_standalone_context(backend="egl")
W, H = 1080, 1920
fb = ctx.simple_framebuffer((W, H))
fb.use()
prog = ctx.program(
    vertex_shader="""#version 330
in vec3 p,n,c,a;
out vec3 pos,norm,col,uv;
uniform vec3 eye,right,up,front;
uniform float focal;
void main(){
vec3 v=p-eye;float z=dot(v,front);
gl_Position=vec4(focal*dot(v,right),-focal*.5625*dot(v,up),z*.99-.57,z);
norm=n;col=c;uv=a;pos=p;
}""",
    fragment_shader="""#version 330
in vec3 pos,norm,col,uv;
uniform sampler2D leo,ines,phone;
uniform vec3 eye;
out vec4 rgba;
void main(){
vec3 N=normalize(norm),V=normalize(eye-pos);
float rim=pow(1.-abs(dot(N,V)),3.);
vec3 light=vec3(.14,.16,.22)+vec3(1.25,.73,.38)*max(0.,dot(N,normalize(vec3(-1.,-.74,.8))))+vec3(.12,.46,.66)*max(0.,dot(N,normalize(vec3(1.,-.58,.44))));
vec3 rgb=sqrt(col*light)+rim*vec3(.12,.16,.18);
if(uv.z>2.5){rgb=texture(phone,uv.xy).rgb*1.22;}else if(uv.z>.5){
rgb=uv.z<1.5?texture(leo,uv.xy).rgb:texture(ines,uv.xy).rgb;
rgb*=vec3(.88)+.31*light;
rgb*=1.-.45*smoothstep(.012,.098,abs(uv.z-floor(uv.z+.5)));
rgb+=rim*.13*vec3(.22,.48,.60);
rgb*=.56+.44*smoothstep(.08,.51,abs(dot(N,V)));
} else {
float h=fract(sin(dot(floor(pos*vec3(1900.,1900.,85.)),vec3(11.3,45.2,56.4)))*14753.);
float weave=.92+.08*sin(pos.z*2650.)*sin((pos.x+pos.y)*2310.);
if(uv.z < -2.5){
rgb*=vec3(.83,.58,.42)*(.62+.35*smoothstep(1.39,1.49,pos.z));
} else if (uv.z<-.5){
float knit=pow(abs(sin(uv.x*1180.+1.6*cos(uv.y*640.))),.5);
float pleat=sin(uv.x*105.+3.*sin(uv.y*36.));
float sheen=pow(max(0.,dot(N,normalize(V+normalize(vec3(-1.,-.42,1.))))),26.);
rgb*=.65+.09*pleat+.07*h;
if(uv.z> -1.5){rgb*=.69+.4*knit;rgb+=.035*sheen;}
else {rgb+=vec3(.14,.14,.12)*sheen*(.42+.58*h)+.04*rim;}
} else if(col.r<.027 && col.b<.018 && pos.z>1.38){
rgb*=.52+.68*h;rgb+=vec3(.084,.059,.032)*h*pow(max(0.,dot(N,normalize(vec3(-.56,-.3,1.)))),6.);
rgb+=pow(h,5.)*rim*vec3(.07,.065,.05);
} else {
rgb*=weave*(.9+.12*h);
}

}
rgba=vec4(rgb,1.);
}""",
)
top = np.load("cache6/top.npz")
buf = ctx.buffer(reserve=top["attr"].nbytes)
vao = ctx.vertex_array(
    prog,
    [(buf, "3f 3f", "p", "n"), (ctx.buffer(top["attr"]), "3f 3f", "c", "a")],
    ctx.buffer(top["ix"]),
)
textures = []
for j, i in enumerate([6, 2, 5]):
    im = cv2.imread(f"out/p{i}.png")
    textures.append(ctx.texture((470, 836), 3, im[:, :, ::-1].copy()))
    textures[-1].use(j)
    prog[["leo", "ines", "phone"][j]].value = j


def unit(v):
    return v / np.linalg.norm(v)


def frame(k, actor, width, angle, zoff=0):
    v = np.load("cache6/%d.npy" % k)
    buf.write(v)
    a = top["attr"][:, 5]
    center = v[a == actor, :3].mean(0) if actor else np.array([0.0, 0.0, 1.01])
    target = center + [0, 0, zoff]
    front = np.array([-math.sin(angle), math.cos(angle), 0.0])
    right = np.cross(front, [0.0, 0.0, 1.0])
    eye = target - front * (1.5 if not actor else 0.355)
    for key, val in dict(eye=eye, front=front, right=right, up=[0.0, 0.0, 1.0]).items():
        prog[key].value = tuple(val)
    prog["focal"].value = 2 * np.linalg.norm(target - eye) / width
    fb.clear(0.04, 0.072, 0.09, 0)
    ctx.enable(gl.DEPTH_TEST)
    vao.render()
    return np.frombuffer(fb.read(components=4), np.uint8).reshape(H, W, 4)[
        :, :, [2, 1, 0, 3]
    ]


if __name__ == "__main__":
    ims = [
        frame(k, *args)
        for k, args in [
            (24, (0, 1.22, 0)),
            (24, (2, 0.26, 0.94)),
            (120, (1, 0.26, -1.04)),
            (345, (0, 0.94, 0, 0.27)),
            (532, (1, 0.21, -1)),
            (608, (2, 0.21, 1)),
        ]
    ]
    cv2.imwrite(
        "/tmp/check6.jpg", np.hstack([cv2.resize(i[:, :, :3], (180, 320)) for i in ims])
    )
