"""Voz oficial A (Qwen3-TTS 1.7B Base, clon de la referencia fija) · genera frases para la caché de Studio.

Se ejecuta en el entorno aislado de voz (voz/8BM_Voice_V1/RECUPERACION.md):
    ~/venv_voz/bin/python scripts/voz_a_generar.py TRABAJO.json CACHE_DIR

TRABAJO.json: {"frases": [{"clave": sha, "n": 1, "capa1": "texto científico", "capa2": "texto para síntesis"}]}
Parámetros del manifiesto: frase a frase, semilla 100 + n, sin time-stretch, sin efectos. Las frases ya presentes en la
caché (misma clave) no se regeneran. Registra semilla, duración y tiempo de generación en CACHE_DIR/indice.jsonl.
Política: no cambia de voz ni de motor; si algo falla, se detiene.
"""
import json, os, random, sys, time
from pathlib import Path
import numpy as np, soundfile as sf, torch

ROOT = Path(__file__).resolve().parents[1]
OF = ROOT / "voz" / "8BM_Voice_V1" / "oficial"
REV = "fd4b254389122332181a7c3db7f27e918eec64e3"

job = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")); cache = Path(sys.argv[2]); cache.mkdir(parents=True, exist_ok=True)
todo = [f for f in job["frases"] if not (cache / f"{f['clave']}.wav").exists()]
print(f"frases: {len(job['frases'])} · por generar: {len(todo)}", flush=True)
if not todo:
    sys.exit(0)
torch.set_num_threads(os.cpu_count() or 4)
from qwen_tts import Qwen3TTSModel
t0 = time.time()
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", revision=REV, device_map=("cuda:0" if torch.cuda.is_available() else "cpu"), dtype=torch.float32)
prompt = m.create_voice_clone_prompt(ref_audio=str(OF / "8BM_Voice_V1_referencia.wav"),
                                     ref_text=(OF / "8BM_Voice_V1_referencia.txt").read_text(encoding="utf-8").strip())
print(f"modelo cargado en {time.time() - t0:.1f} s", flush=True)
with open(cache / "indice.jsonl", "a", encoding="utf-8") as idx:
    for f in todo:
        seed = 100 + int(f["n"]); torch.manual_seed(seed); random.seed(seed); np.random.seed(seed)
        t1 = time.time(); w, sr = m.generate_voice_clone(text=f["capa2"], language="Spanish", voice_clone_prompt=prompt)
        a = np.asarray(w[0], np.float32); dt = time.time() - t1
        if len(a) < sr * 0.3:
            sys.exit(f"ERROR: audio vacío o demasiado corto en la frase {f['n']}: se detiene (política de voz)")
        sf.write(cache / f"{f['clave']}.wav", a, sr, subtype="FLOAT")
        rec = {**f, "semilla": seed, "sr": sr, "dur_s": round(len(a) / sr, 2), "gen_s": round(dt, 1), "modelo": f"Qwen3-TTS-12Hz-1.7B-Base@{REV[:8]}"}
        idx.write(json.dumps(rec, ensure_ascii=False) + "\n"); idx.flush(); print(json.dumps(rec, ensure_ascii=False), flush=True)
print("FIN", flush=True)
