# Kernel: imagen + voz propia → actuación con labios, con Kandinsky 6.0 Lite distill (MIT) en 2 × T4.
# El modelo genera vídeo y sonido a la vez. Aquí el sonido no se genera: se le da la voz ya limpia (tiempo de difusión 0)
# y solo se genera el vídeo, de modo que boca y gesto nacen de esa voz. Sin voz, el plano lleva ambiente generado.
import base64, glob, json, os, subprocess, sys, time, traceback
E = json.loads(r'''__ESCENA__'''); PASOS = 10; T0 = float(os.environ.setdefault("VS_T0", str(time.time())))
M = "kandinskylab/Kandinsky-6.0-Lite-distill-5s-Diffusers"; OUT = "/kaggle/working/video"; os.makedirs(OUT, exist_ok=True)
FAST = "FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers"; W, H = E.get("ancho_k", 864), E.get("alto_k", 480)
if len(sys.argv) < 2:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "diffusers>=0.42", "transformers", "accelerate", "ftfy", "librosa", "soundfile"], check=True)
    open("/tmp/a.py", "w").write(base64.b64decode("__YO__").decode())
    gpus = max(1, len(subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout.strip().splitlines()))
    def tanda(motor, ids):
        if not ids: return
        g = 1 if motor == "fastwan" else gpus  # dos copias de 5B no caben en la RAM de Kaggle
        subprocess.run([sys.executable, "/tmp/a.py", "texto", motor], check=True); ps = []
        for i in range(g):
            if ids[i::g]: ps.append(subprocess.Popen([sys.executable, "/tmp/a.py", motor, ",".join(ids[i::g])], env={**os.environ, "CUDA_VISIBLE_DEVICES": str(i), "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"})); time.sleep(60)
        [p.wait() for p in ps]
    ids = [p["id"] for p in E["planos"] if not p.get("solo_fastwan")]
    for motor, x in (("kandinsky", ids), ("fastwan", E.get("fastwan", []))):
        try: tanda(motor, x)
        except Exception: traceback.print_exc()
    faltan = [i for i in ids if not os.path.exists(f"{OUT}/{i}.mp4")]; print("faltan:", faltan)
    if len(faltan) == len(ids): raise SystemExit("Ningún plano generado")
import numpy as np, torch
from PIL import Image, ImageOps


def imagen(p, w, h):
    im = Image.open(glob.glob(f"/kaggle/input/**/{p['toma']}.png", recursive=True)[0]).convert("RGB")
    return ImageOps.fit(ImageOps.mirror(im) if p.get("espejo") else im, (w, h), Image.LANCZOS)


def guardar(f, ruta, wav=None):
    a = ["-i", wav, "-c:a", "aac", "-b:a", "192k", "-shortest"] if wav else []
    q = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{f.shape[2]}x{f.shape[1]}", "-r", "24", "-i", "-", *a, "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", ruta], stdin=subprocess.PIPE)
    q.communicate(f.tobytes()); assert q.returncode == 0


def pedir(p):
    """Texto en el formato con el que se entrenó: lo hablado entre <S><E> y el sonido entre <AUDCAP><ENDAUDCAP>."""
    d = f" The words are spoken in Spanish: <S>{p['dialogo']}<E>" if p.get("dialogo") else ""
    s = "A clear, close, natural Spanish voice in a quiet room." if d else p.get("sonido", "Quiet room tone, soft natural movement sounds. No music, no speech.")
    c = " The other person in the foreground stays still and silent, seen from behind." if len(p.get("en_cuadro", [])) > 1 else ""
    return f"{E['estilo']}. {p['accion']}{c} {p.get('camara') or 'The camera is static and the framing does not change.'}{d} <AUDCAP>{s}<ENDAUDCAP>"


def congelar_audio(pipe, z):
    """El audio `z` (1, canales, largo) entra limpio en todos los pasos: tiempo 0 en su rama y sin actualizar."""
    capa = pipe.transformer.audio_time_embeddings; original = capa.forward; capa.forward = lambda t: original(torch.zeros_like(t))
    def fijar(_, i, t, k): return {"audio_latents": z.permute(0, 2, 1).to(k["audio_latents"])}
    return fijar, lambda: setattr(capa, "forward", original)


def main():
    if sys.argv[1] == "texto" and sys.argv[2] == "kandinsky":
        from diffusers import Kandinsky6TI2VAPipeline
        from huggingface_hub import snapshot_download
        from transformers import CLIPTextModel, CLIPTokenizer, Qwen2_5_VLForConditionalGeneration, Qwen2_5_VLProcessor
        snapshot_download(M, ignore_patterns=["assets/*"])
        te = Qwen2_5_VLForConditionalGeneration.from_pretrained(M, subfolder="text_encoder", dtype=torch.bfloat16, device_map="auto"); c = CLIPTextModel.from_pretrained(M, subfolder="text_encoder_2").to("cuda")
        tk, tc = Qwen2_5_VLProcessor.from_pretrained(M, subfolder="tokenizer"), CLIPTokenizer.from_pretrained(M, subfolder="tokenizer_2"); s = {}
        for p in E["planos"]:
            with torch.no_grad(): a, b, m = Kandinsky6TI2VAPipeline._get_prompt_embeds([pedir(p)], tk, te, tc, c, 1024, "cuda")
            s[p["id"]] = [(a if m is None else a[:, m[0].to(a.device)]).float().cpu(), b.float().cpu()]; assert torch.isfinite(s[p["id"]][0]).all()
        torch.save(s, "/tmp/k.pt"); print("textos listos", flush=True); return
    if sys.argv[1] == "texto":
        from transformers import AutoTokenizer, UMT5EncoderModel
        tok = AutoTokenizer.from_pretrained(FAST, subfolder="tokenizer"); te = UMT5EncoderModel.from_pretrained(FAST, subfolder="text_encoder", dtype=torch.float16, device_map="auto"); s = {}
        for p in E["planos"]:
            x = tok([E["estilo"] + ". " + p["accion"]], padding="max_length", max_length=512, truncation=True, return_tensors="pt")
            with torch.no_grad(): h = te(x.input_ids.to(te.device), x.attention_mask.to(te.device)).last_hidden_state.float().cpu()
            h[:, int(x.attention_mask.sum()):] = 0; assert torch.isfinite(h).all(); s[p["id"]] = h
        torch.save(s, "/tmp/f.pt"); return
    P = {p["id"]: p for p in E["planos"]}
    if sys.argv[1] == "fastwan":
        from diffusers import AutoencoderKLWan, FlowMatchEulerDiscreteScheduler, WanImageToVideoPipeline, WanTransformer3DModel
        class TresPasos(FlowMatchEulerDiscreteScheduler):
            def set_timesteps(self, n=None, device=None, **k): super().set_timesteps(sigmas=[1.0, .757, .522], device=device)
        emb = torch.load("/tmp/f.pt"); vae = AutoencoderKLWan.from_pretrained(FAST, subfolder="vae", torch_dtype=torch.float32); vae.enable_tiling()
        tr = WanTransformer3DModel.from_pretrained(FAST, subfolder="transformer", torch_dtype=torch.float16, low_cpu_mem_usage=True)
        pipe = WanImageToVideoPipeline(tokenizer=None, text_encoder=None, vae=vae, scheduler=TresPasos(shift=1.0, stochastic_sampling=True), image_encoder=None, transformer=tr, transformer_2=None, boundary_ratio=None, expand_timesteps=True)
        listo = False
        for pid in sys.argv[2].split(","):
            try:
                t = time.time(); vae.to("cuda"); tr.enable_group_offload(onload_device=torch.device("cuda"), offload_device=torch.device("cpu"), offload_type="block_level", num_blocks_per_group=6) if not listo else None; listo = True
                z = pipe(image=imagen(P[pid], E["ancho"], E["alto"]), prompt_embeds=emb[pid].half(), width=E["ancho"], height=E["alto"], num_frames=P[pid].get("cuadros", 121), num_inference_steps=3, guidance_scale=1.0, generator=torch.Generator("cpu").manual_seed(P[pid].get("semilla", 7)), output_type="latent").frames
                t1 = time.time(); torch.cuda.empty_cache(); z = z.to("cuda", torch.float32)
                me, sd = (torch.tensor(x).view(1, -1, 1, 1, 1).to(z) for x in (vae.config.latents_mean, vae.config.latents_std))
                with torch.no_grad(): v = vae.decode(z * sd + me).sample[0].cpu()
                assert torch.isfinite(v).all(); guardar(((v.permute(1, 2, 3, 0).clamp(-1, 1) + 1) * 127.5).round().byte().numpy(), f"{OUT}/{pid}_fastwan.mp4")
                json.dump({"id": pid, "motor": "fastwan", "muestreo_s": round(t1 - t), "total_s": round(time.time() - t), "vram_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2)}, open(f"{OUT}/{pid}_fastwan.json", "w")); print("LISTO fastwan", pid, round(time.time() - t), flush=True); vae.to("cpu"); torch.cuda.empty_cache()
            except Exception: traceback.print_exc(); torch.cuda.empty_cache()
        return
    import librosa, soundfile as sf
    from diffusers import AutoencoderKLHunyuanVideo, Kandinsky6TI2VAPipeline, Kandinsky6Transformer3DModel
    emb = torch.load("/tmp/k.pt"); dt = torch.float16  # las T4 no aceleran bfloat16; si fp16 desborda, se cambia
    pipe = Kandinsky6TI2VAPipeline.from_pretrained(M, text_encoder=None, tokenizer=None, text_encoder_2=None, tokenizer_2=None, torch_dtype=dt)
    pipe.audio_vae.to("cuda", torch.float32); pipe.vocoder.to("cuda", torch.float32); pipe.vae.to("cuda"); pipe.vae.enable_tiling(); sr = pipe.audio_sample_rate
    pipe.set_progress_bar_config(mininterval=30)
    for pid in sys.argv[2].split(","):
        try:
            if os.path.exists(f"{OUT}/{pid}.mp4"): continue
            if time.time() - T0 > 9.5 * 3600: print("Sin tiempo en esta sesión:", pid, flush=True); continue
            p = P[pid]; n = p.get("cuadros", 121); wav = f"/tmp/{pid}.wav"; fijar = z = None; soltar = lambda: None
            largo = int(np.ceil(n / 24 * sr / 1024)); t = time.time()
            if p.get("voz_b64"):
                open(f"/tmp/{pid}.ogg", "wb").write(base64.b64decode(p["voz_b64"])); a, _ = librosa.load(f"/tmp/{pid}.ogg", sr=sr, mono=True)
                x = np.zeros(largo * 1024, np.float32); i = int(p.get("inicio_voz", .3) * sr); a = a[: len(x) - i]; x[i:i + len(a)] = a; sf.write(wav, x[: int(n / 24 * sr)], sr)
                with torch.no_grad(): z = pipe.audio_vae.encode(torch.from_numpy(x)[None].cuda()).latent_dist.mode() * pipe.audio_vae.config.scaling_factor
                assert z.shape[-1] == largo, z.shape
            for _ in range(2):
                pipe.transformer.to("cuda"); im = imagen(p, W, H)
                if z is not None: fijar, soltar = congelar_audio(pipe, z)
                k = {"callback_on_step_end": fijar, "callback_on_step_end_tensor_inputs": ["audio_latents"], "audio_latents": z} if fijar else {}
                r = pipe(image=im, prompt_embeds=emb[pid][0], pooled_prompt_embeds=emb[pid][1], height=H, width=W, num_frames=n, num_inference_steps=PASOS, guidance_scale=1.0, generator=torch.Generator("cpu").manual_seed(p.get("semilla", E.get("semilla", 7))), output_type="latent", **k); soltar()
                if torch.isfinite(r.frames).all(): break
                print("fp16 desborda: se pasa a bfloat16", flush=True); pipe.transformer.to(torch.bfloat16)
            t1 = time.time(); pipe.transformer.to("cpu"); torch.cuda.empty_cache()
            with torch.no_grad():
                v = pipe.vae.decode(r.frames.to("cuda", pipe.vae.dtype) / pipe.vae.config.scaling_factor).sample[0].float().cpu()
                if z is None: sf.write(wav, pipe.vocoder(pipe.audio_vae.decode(r.audio.float().cuda() / pipe.audio_vae.config.scaling_factor).sample, return_dict=False)[0][0, 0].float().cpu().numpy(), sr)
            assert torch.isfinite(v).all(); guardar(((v.permute(1, 2, 3, 0).clamp(-1, 1) + 1) * 127.5).round().byte().numpy(), f"{OUT}/{pid}.mp4", None if "lugares" in E else wav)  # en una novela la voz la pone el montaje
            json.dump({"id": pid, "motor": "kandinsky-6-lite-distill", "gpu": torch.cuda.get_device_name(0), "tipo": str(pipe.transformer.dtype), "voz_propia": z is not None, "muestreo_s": round(t1 - t), "total_s": round(time.time() - t), "vram_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2), "fotogramas": n, "pasos": PASOS}, open(f"{OUT}/{pid}.json", "w")); print("LISTO", pid, round(time.time() - t), flush=True)
        except Exception: traceback.print_exc(); torch.cuda.empty_cache()


if __name__ == "__main__" and len(sys.argv) > 1: main()
