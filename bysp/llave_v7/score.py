import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt

mix, sr = sf.read("take6/mix.wav")
t = np.arange(len(mix)) / sr
for start, notes in [
    (0, [50, 57, 65]),
    (4.28, [46, 53, 62]),
    (8.86, [43, 50, 58]),
    (11.07, [38, 45, 52]),
    (15.78, [46, 53, 62]),
    (19.35, [45, 52, 61]),
    (23.9, [40, 47, 53]),
    (27.61, [38, 45, 53, 64]),
]:
    x = t[: min(6 * sr, len(t) - int(start * sr))]
    for j, n in enumerate(notes):
        f = 440 * 2 ** ((n - 69) / 12)
        for c in range(2):
            y = x - 0.063 * j - 0.004 * c
            angle = 2 * np.pi * f * y
            hammer = sum(
                np.sin(angle * k * (1 + 0.00013 * k * k))
                * np.exp(-np.maximum(y, 0) * (0.85 + 0.39 * k))
                / k**1.35
                for k in (1, 2, 3, 4)
            )
            strings = np.sin(
                angle * 2 * (1 + 0.0015 * c) + 0.07 * np.sin(32 * x)
            ) + 0.42 * np.sin(angle * 3.002)
            env = np.minimum(1, np.maximum(0, y) * 175) * np.clip((x[-1] - x) * 2, 0, 1)
            mix[int(start * sr) : int(start * sr) + len(x), c] += env * (
                0.027 * hammer + 0.006 * strings * np.sin(np.pi * x / x[-1]) ** 2
            )
sf.write("scene7/mix.wav", mix, sr)
