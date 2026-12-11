import sys, time, json, resource, torch, soundfile as sf
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(4)
cfg=json.load(open(sys.argv[1])); t0=time.time()
m=Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.float32); tl=time.time()-t0
for j in cfg["jobs"]:
    torch.manual_seed(j.get("seed",8)); t1=time.time()
    w,sr=m.generate_voice_clone(text=j["text"], language="Spanish", ref_audio=j["ref"], ref_text=j["ref_text"])
    sf.write(j["out"], w[0], sr); dur=len(w[0])/sr; dt=time.time()-t1
    print(json.dumps({"out":j["out"],"load_s":round(tl,1),"gen_s":round(dt,1),"audio_s":round(dur,2),"rtf":round(dt/dur,2),"maxrss_gb":round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6,2)}),flush=True)
