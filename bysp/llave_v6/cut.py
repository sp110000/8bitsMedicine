from lens import frame, H, W
import numpy as np, cv2, math, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

cv2.setNumThreads(2)
rng = np.random.default_rng(704)
plates = {
    i: cv2.resize(cv2.imread(f"out/p{i}.png"), (W, H), interpolation=cv2.INTER_CUBIC)
    for i in (0, 3, 5, 7)
}


def bg(i):
    img = plates[7].copy() if i != 2 else cv2.flip(plates[7], 1)
    img = cv2.GaussianBlur(cv2.resize(img, (90, 160)), (13, 13), 4)
    img = cv2.resize(img, (W, H))
    halo = np.zeros_like(img)
    for j in range(35):
        x = int(rng.choice([75, 1005]) + rng.normal() * 60)
        y = rng.integers(H)
        cv2.circle(
            halo,
            (x, int(y)),
            int(rng.uniform(4, 34)),
            (19, 65, 133) if x < 300 else (89, 56, 12),
            -1,
        )
    return cv2.addWeighted(img, 0.92, cv2.GaussianBlur(halo, (31, 31), 7), 0.66, 0)


background = [bg(i) for i in range(3)]
Y, X = np.mgrid[-1:1:320j, -1:1:180j]
vignette = cv2.resize(np.clip(1.07 - 0.29 * X**2 - 0.32 * Y**2, 0.38, 1), (W, H))
vig = cv2.merge([vignette.astype("f")] * 3)
noise = [rng.integers(0, 11, (H, W), dtype=np.uint8) for i in range(8)]
card = Image.new("RGB", (W, H), (6, 10, 13))
d = ImageDraw.Draw(card)
for h, txt, sz in [
    (528, "B Y S P   S T U D I O S", 24),
    (635, "L A   L L A V E", 78),
    (750, "S A N T I A G O   P O L O", 20),
]:
    d.text(
        (540, int(h * 1.5)),
        txt,
        font=ImageFont.truetype(
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
            int(sz * 1.5),
        ),
        anchor="mm",
        fill=(233, 193, 136),
    )
card = np.asarray(card)[:, :, ::-1].copy()
shots = [
    (0, 0, 1.19, 0, 0.0),
    (0.85, 2, 0.189, 1.16, -0.002),
    (2.98, 3),
    (4.15, 1, 0.18, -1.06, 0.0),
    (7.16, 0, 0.93, 0.07, 0.31),
    (7.97, 2, 0.174, 1.09, -0.006),
    (11.25, 1, 0.167, -1.2, 0),
    (12.79, 0, 0.9, -0.23, 0.38),
    (14.52, 5),
    (16.6, 2, 0.177, 0.80, -0.004),
    (18.56, 5),
    (20.49, 1, 0.18, -1.07, 0.0),
    (24.51, 7),
    (25.36, 2, 0.166, 1.23, -0.004),
    (26.67, 7),
    (27.6, 9),
]


# Persistent drops, warm highlight rolloff and cool blue shadows.
drops = rng.uniform(0, 1, (119, 3))
tone = np.arange(256, dtype="f")
grade = np.stack(
    [
        np.interp(tone, [0, 20, 75, 162, 255], curve)
        for curve in (
            [6, 22, 78, 151, 231],
            [4, 19, 77, 162, 247],
            [2, 16, 77, 172, 249],
        )
    ],
    axis=-1,
).astype("uint8")[None]


def render(k):
    t = k / 24
    start, i, *args = max(sh for sh in shots if sh[0] <= t)
    dt = t - start
    if i == 9:
        return cv2.convertScaleAbs(card, alpha=min(1, dt * 3, (31 - t) * 2))
    if i >= 3:
        z = 1.04 + 0.052 * dt
        a = cv2.warpAffine(plates[i], cv2.getRotationMatrix2D((540, 862), 0, z), (W, H))
    else:
        width, angle, z = args
        pix = frame(
            k,
            i,
            width * (1 - 0.038 * dt),
            angle + 0.035 * math.sin(t * 1.7),
            z + 0.002 * math.sin(t * 2),
        )
        a = background[i].copy()
        cv2.copyTo(np.ascontiguousarray(pix[:, :, :3]), pix[:, :, 3], a)
        a = cv2.GaussianBlur(a, (5, 5), 1.13)
    if i < 3:
        # edge softness and a thin lens bloom around clipped practicals
        low = cv2.resize(a, (180, 320), interpolation=cv2.INTER_AREA)
        glint = cv2.GaussianBlur(cv2.subtract(low, (88, 89, 83, 0)), (17, 17), 4)
        a = cv2.addWeighted(a, 1, cv2.resize(glint, (W, H)), 0.32, 0)
    for x0, y0, depth in drops:
        vel = 920 + 2100 * depth
        x = int((W * x0 - t * vel * 0.044) % W)
        y = int(((H + 120) * y0 + t * vel) % (H + 120)) - 110
        n = int(vel * 0.024)
        col = (64, 60, 56) if depth > 0.76 else (39, 37, 35)
        cv2.line(a, (x, y), (x - int(n * 0.044), y + n), col, 1, cv2.LINE_AA)
    a = cv2.LUT(a, grade)
    a = cv2.multiply(a, vig, dtype=cv2.CV_8U)
    a = cv2.addWeighted(a, 1, cv2.cvtColor(noise[k % 8], cv2.COLOR_GRAY2BGR), 0.43, -2)
    return cv2.convertScaleAbs(a, alpha=min(1, t * 4, max(0.0, (27.6 - t) * 4)))


if "test" in sys.argv:
    cv2.imwrite(
        "/tmp/s6.jpg",
        np.vstack(
            [
                np.hstack([cv2.resize(render(k), (151, 268)) for k in row])
                for row in [[14, 42, 116, 235, 332], [374, 414, 527, 623, 649]]
            ]
        ),
    )
else:
    pipe = subprocess.Popen(
        "ffmpeg -loglevel error -y -f rawvideo -pix_fmt bgr24 -s 1080x1920 -r 24 -i - -i take6/mix.wav -i La-Llave-V6.srt -map 0:v -map 1:a -map 2:s -c:s mov_text -metadata:s:s:0 language=spa -c:v libx264 -threads 4 -preset veryfast -crf 17 -pix_fmt yuv420p -af volume=1dB -c:a aac -b:a 192k -movflags +faststart La-Llave-V6.mp4".split(),
        stdin=subprocess.PIPE,
    )
    for k in range(744):
        pipe.stdin.write(render(k).tobytes())
        if k % 100 == 0:
            print(k, flush=True)
    pipe.stdin.close()
    assert pipe.wait() == 0
