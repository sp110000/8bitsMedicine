# Kernel: imagen → vídeo con Wan 2.2 TI2V 5B (Apache-2.0) en 2 × T4. Reanudable: un plano terminado no se repite.
import glob, json, os, subprocess, sys, time, traceback
E = json.loads(r'''__ESCENA__'''); PASOS = 30; N = 121; T0 = float(os.environ.setdefault("VS_T0", str(time.time())))
M = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"; OUT = "/kaggle/working/video"; os.makedirs(OUT, exist_ok=True)
NEG = "bright overexposed, static, frozen, blurred details, subtitles, text, worst quality, low quality, jpeg artifacts, ugly, extra fingers, fused fingers, poorly drawn hands, poorly drawn face, deformed, disfigured, extra limbs, three legs, warping, morphing, cuts, scene change, camera shake"
if len(sys.argv) < 2:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "diffusers", "transformers", "accelerate", "ftfy", "imageio-ffmpeg"], check=True)
    codigo = __import__("base64").b64decode("__YO__").decode()
    open("/tmp/w.py", "w").write(codigo)
    # cada etapa vive en su proceso: al salir libera toda la VRAM (del + empty_cache no bastaba)
    subprocess.run([sys.executable, "/tmp/w.py", "texto"], check=True)
    ids = [p["id"] for p in E["planos"]]; g = max(1, len(subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout.strip().splitlines())); ps = []
    print(subprocess.run(["nvidia-smi", "--query-gpu=index,memory.used", "--format=csv"], capture_output=True, text=True).stdout, flush=True)
    for i in range(g):
        ps.append(subprocess.Popen([sys.executable, "/tmp/w.py", ",".join(ids[i::g])], env={**os.environ, "CUDA_VISIBLE_DEVICES": str(i), "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"})); time.sleep(120)
    [p.wait() for p in ps]; faltan = [i for i in ids if not os.path.exists(f"{OUT}/{i}.mp4")]; print("códigos:", [p.returncode for p in ps], "faltan:", faltan)
    if faltan and any(p.returncode for p in ps):  # un proceso murió (lo habitual: RAM para dos modelos). Lo que falta, con uno solo
        subprocess.run([sys.executable, "/tmp/w.py", ",".join(faltan)], env={**os.environ, "CUDA_VISIBLE_DEVICES": "0", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"}); faltan = [i for i in ids if not os.path.exists(f"{OUT}/{i}.mp4")]
    if len(faltan) == len(ids) or faltan and not E.get("lugares"): raise SystemExit("Planos sin generar: " + ", ".join(faltan))
import numpy as np, torch
from PIL import Image, ImageOps
if sys.argv[1] == "texto":
    from transformers import AutoTokenizer, UMT5EncoderModel
    from huggingface_hub import snapshot_download
    snapshot_download(M, allow_patterns=["*.json", "tokenizer/*", "transformer/*", "vae/*", "text_encoder/*"])
    tok = AutoTokenizer.from_pretrained(M, subfolder="tokenizer"); te = UMT5EncoderModel.from_pretrained(M, subfolder="text_encoder", torch_dtype=torch.float16, device_map="auto")
    def emb(t):
        x = tok([t], padding="max_length", max_length=512, truncation=True, return_tensors="pt"); m = x.attention_mask
        with torch.no_grad(): h = te(x.input_ids.to(te.device), m.to(te.device)).last_hidden_state.float().cpu()
        assert torch.isfinite(h).all(); h[:, int(m.sum()):] = 0; return h
    torch.save({"neg": emb(NEG), **{p["id"]: emb(E["estilo"] + ". " + p["accion"]) for p in E["planos"]}}, "/tmp/emb.pt"); print("textos listos", flush=True); sys.exit(0)
from diffusers import AutoencoderKLWan, WanImageToVideoPipeline, WanTransformer3DModel
emb = torch.load("/tmp/emb.pt")
vae = AutoencoderKLWan.from_pretrained(M, subfolder="vae", torch_dtype=torch.float32); vae.enable_tiling()
tr = WanTransformer3DModel.from_pretrained(M, subfolder="transformer", torch_dtype=torch.float16, low_cpu_mem_usage=True)
from diffusers import UniPCMultistepScheduler
pipe = WanImageToVideoPipeline(tokenizer=None, text_encoder=None, vae=vae, scheduler=UniPCMultistepScheduler.from_pretrained(M, subfolder="scheduler"), image_encoder=None, transformer=tr, transformer_2=None, boundary_ratio=None, expand_timesteps=True)
pipe.enable_model_cpu_offload(); bloques = False
def generar(**k):
    global bloques
    if bloques: vae.to("cuda"); return pipe(**k).frames
    try: return pipe(**k).frames
    except torch.cuda.OutOfMemoryError: print("poca VRAM: transformador por bloques", flush=True)
    bloques = True  # los dos modos de descarga no se pueden mezclar: ya no se vuelve al anterior
    pipe.remove_all_hooks(); pipe.to("cpu"); torch.cuda.empty_cache()
    tr.enable_group_offload(onload_device=torch.device("cuda"), offload_device=torch.device("cpu"), offload_type="block_level", num_blocks_per_group=6); vae.to("cuda")
    k["generator"].manual_seed(7); return pipe(**k).frames
for pid in sys.argv[1].split(","):
    try:
        if os.path.exists(f"{OUT}/{pid}.mp4"): continue
        if E.get("lugares") and time.time() - T0 > 9.5 * 3600: print("Sin tiempo en esta sesión:", pid, flush=True); continue  # se cierra antes del límite de Kaggle y no se pierde lo hecho
        p = next(x for x in E["planos"] if x["id"] == pid); t = time.time()
        im = Image.open(glob.glob(f"/kaggle/input/**/{p['toma']}.png", recursive=True)[0]).convert("RGB")
        if p["espejo"]: im = ImageOps.mirror(im)
        im = ImageOps.fit(im, (E["ancho"], E["alto"]), Image.LANCZOS)
        lat = generar(image=im, prompt_embeds=emb[pid].half(), negative_prompt_embeds=emb["neg"].half(), width=E["ancho"], height=E["alto"], num_frames=p.get("cuadros", N), num_inference_steps=PASOS, guidance_scale=5.0,
                   generator=torch.Generator("cpu").manual_seed(p.get("semilla", E.get("semilla", 7))), output_type="latent")
        torch.save(lat.cpu(), f"{OUT}/{pid}.pt"); t1 = time.time(); pipe.maybe_free_model_hooks(); torch.cuda.empty_cache(); vae.to("cuda")
        z = lat.to("cuda", torch.float32); me = torch.tensor(vae.config.latents_mean).view(1, -1, 1, 1, 1).to(z); sd = torch.tensor(vae.config.latents_std).view(1, -1, 1, 1, 1).to(z)
        with torch.no_grad(): v = vae.decode(z * sd + me).sample[0].cpu()
        f = ((v.permute(1, 2, 3, 0).clamp(-1, 1) + 1) * 127.5).round().byte().numpy(); assert np.isfinite(v.numpy()).all()
        q = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{f.shape[2]}x{f.shape[1]}", "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", f"{OUT}/{pid}.mp4"], stdin=subprocess.PIPE); q.communicate(f.tobytes())
        json.dump({"id": pid, "gpu": torch.cuda.get_device_name(0), "muestreo_s": round(t1 - t), "total_s": round(time.time() - t), "vram_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2), "fotogramas": len(f), "pasos": PASOS}, open(f"{OUT}/{pid}.json", "w")); print("LISTO", pid, round(time.time() - t), flush=True)
        vae.to("cpu"); torch.cuda.empty_cache()
        if not bloques: pipe.enable_model_cpu_offload()
    except Exception:
        traceback.print_exc(); torch.cuda.empty_cache()
