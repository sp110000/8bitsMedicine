from stage import *
import subprocess, sys

stages = [Stage(i) for i in range(8)]
cuts = [
    (0, 0, 1.037),
    (3.66, 2, 1.045),
    (7.68, 1, 1.04),
    (11.40, 4, 1.045),
    (14.79, 3, 1.045),
    (17.59, 5, 1.055),
    (20.9, 2, 1.135),
    (24.36, 6, 1.05),
    (26.77, 7, 1.045),
]


def render(k):
    t = k / 24
    start, i, z = max(c for c in cuts if c[0] <= t)
    return stages[i].draw(t, t - start, z)


if "test" in sys.argv:
    frames = [
        np.frombuffer(render(k), np.uint8).reshape(H, W, 3)
        for k in [20, 54, 114, 253, 320, 375, 412, 655]
    ]
    cv2.imwrite(
        "/tmp/seq7.jpg",
        np.vstack(
            [
                np.hstack([cv2.resize(f, (320, 180)) for f in frames[j : j + 4]])
                for j in [0, 4]
            ]
        )[:, :, ::-1],
    )
else:
    pipe = subprocess.Popen(
        "ffmpeg -y -loglevel error -f rawvideo -s 1920x1080 -r 24 -pix_fmt rgb24 -i - -i scene7/mix.wav -vf ass=v7/captions.ass,fade=t=out:st=30.3:d=0.7 -c:v libx264 -preset veryfast -threads 5 -crf 17 -pix_fmt yuv420p -af volume=1dB -c:a aac -b:a 192k -movflags +faststart La-Llave-V7.mp4".split(),
        stdin=subprocess.PIPE,
    )
    for k in range(744):
        pipe.stdin.write(render(k))
        if k % 120 == 0:
            print(k, flush=True)
    pipe.stdin.close()
    assert pipe.wait() == 0
