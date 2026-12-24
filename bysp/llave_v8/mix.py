"""Build a shot timeline from the actual takes. Dialogue never leaves the working directory."""

from pathlib import Path
import json, soundfile as sf, numpy as np, math, re
from scipy.signal import butter, sosfilt, resample_poly

d = Path("scene8")
lines = [l.split(" ", 2) for l in (d / "guion.txt").read_text().strip().splitlines()]
sr = 44100
length = np.array([sf.info(d / f"voices/{i}.wav").duration for i in range(len(lines))])
pad = np.array([0.38 + min(len(text) * 0.003, 0.25) for _, _, text in lines])
for i in (
    1,
    5,
    7,
    9,
    12,
    14,
    17,
    20,
    26,
    28,
    31,
    41,
    43,
    48,
    50,
    54,
    57,
    61,
    64,
    67,
    70,
    71,
    74,
    79,
    84,
    89,
    94,
    96,
    100,
    105,
    110,
    113,
    116,
):
    pad[i] += 0.74
pad += np.maximum(0, 1.8 - length - pad)
pad *= max(1.0, (362 - length.sum()) / pad.sum())
pad[-1] += 3.2
timeline = []
t = 0
srt = []
ass = (
    Path("scene8/estilo.ass")
    .read_text()
    .split("Dialogue:")[0]
    .replace("Narrow,68", "Narrow,64")
)


def stamp(t, sub=False):
    k = round(t * (1000 if sub else 100))
    secs, frac = divmod(k, 1000 if sub else 100)
    return (
        f"00:{secs//60:02}:{secs%60:02},{frac:03}"
        if sub
        else f"0:{secs//60:02}:{secs%60:02}.{frac:02}"
    )


for i, (im, who, words) in enumerate(lines):
    lead = min(0.46, pad[i] * 0.38)
    a = t + lead
    b = a + length[i]
    end = math.ceil((t + length[i] + pad[i]) * 24) / 24
    ev = json.load(open(d / f"voices/{i}.json"))
    timeline.append(dict(shot=int(im), who=who, start=t, voice=a, end=end, events=ev))
    t = end
    phrases = [words]
    if len(words) > 49:
        spaces = [m.start() for m in re.finditer(" ", words)]
        at = min(
            spaces,
            key=lambda j: abs(j - len(words) / 2) - (6 if words[j - 1] in ",.;" else 0),
        )
        phrases = [words[:at], words[at + 1 :]]
    for j, line in enumerate(phrases):
        l = a + (b - a) * j / len(phrases)
        h = a + (b - a) * (j + 1) / len(phrases)
        if j == len(phrases) - 1:
            h = min(t - 0.03, h + 0.21)
        ass += f"Dialogue: 1,{stamp(l)},{stamp(h)},Line,,0,0,0,,{line.upper()}\n"
        srt.append(f"{len(srt)+1}\n{stamp(l,True)} --> {stamp(h,True)}\n{line}\n")
ass += f"Dialogue: 0,0:00:00.00,{stamp(t)},Logo,,0,0,0,,BySP Studios\n"
ass += f"Dialogue: 1,{stamp(t-3.12)},{stamp(t)},End,,0,0,0,,{{\\fad(450,640)\\pos(960,470)}}LA LLAVE\n"
(d / "dialogo.ass").write_text(ass)
Path("La-Llave-V8.srt").write_text("\n".join(srt))
(d / "montaje.json").write_text(json.dumps(timeline, ensure_ascii=False))
print("Duración", t, flush=True)
mix = np.zeros((round(t * sr), 2), dtype="f")
rng = np.random.default_rng(777)


def add(at, y, g=1, pan=0):
    j = round(at * sr)
    stop = min(len(mix), j + len(y))
    if j >= stop:
        return
    mix[j:stop, 0] += g * (1 - pan) * y[: stop - j]
    mix[j:stop, 1] += g * (1 + pan) * y[: stop - j]


def note(at, key, vol, dur, pan, strings=False):
    x = np.arange(int(sr * dur)) / sr
    f = 440 * 2 ** ((key - 69) / 12)
    ph = 2 * np.pi * f * x
    if strings:
        y = (
            np.sin(ph + 0.08 * np.sin(x * 31))
            + 0.34 * np.sin(2.004 * ph)
            + 0.17 * np.sin(3.002 * ph)
        ) * np.sin(np.pi * x / dur) ** 1.6
    else:
        y = (
            (
                np.sin(ph)
                + 0.4 * np.sin(2.001 * ph)
                + 0.16 * np.sin(3.007 * ph)
                + 0.1 * np.sin(4.013 * ph)
            )
            * np.minimum(1, 200 * x)
            * np.exp(-5 * x / dur)
        )
    add(at, y, vol, pan)
    add(at + 0.113, y, vol * 0.21, -pan)


def foley(at, kind):
    x = np.arange(sr * 2) / sr
    noise = rng.normal(size=len(x))
    if kind == "key":
        y = (
            sum(
                np.sin(2 * np.pi * x * f) * np.exp(-x * k)
                for f, k in [(1490, 15), (2710, 9), (3526, 6)]
            )
            * 0.033
        )
    elif kind == "tap":
        y = (
            0.18 * np.sin(2 * np.pi * x * 116)
            + 0.1 * np.sin(2 * np.pi * x * 77)
            + 0.022 * noise
        ) * np.exp(-x * 24)
    else:
        y = (
            0.009
            * sosfilt(
                butter(2, [1200, 6200], fs=sr, output="sos", btype="bandpass"), noise
            )
            * np.exp(-(((x - 0.24) / 0.18) ** 2))
        )
    add(at, y * np.minimum(1, x * 500), 1, 0.22)


for i, sh in enumerate(timeline):
    a = sh["voice"]
    actor = sh["who"]
    at = sh["start"]
    y, rate = sf.read(d / f"voices/{i}.wav")
    y = resample_poly(y, sr, rate)
    y = sosfilt(
        butter(2, 78 if actor != "L" else 64, btype="high", fs=sr, output="sos"), y
    )
    y = np.tanh(y * 0.116 / (0.001 + y.std()))
    pan = {"L": 0.06, "I": -0.055, "R": 0.022}[actor]
    gain = 0.83 if i in [7, 12, 22, 71, 98, 104, 111, 116] else 1
    add(a, y, gain, pan)
    for off, amount in [(0.028, 0.054), (0.047, 0.036), (0.071, 0.026), (0.112, 0.018)]:
        add(a + off, y, gain * amount, -pan * 4)
    if i in [0, 30, 41, 44, 95]:
        foley(a + 0.045, "key")
    if sh["shot"] in [19, 21, 22, 25, 26, 34]:
        foley(at, "paper")
    if i == 6:
        for shift in [0.04, 0.4, 0.85]:
            foley(sh["end"] - 1.07 + shift, "tap")
    if i in [8, 29, 97]:
        foley(at + 0.16, "tap")
    if i in [
        0,
        3,
        7,
        10,
        12,
        18,
        21,
        25,
        29,
        34,
        38,
        43,
        47,
        50,
        54,
        57,
        62,
        66,
        70,
        72,
        77,
        82,
        85,
        89,
        92,
        96,
        99,
        103,
        107,
        110,
        113,
        115,
    ]:
        chords = (
            [(38, 45, 53, 64), (34, 41, 50, 57), (31, 43, 50, 58), (33, 45, 52, 61)]
            if i < 98
            else [
                (41, 48, 57, 60),
                (36, 43, 52, 60),
                (34, 41, 50, 57),
                (41, 48, 53, 57),
            ]
        )
        chord = chords[(i // 3) % 4]
        for j, k in enumerate(chord):
            note(at + j * 0.19, k, 0.018 if j < 2 else 0.011, 5, 0.14 * (-1) ** j)
            note(at + j * 0.22, k + 12, 0.009, 8, 0.2 * (-1) ** (j + 1), True)
        if i >= 99 or i in [0, 12, 29, 70, 82]:
            note(at + 2.25, chord[-1] + 5, 0.016, 4, 0.16)
for i in range(0, len(mix), sr):
    n = min(sr, len(mix) - i)
    mix[i : i + n] += rng.normal(0, 0.00085, (n, 2))
mix[-sr:] *= np.linspace(1, 0, sr)[:, None]
sf.write(d / "mezcla.wav", 0.93 * np.tanh(mix), sr)
