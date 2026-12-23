from perform import timeline, frame, W, H
import subprocess, time

duration = timeline[-1]["end"]
total = round(duration * 24)
start = time.monotonic()
pipe = subprocess.Popen(
    [
        "ffmpeg",
        "-y",
        "-nostdin",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-s",
        f"{W}x{H}",
        "-r",
        "24",
        "-pix_fmt",
        "rgb24",
        "-i",
        "-",
        "-i",
        "scene8/mezcla.wav",
        "-vf",
        f"ass=scene8/dialogo.ass,fade=t=out:st={duration-1}:d=1",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "veryfast",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-af",
        "volume=1.5dB",
        "-movflags",
        "+faststart",
        "La-Llave-V8.mp4",
    ],
    stdin=subprocess.PIPE,
)
j = 0
for k in range(total):
    while k >= round(timeline[j]["end"] * 24):
        j += 1
    pipe.stdin.write(frame(j, k / 24))
    if k % 240 == 0:
        print(k, total, round(time.monotonic() - start, 1), flush=True)
pipe.stdin.close()
assert pipe.wait() == 0
