"""Textured depth mesh sequence, headless OpenGL. Private inputs in out/."""

import numpy as np, moderngl as gl, cv2, subprocess
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from PIL import Image, ImageDraw, ImageFont

W, H = 720, 1280
ctx = gl.create_standalone_context(backend="egl")
fb = ctx.simple_framebuffer((W, H))
fb.use()
ctx.enable(gl.DEPTH_TEST)
prog = ctx.program(
    vertex_shader="""#version 330
in vec3 pos;
in vec2 jaw;
out vec2 uv;
out float gap;
uniform float speech,angle,zoom,nod;
void main(){
 uv=pos.xy;
 vec3 p=vec3((uv-.5)*vec2(1.,1.778),pos.z);
 p.y+=speech*jaw.x*.032;
 gap=jaw.y*speech;
 p.xz=mat2(cos(angle),sin(angle),-sin(angle),cos(angle))*p.xz;
 p.yz=mat2(cos(nod),sin(nod),-sin(nod),cos(nod))*p.yz;
 gl_Position=vec4(p.xy*vec2(2.,1.125)*zoom,p.z,1.+.19*p.z);
}""",
    fragment_shader="""#version 330
uniform sampler2D plate;
uniform float time,light;
in vec2 uv;
in float gap;
out vec4 color;
float hash(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
void main(){
 vec3 rgb=texture(plate,uv).rgb;
 rgb*=1.-.87*smoothstep(.12,.6,gap);
 rgb*=light*(1.14-.45*dot(uv-.5,uv-.5));
 vec2 r=uv*vec2(155.,7.)-vec2(.9,4.)*time;
 float rain=step(.94,hash(floor(r)))*smoothstep(.48,.5,fract(r.x))*(1.-smoothstep(.5,.53,fract(r.x)))*sin(fract(r.y)*3.14);
 color=vec4(rgb+.085*rain+.022*(hash(gl_FragCoord.xy+time)-.5),1.);
}""",
)
Y, X = np.mgrid[0:837:4, 0:473:4]
idx = np.arange(X.size).reshape(X.shape)[:-1, :-1].ravel()[:, None]
n = X.shape[1]
ibo = ctx.buffer((idx + [0, 1, n, n, 1, n + 1]).astype("i4"))


def mesh(i):
    im = cv2.imread(f"out/p{i}.png")
    z = np.zeros_like(X, float)
    jaw = z.copy()
    gap = z.copy()
    if i in (1, 2, 4, 6):
        v = np.load(f"out/v{i}.npy")
        depth = v[:, 2] - np.percentile(v[:, 2], 92)
        if i in (1, 6):
            me = np.load("out/v8.npy")
            depth += (
                0.32
                * (me[:, 2] - np.percentile(me[:, 2], 90))
                * np.ptp(v[:, 0])
                / np.ptp(me[:, 0])
            )
        z = (
            gaussian_filter(
                LinearNDInterpolator(v[:, :2], depth, fill_value=0)(X, Y), 4
            )
            / 470
        )
        x, y = (v[13, :2] + v[14, :2]) / 2
        dx, dy = v[291, :2] - v[61, :2]
        u = (X - x) / dx
        w = (Y - y - dy * u) / dx
        jaw = np.exp(-7 * u * u - 9 * (w - 0.14) ** 2) * np.tanh(19 * w) * dx / 145
        gap = np.exp(-9 * u * u - 1100 * w * w)
    else:
        z = -0.12 * np.exp(-((X - 235) ** 2 + (Y - 410) ** 2) / 50000)
    buf = ctx.buffer(np.stack([X / 470, Y / 836, z, jaw, gap], -1).astype("f4"))
    return ctx.vertex_array(prog, [(buf, "3f 2f", "pos", "jaw")], ibo), ctx.texture(
        (470, 836), 3, cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
    )


assets = list(map(mesh, range(8)))
env = gaussian_filter1d(np.load("out/env.npy"), 0.6, axis=0)
cuts = [
    (0, 0),
    (1.58, 2),
    (3.45, 3),
    (4.21, 1),
    (7.3, 2),
    (11.25, 1),
    (14.94, 5),
    (16.79, 4),
    (18, 5),
    (20.5, 6),
    (23.85, 7),
    (25.5, 2),
    (26.8, 7),
]
card = Image.new("RGB", (W, H), (6, 11, 13))
draw = ImageDraw.Draw(card)
for y, title, size in [
    (530, "B Y S P   S T U D I O S", 24),
    (640, "L A   L L A V E", 75),
    (751, "S A N T I A G O   P O L O", 19),
]:
    draw.text(
        (W // 2, y),
        title,
        font=ImageFont.truetype(
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf", size
        ),
        anchor="mm",
        fill=(227, 194, 143),
    )
enc = subprocess.Popen(
    "ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 720x1280 -r 24 -i - -i out/mix.wav -i La-Llave-V4.srt -map 0:v -map 1:a -map 2:s -c:s mov_text -metadata:s:s:0 language=spa -c:v libx264 -threads 5 -preset veryfast -crf 16 -pix_fmt yuv420p -af volume=3dB -c:a aac -b:a 192k -movflags +faststart La-Llave-V4.mp4".split(),
    stdin=subprocess.PIPE,
)
for k in range(744):
    t = k / 24
    if t >= 27.6:
        frame = cv2.convertScaleAbs(
            np.asarray(card), alpha=min(1, (t - 27.6) * 4, (31 - t) * 2)
        )
    else:
        start, i = max(q for q in cuts if q[0] <= t)
        vao, tex = assets[i]
        tex.use()
        for key, val in dict(
            time=t,
            speech=env[k, int(i in [2, 4])],
            angle=0.077 * np.sin(t * 1.5),
            nod=0.038 * np.cos(t * 2.3),
            zoom=1.063 + 0.026 * (t - start),
            light=min(1, t * 6) * (1 + 0.026 * np.sin(t * 11) + 0.025 * np.cos(t * 7)),
        ).items():
            prog[key].value = float(val)
        fb.clear()
        vao.render()
        frame = np.frombuffer(fb.read(), np.uint8).reshape(H, W, 3)
    enc.stdin.write(frame.tobytes())
    if k % 48 == 0:
        print(k, flush=True)
enc.stdin.close()
assert enc.wait() == 0
