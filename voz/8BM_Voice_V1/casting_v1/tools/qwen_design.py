import sys, time, json, resource, torch, soundfile as sf
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(4)
cfg = json.load(open(sys.argv[1]))
t0=time.time()
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32)
tl=time.time()-t0
for job in cfg["jobs"]:
    torch.manual_seed(job.get("seed",8)); 
    t1=time.time()
    w,sr = m.generate_voice_design(text=job["text"], instruct=job["instruct"], language="Spanish")
    sf.write(job["out"], w[0], sr)
    dt=time.time()-t1; dur=len(w[0])/sr
    print(json.dumps({"out":job["out"],"load_s":round(tl,1),"gen_s":round(dt,1),"audio_s":round(dur,2),"rtf":round(dt/dur,2),"maxrss_gb":round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6,2)}),flush=True)
