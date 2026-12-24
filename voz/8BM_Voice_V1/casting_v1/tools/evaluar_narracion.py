"""evaluar_narracion.py <space_path> <ve.pt> <ref.wav> <dir_narracion> [prompt_asr]"""
import sys, json, re, unicodedata, numpy as np, soundfile as sf, librosa, torch, pyworld, pyloudnorm
from faster_whisper import WhisperModel
sys.path.insert(0, sys.argv[1]); from chatterbox.src.chatterbox.models.voice_encoder import VoiceEncoder
ve=VoiceEncoder(); ve.load_state_dict(torch.load(sys.argv[2],map_location="cpu",weights_only=True)); ve.eval()
def emb(a): e=np.asarray(ve.embeds_from_wavs([a],sample_rate=16000)).mean(0); return e/np.linalg.norm(e)
ref=emb(librosa.load(sys.argv[3],sr=16000)[0]); D=sys.argv[4]; prompt=sys.argv[5] if len(sys.argv)>5 else None
asr={k:WhisperModel(k,device="cpu",compute_type="int8") for k in ["small","medium"]}
def norm(s):
    s=unicodedata.normalize("NFKD",s.lower()); s="".join(c for c in s if not unicodedata.combining(c)); return re.sub(r"[^a-z0-9ñ ]"," ",s).split()
def wer(r,h):
    d=list(range(len(h)+1))
    for i in range(1,len(r)+1):
        p,d[0]=d[0],i
        for j in range(1,len(h)+1): p,d[j]=d[j],min(d[j]+1,d[j-1]+1,p+(r[i-1]!=h[j-1]))
    return d[-1]/max(1,len(r))
cfg=json.load(open(f"{D}/config_narracion.json")); res=[]
for fr in cfg["frases"]:
    a,sr=sf.read(fr["archivo"]); a16=librosa.resample(a.astype(np.float32),orig_sr=sr,target_sr=16000)
    out={"n":fr["n"],"dur_s":fr["dur_s"],"palabras":len(fr["cientifico"].split()),"s_por_palabra":round(fr["dur_s"]/len(fr["cientifico"].split()),3),"similitud_ref":round(float(emb(a16)@ref),3)}
    f0=pyworld.harvest(a.astype(np.float64),sr,f0_floor=70,f0_ceil=500)[0]; v=f0[f0>0]; out["f0_med"]=round(float(np.median(v)),1) if len(v) else None
    for k,m in asr.items():
        t=" ".join(s.text.strip() for s in m.transcribe(a16,language="es",beam_size=5)[0]); out[f"asr_{k}"]=t
        out[f"wer_{k}_vs_sintesis"]=round(wer(norm(fr["sintesis"]),norm(t)),3)
        if prompt:
            t2=" ".join(s.text.strip() for s in m.transcribe(a16,language="es",beam_size=5,initial_prompt=prompt)[0]); out[f"asr_{k}_con_prompt"]=t2
    res.append(out); print(json.dumps(out,ensure_ascii=False),flush=True)
a,sr=sf.read(f"{D}/narracion_completa.wav")
json.dump({"global":{"dur_s":round(len(a)/sr,2),"lufs":round(pyloudnorm.Meter(sr).integrated_loudness(a),1)},"frases":res},open(f"{D}/evaluacion.json","w"),ensure_ascii=False,indent=1)
