import moderngl as gl, numpy as np, cv2, sys, math

ctx = gl.create_standalone_context(backend="egl")
W, H = 720, 1280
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
uniform sampler2D leo,ines;
uniform vec3 eye;
out vec4 rgba;
void main(){
vec3 N=normalize(norm),V=normalize(eye-pos);
float rim=pow(1.-abs(dot(N,V)),3.);
vec3 light=vec3(.14,.16,.22)+vec3(1.25,.73,.38)*max(0.,dot(N,normalize(vec3(-1.,-.74,.8))))+vec3(.12,.46,.66)*max(0.,dot(N,normalize(vec3(1.,-.58,.44))));
vec3 rgb=sqrt(col*light)+rim*vec3(.19,.24,.26);
if(uv.z>.5){
rgb=uv.z<1.5?texture(leo,uv.xy).rgb:texture(ines,uv.xy).rgb;
rgb*=vec3(.86)+.46*light;
rgb*=.56+.44*smoothstep(.08,.51,abs(dot(N,V)));
} else {
float h=fract(sin(dot(floor(pos*vec3(1900.,1900.,85.)),vec3(11.3,45.2,56.4)))*14753.);
float weave=.92+.08*sin(pos.z*2650.)*sin((pos.x+pos.y)*2310.);
if(col.r<.027 && col.b<.018 && pos.z>1.38){
rgb*=.44+.8*h;
rgb+=pow(h,5.)*rim*vec3(.07,.065,.05);
} else {
rgb*=weave*(.9+.12*h);
}

}
rgba=vec4(rgb,1.);
}""",
)
top = np.load("cache5/top.npz")
buf = ctx.buffer(reserve=top["attr"].nbytes)
vao = ctx.vertex_array(
    prog,
    [(buf, "3f 3f", "p", "n"), (ctx.buffer(top["attr"]), "3f 3f", "c", "a")],
    ctx.buffer(top["ix"]),
)
textures = []
for j, i in enumerate([6, 2]):
    im = cv2.imread(f"out/p{i}.png")
    textures.append(ctx.texture((470, 836), 3, im[:, :, ::-1].copy()))
    textures[-1].use(j)
    prog[["leo", "ines"][j]].value = j


def unit(v):
    return v / np.linalg.norm(v)


def frame(k, actor, width, angle, zoff=0):
    v = np.load("cache5/%d.npy" % k)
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
        "/tmp/check.jpg", np.hstack([cv2.resize(i[:, :, :3], (180, 320)) for i in ims])
    )
