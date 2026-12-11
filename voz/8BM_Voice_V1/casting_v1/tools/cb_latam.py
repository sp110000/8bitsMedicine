import sys, time, json, resource, random, numpy as np, torch, soundfile as sf
SP=sys.argv[2]; sys.path.insert(0,SP)
from chatterbox.src.chatterbox.tts import ChatterboxTTS
torch.set_num_threads(4)
cfg=json.load(open(sys.argv[1])); t0=time.time()
m=ChatterboxTTS.from_pretrained("cpu"); tl=time.time()-t0
for j in cfg["jobs"]:
    s=j.get("seed",8); torch.manual_seed(s); random.seed(s); np.random.seed(s)
    t1=time.time()
    w=m.generate(j["text"], audio_prompt_path=j["ref"], language_id="es", exaggeration=j.get("exaggeration",0.4), temperature=j.get("temperature",0.7), cfg_weight=j.get("cfg_weight",0.5))
    w=w.squeeze().cpu().numpy(); sf.write(j["out"], w, m.sr); dur=len(w)/m.sr; dt=time.time()-t1
    print(json.dumps({"out":j["out"],"load_s":round(tl,1),"gen_s":round(dt,1),"audio_s":round(dur,2),"rtf":round(dt/dur,2),"maxrss_gb":round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6,2)}),flush=True)
