import sys, json, glob, numpy as np, librosa, torch
sys.path.insert(0, sys.argv[1])
from chatterbox.src.chatterbox.models.voice_encoder import VoiceEncoder
ve = VoiceEncoder(); ve.load_state_dict(torch.load(sys.argv[2], map_location="cpu", weights_only=True)); ve.eval()
def emb(f):
    a, _ = librosa.load(f, sr=16000); e = ve.embeds_from_wavs([a], sample_rate=16000); e = np.asarray(e).mean(0); return e/np.linalg.norm(e)
ref = emb(sys.argv[3])
for f in sys.argv[4:]:
    print(json.dumps({"archivo": f, "coseno_vs_A": round(float(emb(f) @ ref), 3)}), flush=True)
