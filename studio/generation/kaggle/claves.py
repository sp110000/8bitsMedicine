# Kernel: fotogramas clave con identidad por referencia. FLUX.2-klein-4B (Apache-2.0).
import json, subprocess, sys, time, os
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "diffusers", "transformers", "accelerate"], check=True)
import torch
from diffusers import Flux2KleinPipeline
E = json.loads(r'''__ESCENA__''')
OUT = "/kaggle/working/claves"; os.makedirs(OUT, exist_ok=True); rep = {"gpu": torch.cuda.get_device_name(0), "tiempos": {}}
pipe = Flux2KleinPipeline.from_pretrained("black-forest-labs/FLUX.2-klein-4B", torch_dtype=torch.float16)
pipe.enable_model_cpu_offload()
def gen(nombre, prompt, imgs=None, w=1248, h=720, seed=0):
    t = time.time(); k = {"image": imgs} if imgs else {}
    im = pipe(prompt=prompt, width=w, height=h, num_inference_steps=4, guidance_scale=1.0,
              generator=torch.Generator("cpu").manual_seed(seed), **k).images[0]
    im.save(f"{OUT}/{nombre}.png"); rep["tiempos"][nombre] = round(time.time() - t, 1); print(nombre, rep["tiempos"][nombre], flush=True); return im
ref = {k: gen("ref_" + k, f"{E['estilo']}. Medium close-up portrait of {p['referencia']}, neutral expression, looking at camera, plain dark background", w=768, h=768, seed=11) for k, p in E["personajes"].items()}
sala = gen("ref_sala", f"{E['estilo']}. Empty set, no people: {E['decorado']}", seed=5)
for p in E["planos"]:
    quien = "; ".join(f"the person from image {i+1} is {E['personajes'][c]['referencia']}" for i, c in enumerate(p["en_cuadro"]))
    for s in (1, 2, 3):
        gen(f"{p['id']}_{s}", f"{E['estilo']}. {p['clave']}. Location, from the last reference image: {E['decorado']}. Keep identical face, hair and clothes: {quien}. No text.", [ref[c] for c in p["en_cuadro"]] + [sala], seed=100 * s)
rep["vram_max_gb"] = round(torch.cuda.max_memory_allocated() / 1e9, 2)
json.dump(rep, open(OUT + "/informe.json", "w"), indent=1); print(rep)
