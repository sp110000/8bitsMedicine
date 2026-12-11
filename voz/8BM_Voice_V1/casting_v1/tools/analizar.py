import sys, json, re, numpy as np, soundfile as sf, pyworld, pyloudnorm, unicodedata
from faster_whisper import WhisperModel
asr = WhisperModel("small", device="cpu", compute_type="int8")
def norm(s):
    s = unicodedata.normalize("NFKD", s.lower()); s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9ñ ]", " ", s).split()
def wer(r, h):
    d = list(range(len(h)+1))
    for i in range(1, len(r)+1):
        p, d[0] = d[0], i
        for j in range(1, len(h)+1):
            p, d[j] = d[j], min(d[j]+1, d[j-1]+1, p+(r[i-1]!=h[j-1]))
    return d[-1]/len(r)
ref = sys.argv[1]; out = {}
for f in sys.argv[2:]:
    a, sr = sf.read(f)
    if a.ndim > 1: a = a.mean(1)
    f0, t = pyworld.harvest(a.astype(np.float64), sr, f0_floor=70, f0_ceil=500); v = f0[f0 > 0]
    import librosa; a16=librosa.resample(a.astype(np.float32),orig_sr=sr,target_sr=16000); seg, _ = asr.transcribe(a16, language="es", beam_size=5); txt = " ".join(s.text.strip() for s in seg)
    out[f] = {"dur_s": round(len(a)/sr, 2), "sr": sr, "f0_med_hz": round(float(np.median(v)), 1), "f0_p10_p90": [round(float(np.percentile(v,10)),1), round(float(np.percentile(v,90)),1)],
              "lufs_raw": round(pyloudnorm.Meter(sr).integrated_loudness(a), 1), "peak_dbfs": round(20*np.log10(np.abs(a).max()+1e-9), 1),
              "asr": txt, "wer_vs_texto": round(wer(norm(ref), norm(txt)), 3)}
    print(json.dumps({f: out[f]}, ensure_ascii=False), flush=True)
