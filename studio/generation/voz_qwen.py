"""Se ejecuta en el entorno propio de Qwen3-TTS (VIDEOSCOPE_QWEN = ruta de su python): lee trabajos en JSON y escribe las tomas.
{"voces": [{"ref": wav, "ref_texto": str, "frases": [{"texto": str, "salidas": [wav, …]}]}]}"""
import json, sys, time

import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

E = json.load(open(sys.argv[1], encoding="utf-8")); torch.manual_seed(E.get("semilla", 7))
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.bfloat16)
for v in E["voces"]:
    p = m.create_voice_clone_prompt(ref_audio=v["ref"], ref_text=v["ref_texto"]); q = [(f["texto"], s) for f in v["frases"] for s in f["salidas"]]
    for k in range(0, len(q), 6):
        t = time.time(); w, sr = m.generate_voice_clone(text=[x for x, _ in q[k:k + 6]], language="Spanish", voice_clone_prompt=p, max_new_tokens=160)
        for (_, s), a in zip(q[k:k + 6], w): sf.write(s, a, sr)
        print("TANDA", k, round(time.time() - t), flush=True)
