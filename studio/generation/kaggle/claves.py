# Kernel: fotogramas clave con identidad por referencia. FLUX.2-klein-4B (Apache-2.0).
import glob, hashlib, json, subprocess, sys, time, os
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "diffusers", "transformers", "accelerate"], check=True)
import torch
from diffusers import Flux2KleinPipeline
from PIL import Image
E = json.loads(r'''__ESCENA__''')
OUT = "/kaggle/working/claves"; os.makedirs(OUT, exist_ok=True); rep = {"gpu": torch.cuda.get_device_name(0), "tiempos": {}}
pipe = Flux2KleinPipeline.from_pretrained("black-forest-labs/FLUX.2-klein-4B", torch_dtype=torch.float16)
pipe.enable_model_cpu_offload()
def gen(nombre, prompt, imgs=None, w=1248, h=720, seed=0):
    t = time.time(); k = {"image": imgs} if imgs else {}
    im = pipe(prompt=prompt, width=w, height=h, num_inference_steps=4, guidance_scale=1.0,
              generator=torch.Generator("cpu").manual_seed(seed), **k).images[0]
    im.save(f"{OUT}/{nombre}.png"); rep["tiempos"][nombre] = round(time.time() - t, 1); print(nombre, rep["tiempos"][nombre], flush=True); return im
def ref_de(nombre, prompt, variante="", **k):  # un retrato ya hecho en una tanda anterior con la misma descripción se reutiliza: mismo rostro
    h = hashlib.sha256((prompt + variante).encode()).hexdigest()[:10]
    f = glob.glob(f"/kaggle/input/**/{nombre}-{h}.png", recursive=True)
    im = Image.open(f[0]).convert("RGB") if f else gen(nombre, prompt, **k)
    im.save(f"{OUT}/{nombre}-{h}.png"); return im
ref = {k: ref_de("ref_" + k, f"{E['estilo']}. Medium close-up portrait of {p['referencia']}, neutral expression, looking at camera, plain dark background", w=768, h=768, seed=p.get("semilla", 11), variante=str(p.get("semilla", ""))) for k, p in E["personajes"].items()}
lugares = E.get("lugares") or {"": E["decorado"]}
sala = {k: ref_de("ref_sala" + (k and "_" + k), f"{E['estilo']}. Empty set, no people: {d}", seed=5) for k, d in lugares.items()}
for p in E["planos"]:
    lug = p.get("lugar", "")
    quien = "; ".join(f"the person from image {i+1} is {E['personajes'][c]['nombre']}, {E['personajes'][c]['referencia']}" for i, c in enumerate(p["en_cuadro"]))
    n = len(p["en_cuadro"]); cuida = (f" Exactly {n} {'person' if n == 1 else 'people'} in the image, each appears only once, nobody else." if n and "lugares" in E else "") + (" Tears stay only in the eyes; forehead and temples dry." if "tears" in p["clave"] else "")
    for s in E.get("tomas") or (1, 2, 3):
        gen(f"{p['id']}_{s}", f"{E['estilo']}. {p['clave']}. Location, from the last reference image: {lugares[lug]}. Keep identical face, hair and clothes: {quien}.{cuida} No text.", [ref[c] for c in p["en_cuadro"]] + [sala[lug]], seed=100 * s + (int(p["id"][1:7], 16) if "lugares" in E else 0))
rep["vram_max_gb"] = round(torch.cuda.max_memory_allocated() / 1e9, 2)
json.dump(rep, open(OUT + "/informe.json", "w"), indent=1); print(rep)
