"""EP00 · diseño sonoro cinematográfico (stem independiente, procedural, sin muestras de terceros ni servicios de pago).

    python3 scripts/ep00_sonido.py plans/ep00/ep00_prologo.json output/ep00/animatic_v2/stems

Lee los segmentos reales del episodio (episodio.json, duraciones ya ajustadas a la voz) y genera:
  ambiente_sfx.wav        estéreo 48 kHz, -30 LUFS integrados (lecho bajo la voz a -16)
  sonido_cues.json        hoja de cues por plano (función, material sonoro, sincronías, convenciones)
  mezcla_revision_sonido.mp4  máster + voz + ambiente con ducking (sólo revisión; la mezcla final se decide después)
La música queda como hueco (null). Convenciones sonoras declaradas: el latido embrionario no es audible en la realidad;
su sonido aquí es una convención (como el color), igual que los «tics» de la pérdida de metilación.
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
SR = 48000
RNG = np.random.default_rng(2026)


def _lp(x, f, o=2): return sosfilt(butter(o, f, "low", fs=SR, output="sos"), x, axis=0)
def _bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], "band", fs=SR, output="sos"), x, axis=0)
def _hp(x, f, o=2): return sosfilt(butter(o, f, "high", fs=SR, output="sos"), x, axis=0)


def _env(n, a=0.4, r=0.6):
    e = np.ones(n); na, nr = min(n // 2, int(a * SR)), min(n // 2, int(r * SR))
    if na: e[:na] = np.linspace(0, 1, na) ** 2
    if nr: e[-nr:] = np.linspace(1, 0, nr) ** 2
    return e


def drone(d, f0, amp=0.2, det=0.4):
    t = np.arange(int(d * SR)) / SR; out = np.zeros((len(t), 2))
    for k, (m, g) in enumerate(((1, 1.0), (1.5, 0.45), (2, 0.3), (3, 0.12))):
        for c, sg in enumerate((-1, 1)):
            out[:, c] += g * np.sin(2 * np.pi * (f0 * m + sg * det * 0.5) * t + k) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * t + k + c))
    return out * amp / 1.9


def ruido(d, lo, hi, amp=0.1):
    n = int(d * SR); x = RNG.normal(size=(n, 2)); return _bp(x, lo, hi) * amp


def granos(d, dens=6.0, lo=300, hi=1800, amp=0.12):
    """Textura celular: microeventos húmedos (ruido filtrado muy corto) dispersos."""
    n = int(d * SR); out = np.zeros((n, 2))
    for _ in range(int(d * dens)):
        i = RNG.integers(0, max(1, n - 4000)); L = int(RNG.uniform(0.02, 0.09) * SR)
        g = _bp(RNG.normal(size=L), RNG.uniform(lo, hi * 0.6), hi) * np.hanning(L) * RNG.uniform(0.4, 1.0)
        pan = RNG.uniform(0.2, 0.8); out[i:i + L, 0] += g * (1 - pan); out[i:i + L, 1] += g * pan
    return out * amp


def latido(d, bpm=150.0, amp=0.25, fase=0.0):
    """Convención sonora (el corazón embrionario no se oye): pulso grave y suave, sincronizado con `beat`."""
    n = int(d * SR); out = np.zeros(n); per = 60.0 / bpm; L = int(0.16 * SR); t = np.arange(L) / SR
    th = np.sin(2 * np.pi * 52 * t) * np.exp(-t / 0.045) + 0.35 * np.sin(2 * np.pi * 78 * t) * np.exp(-t / 0.03)
    k = fase
    while k * SR < n - L:
        i = int(k * SR); out[i:i + L] += th; k += per
    return np.stack([out, out], 1) * amp


def pulsos(d, tiempos, f=880.0, amp=0.12, dec=0.5, jit=0.0):
    n = int(d * SR); out = np.zeros((n, 2)); L = int(dec * 4 * SR); t = np.arange(L) / SR
    for j, tt in enumerate(tiempos):
        i = int(tt * SR)
        if i >= n: continue
        ff = f * (1 + jit * RNG.uniform(-1, 1)); x = (np.sin(2 * np.pi * ff * t) + 0.3 * np.sin(2 * np.pi * ff * 2.01 * t)) * np.exp(-t / dec)
        x *= np.minimum(1, t / 0.004); m = min(L, n - i); pan = 0.5 + 0.3 * np.sin(j * 1.7)
        out[i:i + m, 0] += x[:m] * (1 - pan) * amp; out[i:i + m, 1] += x[:m] * pan * amp
    return out


def brillo(d, dens=3.0, amp=0.05, notas=(1047, 1175, 1319, 1568, 1760), crece=True):
    """Convención: la señal química como destellos tonales suaves (más densos hacia el final del plano)."""
    n = int(d * SR); out = np.zeros((n, 2)); m = int(d * dens)
    for j in range(m):
        u = RNG.uniform() ** (0.6 if crece else 1.0); tt = (1 - u) * d if crece else u * d
        tt = d - (1 - tt / d) * d if crece else tt
        L = int(1.2 * SR); t = np.arange(L) / SR; f = RNG.choice(notas)
        x = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.35) * np.minimum(1, t / 0.03)
        i = int(min(tt, d - 0.1) * SR); mm = min(L, n - i); pan = RNG.uniform(0.15, 0.85)
        out[i:i + mm, 0] += x[:mm] * (1 - pan); out[i:i + mm, 1] += x[:mm] * pan
    return out * amp


def soplo(d, t0, dur=0.9, amp=0.2):
    n = int(d * SR); out = np.zeros((n, 2)); L = int(dur * SR); x = RNG.normal(size=(L, 2))
    fc = np.linspace(300, 3000, L)
    y = np.stack([_bp(x[:, c], 400, 2600) for c in range(2)], 1) * (np.sin(np.linspace(0, np.pi, L)) ** 2)[:, None]
    i = int(t0 * SR); m = max(0, min(L, n - i)); out[i:i + m] += y[:m] * amp
    return out


def oleaje(d, f0=41.2, amp=0.25):
    """Crescendo grave del título académico."""
    x = drone(d, f0, amp); return x * (np.linspace(0, 1, len(x)) ** 1.5)[:, None]


def reverb(x, seg=2.2, wet=0.28):
    L = int(seg * SR); t = np.arange(L) / SR
    ir = np.stack([RNG.normal(size=L) * np.exp(-t / (seg / 5)) for _ in range(2)], 1); ir /= np.sqrt((ir ** 2).sum(0))
    y = np.stack([fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in range(2)], 1)
    return x * (1 - wet) + _lp(y, 5000) * wet


# ---------------------------------------------------------------------------------------------- por plano
def plano(sid, d, s):
    """Devuelve (audio estéreo, descripción del cue). Raíz tonal común en La (55 Hz) para continuidad."""
    if sid == "T00":
        return oleaje(d) + ruido(d, 60, 300, 0.05), "Título académico: crescendo grave (41 Hz) y aire; sin identidad sonora corporativa"
    if sid in ("P01", "P02", "P06a"):
        x = drone(d, 55, 0.16) + ruido(d, 50, 380, 0.07) + latido(d, 150, 0.22)
        return x, "Embrión: lecho cálido (55 Hz) + líquido amniótico (ruido grave) + latido a 150 lpm (CONVENCIÓN sonora)"
    if sid in ("P03", "P07"):
        mk = (s.get("mechanism") or {}).get("params", {}); ton = [t for t in mk.get("t_on", []) if t > 0.05]
        x = drone(d, 55 if sid == "P03" else 46.2, 0.15) + ruido(d, 80, 600, 0.04) + soplo(d, 0.3, 1.2, 0.12)
        x += pulsos(d, ton, 660 if sid == "P03" else 392, 0.1, 0.6)
        return x, ("Corte: revelado (soplo), lecho; un tono por cada CGP que aparece" if sid == "P03" else
                   "Hipótesis: lecho más grave y tenso (Fa♯); tonos menores para las CGP ectópicas; sin resolución")
    if sid in ("P04", "P08"):
        x = drone(d, 110, 0.08) + granos(d, 7, amp=0.1) + ruido(d, 200, 900, 0.025)
        if sid == "P04": x += soplo(d, 0.0, 0.9, 0.22)
        if sid == "P08":
            f = np.ones(len(x)); nf = int(2.0 * SR); f[-nf:] = np.linspace(1, 0, nf) ** 2; x *= f[:, None]
            x += pulsos(d, [d - 2.2], 110, 0.18, 1.4)
        return x, "Escala celular: textura húmeda de microeventos + lecho (110 Hz)" + (" · cierre: se apaga, nota grave final" if sid == "P08" else " · entrada con soplo (zoom a través)")
    if sid == "P05a":
        mk = s["mechanism"]["params"]
        return reverb(drone(d, 55, 0.12) + ruido(d, 40, 200, 0.05) + pulsos(d, mk["t_on"], 880, 0.08, 0.8), 3.5, 0.4), \
            "Origen: espacio lejano (reverberación larga), tonos suaves cuando aparecen las CGP (posición inferida)"
    if sid == "P05b":
        return drone(d, 110, 0.07) + granos(d, 5, amp=0.08) + brillo(d, 4.5, 0.05), \
            "Modelo animal: textura celular + destellos tonales crecientes = señal química (CONVENCIÓN)"
    if sid == "P05c":
        from studio.cine3d.mechanisms import c1_desmetilacion
        p = s["mechanism"]["params"]; prev = None; tics = []
        for k in range(int(d * 48)):
            t = k / 48; n = len(c1_desmetilacion(p, t, {"c1", "metil"})["metil"])
            if prev is not None and n < prev: tics.append(t)
            prev = n
        return drone(d, 82.4, 0.08) + ruido(d, 100, 500, 0.03) + pulsos(d, tics, 1320, 0.035, 0.12, jit=0.15), \
            f"Núcleo: lecho íntimo; {len(tics)} «tics» al perderse las marcas de metilación (CONVENCIÓN, sincronizados)"
    if sid == "P06b":
        return drone(d, 220, 0.05) + ruido(d, 2000, 7000, 0.012) + pulsos(d, [0.4], 1760, 0.05, 0.9), "Laboratorio: aire limpio, agudo y frío; un tono de vidrio"
    if sid == "P06c":
        return drone(d, 49, 0.12) + ruido(d, 50, 300, 0.05), "Otra especie: mismo lecho embrionario, raíz distinta (Sol) para diferenciarlo del humano"
    if sid == "P06d":
        x = drone(d, 55, 0.07) + drone(d, 77.8, 0.05)  # tritono: sin resolver
        return reverb(x + ruido(d, 300, 1200, 0.015), 3.0, 0.45), "No se conoce: intervalo de tritono sin resolver, espacio vacío"
    return drone(d, 55, 0.1), "lecho"


def main(plan_f, st):
    st = Path(st); ep = json.loads((st / "episodio.json").read_text(encoding="utf-8"))
    plan = json.loads(Path(plan_f).read_text(encoding="utf-8")); S = {s["id"]: s for s in plan["shots"]}
    T = ep["duracion_s"]; N = int(round(T * SR)); mix = np.zeros((N + SR, 2)); cues = []; xf = 0.5
    for g in ep["segmentos"]:
        d = g["dur"] + xf; x, desc = plano(g["id"], d, S[g["id"]])
        x = x * _env(len(x), xf, xf)[:, None]; i = int(g["inicio"] * SR); m = min(len(x), len(mix) - i)
        mix[i:i + m] += x[:m]
        cues.append({"plano": g["id"], "inicio": g["inicio"], "dur": g["dur"], "sonido": desc})
    mix = _hp(mix[:N], 28)
    tmp = st / ".amb_raw.wav"; sf.write(tmp, mix.astype(np.float32), SR, subtype="FLOAT")
    from ep00_render import loudnorm, sha
    ln = loudnorm(tmp, st / "ambiente_sfx.wav", I=-30, TP=-6, LRA=11); tmp.unlink()
    # mezcla de revisión: ducking del ambiente bajo la voz (−5 dB, ataque 80 ms, liberación 400 ms)
    v, _ = sf.read(st / "narracion.wav", dtype="float32"); a, _ = sf.read(st / "ambiente_sfx.wav", dtype="float32")
    v = v if v.ndim == 1 else v.mean(1); n = min(len(v), len(a)); v, a = v[:n], a[:n]
    w = int(0.05 * SR); rms = np.sqrt(np.convolve(v ** 2, np.ones(w) / w, "same")); on = (rms > 0.01).astype(float)
    g = np.empty(n); cur = 0.0
    for i in range(0, n, 480):
        tgt = on[i]; k = 1 - np.exp(-0.01 / (0.08 if tgt > cur else 0.4)); cur += (tgt - cur) * k; g[i:i + 480] = cur
    duck = 1 - (1 - 10 ** (-5 / 20)) * g
    m2 = np.stack([v, v], 1) + a * duck[:, None]
    sf.write(st / ".mix.wav", m2.astype(np.float32), SR, subtype="FLOAT")
    loudnorm(st / ".mix.wav", st / ".mix_n.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(st / "master_limpio.mp4"), "-i", str(st / ".mix_n.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest",
                    str(st / "mezcla_revision_sonido.mp4")], check=True)
    for f in (".mix.wav", ".mix_n.wav"): (st / f).unlink()
    hoja = {"episodio": ep["episodio"], "musica": None, "nota": "procedural, sin muestras de terceros; latido y tics = convenciones sonoras",
            "ambiente_sfx": {"archivo": "ambiente_sfx.wav", "sha256": sha(st / "ambiente_sfx.wav"), "objetivo_LUFS": -30,
                             "medido_entrada": {k: ln[k] for k in ("input_i", "input_tp")}},
            "ducking": "−5 dB bajo la voz (ataque 80 ms, liberación 400 ms) sólo en la mezcla de revisión", "cues": cues}
    (st / "sonido_cues.json").write_text(json.dumps(hoja, indent=1, ensure_ascii=False), encoding="utf-8")
    ep["stems"]["sfx"] = {"archivo": "ambiente_sfx.wav", "sha256": hoja["ambiente_sfx"]["sha256"], "cues": "sonido_cues.json"}
    (st / "episodio.json").write_text(json.dumps(ep, indent=1, ensure_ascii=False), encoding="utf-8")
    return hoja


if __name__ == "__main__":
    h = main(sys.argv[1], sys.argv[2]); print(json.dumps([c["plano"] + ": " + c["sonido"][:70] for c in h["cues"]], ensure_ascii=False, indent=0))
