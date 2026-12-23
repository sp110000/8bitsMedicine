import numpy as np, soundfile as sf, json, subprocess
from scipy.signal import butter, sosfilt

rng = np.random.default_rng(88)
sr = 48000
t = np.arange(31 * sr) / sr


def noise(lo, hi, n):
    return sosfilt(
        butter(2, [lo, hi], fs=sr, btype="bandpass", output="sos"), rng.normal(size=n)
    )


mix = np.array(
    [
        noise(1200, 10000, len(t)) * 0.011 + noise(100, 900, len(t)) * 0.027
        for _ in range(2)
    ]
)
for f in [55, 82.41, 110.25, 164.81, 220.4]:
    mix += 0.017 * np.sin(6.283185 * t * f) * np.sin(t * 0.23 + f) ** 2
for start, f, amp, decay in [
    (0, 110, 0.15, 2),
    (3.55, 2080, 0.045, 6),
    (7.35, 233, 0.06, 1),
    (10.54, 48, 0.22, 1.7),
    (15.4, 665, 0.04, 1),
    (20.45, 46, 0.16, 1),
    (24.15, 98, 0.28, 8),
    (24.55, 88, 0.23, 9),
    (25.04, 86, 0.29, 9),
    (27.6, 42, 0.25, 1),
    (27.61, 1300, 0.08, 15),
]:
    x = t[: sr * 3]
    mix[:, int(start * sr) : int(start * sr) + len(x)] += (
        amp
        * (np.sin(x * f * 6.283185) + noise(200, 4500, len(x)) * np.exp(-x * 38))
        * np.exp(-x * decay)
        * np.minimum(1, x * 500)
    )
env = np.zeros((31 * 24, 2))


def stamp(s):
    return "00:00:%02d,%03d" % (int(s), round(s * 1000) % 1000)


with open("La-Llave-V6.srt", "w") as sub:
    for i, (start, role, line) in enumerate(json.load(open("key.json"))):
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-i",
                f"take6/{i}.wav",
                "-af",
                "highpass=f=72,equalizer=f=270:t=q:w=1:g=-1.7,equalizer=f=3200:t=q:w=1.2:g=1.4,acompressor=threshold=0.11:ratio=2.1:attack=13:release=130,lowpass=f=9850",
                "-ar",
                "48000",
                f"take6/d{i}.wav",
            ],
            check=True,
        )
        a, _ = sf.read(f"take6/d{i}.wav")
        a *= [0.102, 0.099, 0.103, 0.098, 0.095, 0.1, 0.076][i] / a.std()
        j = int(sr * start)
        for c in range(2):
            for d, k in [
                (0, 1),
                (0.021 + 0.004 * c, 0.065),
                (0.063 + 0.011 * c, 0.045),
            ]:
                h = j + int(sr * d)
                mix[c, h : h + len(a)] += a * k
        for h in range(0, len(a) - 1999, 2000):
            env[round(start * 24) + h // 2000, role] = min(
                1, np.sqrt(a[h : h + 2000].std() * 4)
            )
        print(
            i + 1,
            stamp(start) + " --> " + stamp(start + len(a) / sr),
            line,
            "",
            sep="\n",
            file=sub,
        )
mix *= np.clip((31 - t) * 1.4, 0, 1) * np.minimum(1, t * 4)
sf.write("take6/mix.wav", 0.94 * np.tanh(mix.T), sr)
np.save("take6/env", env)
