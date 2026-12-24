"""Local photogrammetric stage. Original plates, 3D face scans and dialogue stay outside Git."""

import json, math, cv2, moderngl as gl, numpy as np
from scipy.spatial import Delaunay
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial.transform import Rotation
from scipy.ndimage import gaussian_filter
from pathlib import Path

D = Path("scene7")
ctx = gl.create_standalone_context(backend="egl")
W, H = 1920, 1080
fb = ctx.simple_framebuffer((W, H))
fb.use()
ctx.enable(gl.DEPTH_TEST)
shader = ctx.program(
    vertex_shader="""#version 330
in vec3 p;in vec2 tex;out vec2 uv;uniform float zoom;uniform vec2 move;
void main(){
 float w=1.+p.z/2200.;
 gl_Position=vec4(((p.xy-vec2(480.,270.))/vec2(480.,270.)+move)*zoom,p.z*.001,w);
 uv=tex/vec2(960.,540.);
}""",
    fragment_shader="""#version 330
in vec2 uv;uniform sampler2D src;out vec4 color;
void main(){color=vec4(texture(src,uv).rgb,1.);}
""",
)
events = json.load(open("take6/phonemes.json"))


def controls(t, role):
    a = np.zeros(4)
    for who, ph, l, h in events:
        if who != role or not l - 0.08 < t < h + 0.08 or ph in " ˈˌ^$.,?!_":
            continue
        w = math.exp(-(((t + 0.02 - (l + h) / 2) / max(0.043, (h - l) * 0.69)) ** 2))
        a = np.maximum(
            a,
            np.array(
                [
                    (
                        1
                        if ph == "a"
                        else 0.65 if ph in "eo" else 0.28 if ph in "ui" else 0.12
                    ),
                    ph in "ouw",
                    ph in "ies",
                    ph in "bpmβ",
                ]
            )
            * w,
        )
    a[0] *= 1 - a[3]
    return a


def capture(i):
    if i < 4:
        return cv2.imread(str(D / f"{i}.png")), list(np.load(D / f"{i}.npy"))
    q = cv2.imread(str(D / "B.png"))
    y = (i - 4) // 2 * 470
    x = i % 2 * 836
    img = cv2.resize(
        q[y + 2 : y + 468, x + 2 : x + 834], (960, 540), interpolation=cv2.INTER_CUBIC
    )
    if i not in (4, 6):
        return img, []
    # Second camera: match eye corners, nose, lips and chin to the existing scan.
    v = np.load(D / ("2.npy" if i == 4 else "1.npy"))[0]
    dst = np.array(
        (
            [
                [514, 159],
                [585, 177],
                [477, 257],
                [449, 246],
                [522, 265],
                [472, 311],
                [485, 104],
            ]
            if i == 4
            else [
                [293, 185],
                [453, 146],
                [408, 246],
                [378, 321],
                [457, 295],
                [422, 391],
                [315, 60],
            ]
        ),
        float,
    )
    dst[:] = (dst - 2) * [960 / 832, 540 / 466]
    from scipy.interpolate import RBFInterpolator

    m = v[[33, 263, 1, 61, 291, 152, 10], :2]
    fit = RBFInterpolator(m, dst, smoothing=1400)
    v[:, :2] = fit(v[:, :2])
    v[:, 2] *= 0.65 if i == 4 else 0.88
    return img, [v]


def gauss(x, y, u, v, w, h):
    return np.exp(-(((x - u) / w) ** 2) - ((y - v) / h) ** 2)


class Stage:
    def __init__(self, i):
        self.i = i
        img, faces = capture(i)
        self.tex = ctx.texture((960, 540), 3, img[:, :, ::-1].copy())
        self.tex.repeat_x = False
        self.tex.repeat_y = False
        Y, X = np.mgrid[0:541:5, 0:961:5]
        z = np.zeros_like(X, float)
        pts = np.stack([X, Y], -1).reshape(-1, 2)
        for v in faces:
            z += (
                gauss(X, Y, *v[1, :2], np.ptp(v[:, 0]) * 0.9, np.ptp(v[:, 1]) * 0.82)
                * -75
            )
            if i != 0:
                pts = np.vstack([pts, v[:, :2]])
        if i == 5:
            z -= gauss(X, Y, 580, 270, 285, 530) * 130
        if i == 7:
            z -= (
                gauss(X, Y, 193, 300, 165, 230) * 110
                + gauss(X, Y, 788, 222, 190, 254) * 100
            )
        if i == 0:
            z -= gauss(X, Y, 487, 415, 65, 182) * 105
        self.xy = pts
        tri = Delaunay(pts).simplices.astype("i4")
        x, y = pts.T
        from scipy.ndimage import map_coordinates

        depth = map_coordinates(z, [y / 5, x / 5], order=1, mode="nearest")
        self.parts = []
        for j, v in enumerate(faces):
            role = 1 - j if i in (0, 3) else int(i in (1, 6))
            cx, cy = v[1, :2]
            s = np.ptp(v[:, 1])
            depth += np.nan_to_num(LinearNDInterpolator(v[:, :2], v[:, 2] * 0.56)(pts))
            wt = gauss(x, y, cx, cy - s * 0.08, s * 0.59, s * 0.78)
            lip = (v[13, :2] + v[14, :2]) / 2
            dx, dy = v[291, :2] - v[61, :2]
            width = max(dx, s * 0.155)
            u = (x - lip[0]) / width
            h = (y - lip[1] - u * dy) / width
            jaw = np.exp(-5 * u * u - 7 * (h - 0.09) ** 2) * np.tanh(11 * h)
            mouth = np.exp(-5 * u * u - 19 * h * h)
            blink = np.zeros(len(x))
            brow = blink.copy()
            for upper, lower in [(159, 145), (386, 374)]:
                ex, ey = v[upper, :2]
                blink += (
                    gauss(x, y, ex, ey, s * 0.065, s * 0.022)
                    * max(0, v[lower, 1] - ey)
                    * 0.87
                )
                brow += gauss(x, y, ex, ey - 0.065 * s, 0.09 * s, 0.033 * s)
            self.parts.append((role, cx, cy, s, wt, jaw, mouth, u, blink, brow))
        self.base = np.c_[
            x * (1 + depth / 2200) - 480 * depth / 2200,
            y * (1 + depth / 2200) - 270 * depth / 2200,
            depth,
        ].astype("f")
        self.buf = ctx.buffer(self.base)
        self.vao = ctx.vertex_array(
            shader,
            [(self.buf, "3f", "p"), (ctx.buffer(pts.astype("f")), "2f", "tex")],
            ctx.buffer(tri),
        )

    def draw(self, t, dt, zoom):
        p = self.base.copy()
        x, y = self.xy.T
        for role, cx, cy, s, weight, jaw, mouth, u, blink, brow in self.parts:
            op, rd, wide, seal = controls(t, role)
            openamt = op * 0.048 - seal * 0.021 - 0.005
            p[:, 1] += s * (jaw * openamt - brow * 0.014 * math.sin(t * 3 + role))
            p[:, 0] += s * (wide * 0.052 - rd * 0.098) * mouth * u
            p[:, 2] -= mouth * rd * s * 0.014
            p[:, 1] += blink * sum(
                math.exp(-(((t - l - 0.18 * role) / 0.058) ** 2))
                for l in (1.33, 4.68, 8.4, 11.9, 13.33, 16.74, 19.8, 22.9, 25.59)
            )
            pivot = [cx, cy + 0.25 * s, -38]
            nod = 0.043 * math.sin(3.6 * t + role) + 0.029 * op
            turn = 0.059 * math.sin(2.31 * t + role) + 0.054 * math.tanh((dt - 0.7) * 3)
            rot = Rotation.from_euler(
                "xyz", [nod, turn, 0.024 * math.sin(t * 2.1 + role)]
            ).as_matrix()
            p += ((p - pivot) @ (rot - np.eye(3)).T) * weight[:, None]
            p[:, 1] += (
                gauss(x, y, cx, cy + 0.79 * s, s * 0.72, 0.44 * s)
                * s
                * 0.011
                * math.sin(t * 3.2 + role)
            )
        if self.i == 0:
            hand = gauss(x, y, 480, 369, 54, 155)
            p[:, 1] -= hand * 17 * math.sin(t * 2.3)
            p[:, 0] += hand * 4 * math.cos(t * 2.3)
        if self.i == 3:
            p[:, 1] -= gauss(x, y, 552, 448, 118, 98) * 15 * math.tanh(dt * 2.4)
        if self.i == 7:
            p[:, 0] += gauss(x, y, 557, 301, 82, 380) * 18 * math.tanh(dt * 1.8)
        self.buf.write(p)
        self.tex.use()
        fb.clear()
        shader["zoom"].value = zoom + dt * 0.012
        shader["move"].value = (0.009 * math.sin(t * 1.6), 0.008 * math.sin(t * 2.1))
        self.vao.render()
        return fb.read()
