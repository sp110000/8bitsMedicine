"""Narración por frases con referencia vocal fija. Uso: narrar.py <motor qwen|cb> <ref.wav> <ref_text|-> <guion.json> <salida_dir> <seed> [space_path]"""
import sys, os, re, json, time, resource, random, numpy as np, torch, soundfile as sf
motor, ref, ref_text, guion, out, seed = sys.argv[1:7]; seed=int(seed); os.makedirs(out, exist_ok=True)
torch.set_num_threads(4)
G=json.load(open(guion)); R=G.get("sintesis_reemplazos",{})
def adaptar(t):
    for k in sorted(R, key=len, reverse=True): t=re.sub(r'(?<![\w])'+re.escape(k)+r'(?![\w])', R[k], t)
    return t
t0=time.time()
if motor=="qwen":
    from qwen_tts import Qwen3TTSModel
    m=Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.float32)
    prompt=m.create_voice_clone_prompt(ref_audio=ref, ref_text=ref_text)
    def gen(t):
        w,sr=m.generate_voice_clone(text=t, language="Spanish", voice_clone_prompt=prompt); return w[0], sr
else:
    sys.path.insert(0, sys.argv[7]); from chatterbox.src.chatterbox.tts import ChatterboxTTS
    m=ChatterboxTTS.from_pretrained("cpu")
    def gen(t):
        w=m.generate(t, audio_prompt_path=ref, language_id="es", exaggeration=0.4, temperature=0.7, cfg_weight=0.5); return w.squeeze().cpu().numpy(), m.sr
tl=time.time()-t0; partes=[]; meta=[]; sr=None; i=0
for p, par in enumerate(G["cientifico"]):
    for s, frase in enumerate(par):
        i+=1; torch.manual_seed(seed+i); random.seed(seed+i); np.random.seed(seed+i)
        ta=adaptar(frase); t1=time.time(); w,sr=gen(ta); dt=time.time()-t1
        f=f"{out}/frase_{i:02d}.wav"; sf.write(f,w,sr)
        meta.append({"n":i,"parrafo":p+1,"cientifico":frase,"sintesis":ta,"seed":seed+i,"dur_s":round(len(w)/sr,2),"gen_s":round(dt,1),"archivo":f})
        print(json.dumps(meta[-1],ensure_ascii=False),flush=True)
        partes.append(w); partes.append(np.zeros(int(sr*(0.85 if s==len(par)-1 else 0.38)),dtype=np.float32))
a=np.concatenate(partes[:-1]); sf.write(f"{out}/narracion_completa.wav",a,sr)
json.dump({"motor":motor,"ref":ref,"ref_text":ref_text,"seed_base":seed,"pausa_frase_s":0.38,"pausa_parrafo_s":0.85,"carga_s":round(tl,1),"total_gen_s":round(sum(x["gen_s"] for x in meta),1),"dur_total_s":round(len(a)/sr,2),"maxrss_gb":round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6,2),"frases":meta},open(f"{out}/config_narracion.json","w"),ensure_ascii=False,indent=1)
print("NARRACION_FIN",out,flush=True)
