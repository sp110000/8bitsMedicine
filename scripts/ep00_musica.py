"""EP00 · música original (stem independiente). Deriva de la identidad musical de la apertura (motivo re–la–fa–sol–la → re).

    python3 scripts/ep00_musica.py <stems>     → musica.wav (estéreo 48 kHz, −28 LUFS: lecho bajo la voz)
Armonía por plano (episodio.json): re menor contemplativo; plano de incertidumbre (P06d) suspendido y sin resolver;
cadencia final a re mayor. Síntesis propia (cuerdas, trompa, arpa), sin muestras de terceros ni servicios de pago.
"""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "scripts"))
from apertura_cine_render import _hz, _lp, SR
ACORDES = [["D2", "A2", "D3", "F3"], ["A#1", "F2", "A#2", "D3"], ["F2", "C3", "F3", "A3"], ["C2", "G2", "C3", "E3"],
           ["G2", "D3", "G3", "A#3"], ["D2", "A2", "D3", "F3"], ["A1", "E2", "A2", "C#3"]]
ESPECIAL = {"P06d": ["D2", "G#2", "D3", "G3"], "T00": ["D2", "A2", "D3"]}

def main(st):
    st = Path(st); ep = json.loads((st / "episodio.json").read_text(encoding="utf-8"))
    T = ep["duracion_s"] + 4.0; n = int(T * SR); t = np.arange(n) / SR; out = np.zeros((n, 2)); rng = np.random.default_rng(16)
    def env(t0, d, a, r):
        u = t - t0; return np.clip(u / a, 0, 1) * np.clip((t0 + d + r - t) / r, 0, 1) * (u > 0)
    def cuerdas(notas, t0, d, amp, pan=0.0):
        i0, i1 = max(0, int((t0 - 0.1) * SR)), min(n, int((t0 + d + 3) * SR)); tt = t[i0:i1]; e = env(t0, d, 2.2, 2.5)[i0:i1]
        for k, nt in enumerate(notas):
            f = _hz(nt); x = sum(2 * ((tt * f * (1 + dd)) % 1) - 1 for dd in (-0.0035, 0.0, 0.004)) / 3
            x = _lp(x, 0.05) * e * amp; p = pan + (k - 1.5) * 0.18
            out[i0:i1, 0] += x * (1 - p) / 2 * 1.4; out[i0:i1, 1] += x * (1 + p) / 2 * 1.4
    def trompa(nt, t0, d, amp):
        i0, i1 = int(t0 * SR), min(n, int((t0 + d + 1) * SR)); tt = t[i0:i1]; f = _hz(nt)
        ph = np.cumsum(f * (1 + 0.004 * np.sin(2 * np.pi * 5 * tt))) / SR; x = sum(np.sin(2 * np.pi * k * ph) / k ** 1.2 for k in range(1, 7))
        x = _lp(x, 0.12) * env(t0, d, 0.25, 0.8)[i0:i1] * amp; out[i0:i1] += x[:, None] * 0.7
    def arpa(nt, t0, amp, pan):
        f = _hz(nt); L = int(SR / f); buf = rng.uniform(-1, 1, L); m = int(2.2 * SR); y = np.zeros(m)
        for i in range(m): y[i] = buf[i % L]; buf[i % L] = 0.996 * 0.5 * (buf[i % L] + buf[(i + 1) % L])
        i0 = int(t0 * SR); k = min(m, n - i0); out[i0:i0 + k, 0] += y[:k] * amp * (1 - pan); out[i0:i0 + k, 1] += y[:k] * amp * (1 + pan)
    segs = ep["segmentos"]
    for j, g in enumerate(segs):
        ac = ESPECIAL.get(g["id"], ACORDES[j % len(ACORDES)]); last = j == len(segs) - 1
        if last: ac = ["D2", "A2", "D3", "F#3", "A3"]
        cuerdas(ac, g["inicio"], g["dur"] + (4 if last else 0.6), 0.06 if g["id"] != "P06d" else 0.045)
        if g["id"] not in ("P06d", "T00"):
            for k, nt in enumerate(ac[1:4]): arpa(nt.replace("1", "4").replace("2", "4").replace("3", "5"), g["inicio"] + 0.4 + k * 0.28, 0.05, (-0.4, 0.0, 0.4)[k])
    t1 = segs[1]["inicio"] + 0.8 if len(segs) > 1 else 1.0  # motivo de identidad, contenido, al empezar el relato
    for nt, dt, d in (("D4", 0, 0.9), ("A4", 1.0, 0.6), ("F4", 1.7, 0.5), ("G4", 2.3, 0.5), ("A4", 2.9, 0.8), ("D5", 3.8, 2.4)):
        trompa(nt, t1 + dt, d, 0.05)
    tf = segs[-1]["inicio"] + max(0.5, segs[-1]["dur"] - 4.5)  # cadencia final (re mayor)
    for nt, dt, d in (("A4", 0, 0.8), ("F#4", 0.9, 0.8), ("D4", 1.8, 3.5)): trompa(nt, tf + dt, d, 0.05)
    out *= np.clip((T - t) / 3.0, 0, 1)[:, None]
    tmp = st / ".mus_raw.wav"; sf.write(tmp, out.astype(np.float32), SR, subtype="FLOAT")
    from ep00_render import loudnorm, sha
    ln = loudnorm(tmp, st / "musica.wav", I=-28, TP=-6, LRA=11); tmp.unlink()
    ep["stems"]["musica"] = {"archivo": "musica.wav", "sha256": sha(st / "musica.wav"), "objetivo_LUFS": -28,
                             "autoria": "original BySP (derivada del motivo de la apertura)", "medido_entrada": ln.get("input_i")}
    (st / "episodio.json").write_text(json.dumps(ep, indent=1, ensure_ascii=False), encoding="utf-8")

if __name__ == "__main__":
    main(sys.argv[1])
