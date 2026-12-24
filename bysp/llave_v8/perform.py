"""Camera-space 3D theatre with local speech, skin weights, joint rotations and prop cues."""

from pathlib import Path
import math, json, cv2, moderngl as gl, numpy as np
from scipy.ndimage import map_coordinates
from functools import lru_cache

D = Path("scene8")
timeline = json.loads((D / "montaje.json").read_text())
cast = json.loads((D / "cast.json").read_text())
W, H = 1280, 720
cv2.setNumThreads(1)
ctx = gl.create_standalone_context(backend="egl")
fb = ctx.simple_framebuffer((W, H))
fb.use()
ctx.enable(gl.DEPTH_TEST)
program = ctx.program(
    vertex_shader="""#version 330
in vec3 xyz;
in vec2 src;
in vec4 joint;
in vec4 weights;
in vec4 expression;
in vec4 props;
uniform vec4 articulation;
uniform vec4 pose;
uniform vec4 stage;
uniform vec3 camera;
uniform vec2 action;
out vec2 uv;
out float dental;
mat2 rot(float theta){float c=cos(theta),s=sin(theta);return mat2(c,s,-s,c);}
void main(){
 vec3 p=xyz;
 float scale=joint.z, speak=weights.z, mask=weights.w;
 float a=articulation.x*speak;
 p.y+=scale*(expression.x*(.049*a-.021*articulation.w*speak-.006)+expression.y*pose.w-expression.z*pose.z*.018);
 p.x+=scale*expression.w*(articulation.z*.05-articulation.y*.086)*speak;
 dental=clamp(a*.63-.07,0.,.67)*max(0.,1.-abs(expression.x)*3.)*props.w;
 vec3 neck=vec3(joint.x,joint.y+scale*.38,-68.);
 vec3 q=p-neck;
 float head=weights.x;
 q.xz=rot((pose.x+.018*joint.w)*head)*q.xz;
 q.yz=rot((pose.y+.03*a)*head)*q.yz;
 q.xy=rot(stage.z*head)*q.xy;
 p=q+neck;
 vec3 hip=vec3(joint.x, joint.y+scale*1.38,-35.);
 vec3 r=p-hip;
 r.xy=rot(stage.x*weights.y)*r.xy;
 r.xz=rot(stage.y*weights.y)*r.xz;
 r.z+=stage.w*weights.y;
 p=hip+r;
 p.y+=mask*weights.y*scale*.013*sin(3.7*action.y+joint.w);
 vec3 hand=vec3(props.xy,-85.);
 vec3 d=p-hand;
 d.xy=rot(action.x*props.z)*d.xy;
 p=d+hand;
 float w=1.+p.z/1750.;
 gl_Position=vec4(((p.xy-vec2(480.,270.))/vec2(480.,270.)+camera.xy)*camera.z,p.z*.001,w);
 uv=src/vec2(960.,540.);
}""",
    fragment_shader="""#version 330
in vec2 uv;
in float dental;
uniform sampler2D plate;
out vec4 frag;
void main(){vec3 c=texture(plate,uv).rgb;frag=vec4(mix(c,vec3(.13,.045,.038),dental),1.);}
""",
)
# Pivot, contact centre, radii of the hand and prop, excursion in radians.
action = {
    0: (468, 530, 493, 330, 73, 167, 0.165),
    3: (718, 552, 564, 453, 109, 105, 0.11),
    4: (640, 549, 456, 465, 130, 100, 0.098),
    5: (175, 550, 594, 279, 294, 412, 0.054),
    7: (539, 500, 540, 263, 70, 190, 0.075),
    8: (398, 311, 644, 348, 175, 65, -0.13),
    10: (659, 548, 623, 417, 176, 106, 0.053),
    12: (524, 512, 564, 390, 84, 100, 0.16),
    14: (602, 538, 633, 469, 116, 63, 0.095),
    18: (445, 552, 222, 411, 155, 94, 0.19),
    19: (813, 400, 544, 322, 142, 108, 0.14),
    20: (35, 307, 415, 288, 197, 105, 0.063),
    21: (210, 544, 422, 321, 250, 122, 0.035),
    22: (660, 566, 609, 415, 207, 78, 0.094),
    24: (407, 535, 521, 431, 74, 105, 0.116),
    25: (458, 551, 514, 284, 263, 236, 0.071),
    26: (500, 490, 598, 403, 130, 99, 0.116),
    27: (757, 549, 667, 430, 135, 108, 0.133),
    34: (0, 190, 370, 216, 202, 109, 0.08),
    35: (465, 555, 381, 251, 181, 169, 0.098),
}


def pulse(t, m, w):
    return math.exp(-(((t - m) / w) ** 2))


def phonemes(t, ev):
    a = np.zeros(4)
    for ph, l, h in ev:
        if not l - 0.095 < t < h + 0.085 or ph in " ˈˌ^$.,?!_":
            continue
        w = pulse(t + 0.023, (l + h) * 0.5, max(0.042, (h - l) * 0.68))
        a = np.maximum(
            a,
            np.array(
                [
                    (
                        0.96
                        if ph == "a"
                        else 0.62 if ph in "eo" else 0.29 if ph in "iu" else 0.12
                    ),
                    ph in "uow",
                    ph in "ies",
                    ph in "bpmβ",
                ]
            )
            * w,
        )
    a[0] *= 1 - a[3]
    return tuple(a)


def g(x, y, cx, cy, rx, ry):
    return np.exp(-(((x - cx) / rx) ** 2) - ((y - cy) / ry) ** 2)


@lru_cache(None)
def build(i, speaker):
    sheet = cv2.imread(str(D / f"{i//4}.png"))
    h, w = np.array(sheet.shape[:2]) // 2
    y0, x0 = (i // 2) % 2 * h, i % 2 * w
    image = sheet[y0 + 3 : y0 + h - 3, x0 + 3 : x0 + w - 3, ::-1].copy()
    tex = ctx.texture((image.shape[1], image.shape[0]), 3, image)
    tex.repeat_x = False
    tex.repeat_y = False
    # Dense mesh around eyes and mouth, lighter sampling of the set.
    X = np.linspace(0, 960, 241)
    Y = np.linspace(0, 540, 136)
    faces = cast[str(i)] if i not in (5, 15) else []
    for v in faces:
        mx, my = (np.array(v[10:12]) + v[12:14]) / 2
        X = np.r_[X, np.linspace(mx - v[3] * 0.18, mx + v[3] * 0.18, 41)]
        Y = np.r_[Y, np.linspace(my - v[3] * 0.08, my + v[3] * 0.08, 28)]
    X = np.unique(X.round(1))
    Y = np.unique(Y.round(1))
    n = len(X)
    x, y = [v.ravel() for v in np.meshgrid(X, Y)]
    mat = np.load(D / f"scan{i}.npz")["mask"] / 255
    mask = map_coordinates(mat, [y * 319 / 540, x * 319 / 960], order=1, mode="nearest")
    mask = np.clip(mask * 1.3, 0, 1)
    depth = -82 * mask
    joint = np.zeros((len(x), 4))
    weight = joint.copy()
    expr = joint.copy()
    hand = joint.copy()
    if i in (7, 30, 35):
        faces = (
            [
                [190, 80, 202, 260, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
                [635, 68, 220, 293, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            ]
            if i != 30
            else [[512, 138, 108, 110, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]]
        )
    rolemap = {0: "IL", 3: "IL", 8: "IL", 11: "ILR", 7: "--", 30: "-", 35: "--"}
    for j, v in enumerate(faces):
        l, t, w, s = v[:4]
        cx = l + w * 0.5
        cy = t + s * 0.48
        role = rolemap.get(i, speaker)
        speaking = float(j < len(role) and role[j] == speaker)
        body = g(x, y, cx, cy + 0.44 * s, s * 0.85, s * 1.38) * (0.25 + 0.75 * mask)
        hw = g(x, y, cx, cy, s * 0.54, s * 0.72)
        weight1 = np.clip(hw * 1.64, 0, 1) * (0.46 + 0.54 * mask)
        use = body > weight[:, 1]
        joint[use] = [cx, cy, s, j * 1.42]
        weight[use] = np.stack(
            [weight1, body, np.full(len(x), speaking), mask], axis=1
        )[use]
        depth -= hw * s * 0.18
        if not any(v[4:8]):
            continue
        nx, ny = v[8:10]
        depth -= s * 0.074 * g(x, y, nx, ny, s * 0.085, s * 0.126)
        lx, ly, rx, ry = v[10:14]
        dx = max(rx - lx, s * 0.157)
        u = (x - (lx + rx) / 2) / dx
        b = (y - (ly + ry) / 2 - (ry - ly) * u + 0.016 * s) / dx
        mouth = np.exp(-6 * u**2 - 15 * b**2)
        expr[:, 0] += np.exp(-5 * u**2 - 8 * (b - 0.086) ** 2) * np.tanh(b * 10)
        expr[:, 3] += u * mouth
        hand[:, 3] += np.exp(-13 * u * u - 141 * b * b) * speaking
        for ex, ey in [v[4:6], v[6:8]]:
            expr[:, 1] += 0.035 * g(
                x, y, ex, ey - s * 0.022, s * 0.064, s * 0.024
            ) - 0.011 * g(x, y, ex, ey + 0.019 * s, s * 0.067, s * 0.021)
            expr[:, 2] += g(x, y, ex, ey - s * 0.067, s * 0.1, s * 0.045)
    if i in action:
        px, py, cx, cy, rx, ry, angle = action[i]
        hand[:, :2] = [px, py]
        hand[:, 2] = np.clip(1.42 * g(x, y, cx, cy, rx, ry), 0, 1)
        depth -= hand[:, 2] * 22
    pos = np.c_[x + (x - 480) * depth / 1750, y + (y - 270) * depth / 1750, depth, x, y]
    ind = np.arange(len(x)).reshape(-1, n)[:-1, :-1].reshape(-1, 1)
    mesh = ctx.buffer(np.hstack([pos, joint, weight, expr, hand]).astype("f"))
    vao = ctx.vertex_array(
        program,
        [
            (
                mesh,
                "3f 2f 4f 4f 4f 4f",
                "xyz",
                "src",
                "joint",
                "weights",
                "expression",
                "props",
            )
        ],
        ctx.buffer((ind + [0, 1, n, n, 1, n + 1]).astype("i4")),
    )
    return tex, vao


def frame(idx, t):
    row = timeline[idx]
    i = row["shot"]
    tex, vao = build(i, row["who"])
    tex.use()
    dt = t - row["start"]
    dur = row["end"] - row["start"]
    u = dt / dur
    sign = 1 if idx % 2 else -1
    beat = math.tanh(5 * (u - 0.4))
    phase = idx * 1.491
    sin = math.sin
    controls = phonemes(t - row["voice"], row["events"])
    program["articulation"].value = controls
    program["pose"].value = (
        sign * 0.09 * beat + 0.052 * sin(2.64 * dt + phase),
        0.046 * sin(3.7 * dt + phase) + 0.053 * pulse(u, 0.72, 0.164),
        0.87 * pulse(u, 0.29, 0.24) - 0.31,
        pulse(dt, 0.54 + 0.19 * (idx % 4), 0.074) + pulse(dt, 3.48, 0.062),
    )
    program["stage"].value = (
        0.038 * beat * sign + 0.013 * sin(dt * 2.67 + phase),
        0.051 * sin(dt * 1.9 + phase),
        0.034 * sin(dt * 1.53 + phase),
        -17 * beat * sign,
    )
    program["action"].value = (action.get(i, [0])[-1] * (beat + 0.11 * sin(dt * 4)), t)
    z = 1.074 + (0.025 * idx % 0.067) + 0.052 * (u if idx % 3 else 1 - u)
    if i in (0, 7, 8, 11):
        z = 1.064 + 0.038 * u
    program["camera"].value = (0.024 * sign * beat, 0.01 * sin(dt * 1.41), z)
    fb.clear()
    vao.render()
    return fb.read()


if __name__ == "__main__":
    for i in range(36):
        j = next(j for j, row in enumerate(timeline) if row["shot"] == i)
        a = np.frombuffer(frame(j, timeline[j]["voice"] + 0.35), np.uint8).reshape(
            H, W, 3
        )
        cv2.imwrite(f"/tmp/still{i:02}.jpg", cv2.resize(a, (216, 122))[:, :, ::-1])
