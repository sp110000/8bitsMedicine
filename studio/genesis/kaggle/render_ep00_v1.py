# Kernel de Kaggle (GPU T4): renderiza los 11 fotogramas de referencia de GÉNESIS EP00 V1 a 1080x1920.
# Instala Blender 4.2.3 LTS, la extensión MPFB2 y los packs CC0 de MakeHuman; Poly Haven se descarga bajo demanda.
import subprocess, time, json, os, glob, threading
W = "/kaggle/working"; os.chdir(W)
def sh(c, tail=1500):
    r = subprocess.run(c, shell=True, capture_output=True, text=True); print("$", c[:200], "\n", (r.stdout + r.stderr)[-tail:], flush=True); return r.stdout
sh("nvidia-smi")
sh("wget -q https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz && tar xf blender-4.2.3-linux-x64.tar.xz && rm blender-4.2.3-linux-x64.tar.xz")
B = f"{W}/blender-4.2.3-linux-x64/blender"
src = glob.glob("/kaggle/input/**/genesis_bundle.tgz", recursive=True)
os.makedirs("repo", exist_ok=True)
if src: sh(f"tar xzf {src[0]} -C repo")
else: sh("cp -r /kaggle/input/genesis-bundle/* repo/ ; ls -R repo | head")
sh("wget -q -O mpfb.zip https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip")
sh(f"{B} -b --command extension install-file -r user_default -e mpfb.zip")
D = os.path.expanduser("~/.config/blender/4.2/extensions/.user/user_default/mpfb/data")
for p in ["makehuman_system_assets", "hair01", "skins01", "eyebrows01", "eyelashes01"]:
    sh(f"wget -q -O {p}.zip https://files.makehumancommunity.org/asset_packs/{p}/{p}_cc0.zip || wget -q -O {p}.zip https://files2.makehumancommunity.org/asset_packs/{p}/{p}_cc0.zip; unzip -q -o {p}.zip -d {D}; rm {p}.zip")
os.makedirs(f"{D}/clothes", exist_ok=True)
for c in ["mycenaean_tunic", "tunicviking", "jesus_rag"]:
    sh(f"cp -r repo/{c} {D}/clothes/ 2>/dev/null || find repo -maxdepth 3 -name {c} -exec cp -r {{}} {D}/clothes/ \\;")
sh(f"ls {D} {D}/clothes")
os.makedirs(f"{W}/ph", exist_ok=True); os.environ["GENESIS_ASSETS"] = f"{W}/ph"; 
repo = os.path.dirname(os.path.dirname(os.path.dirname(glob.glob(f"{W}/repo/**/blender/common.py", recursive=True)[0])))
repo = repo.rsplit("/studio", 1)[0] if "/studio" in repo else repo
os.makedirs("anim", exist_ok=True); os.environ["GENESIS_PREVIEW"] = "100"
# plano, script, spp, flag, segundos, dolly (unidades de escena)
SHOTS = [("P05", "shot_p05.py", "96 10", "", 8, 0.6), ("P09", "shot_p01.py", "64", "--night", 8, 0.9),
         ("P07", "shot_p07.py", "64", "", 8, 0.5), ("P03", "shot_p03.py", "96", "", 9, 140),
         ("P01", "shot_p01.py", "96", "", 6, 0.9), ("P06", "shot_p06.py", "96", "", 8, 0.06),
         ("P02", "shot_p02.py", "96", "", 7, 10), ("P04", "shot_p04.py", "96", "", 6, 0.08),
         ("P10", "shot_p03.py", "96", "--dawn", 5, 60), ("P08A", "shot_p08a.py", "96", "", 5, 0.1),
         ("P08B", "shot_p08b.py", "96", "", 5, 0.12)]
FPS = 24; lock = threading.Lock(); ONLY = os.environ.get("ONLY", "")
queue = [x for x in SHOTS if not ONLY or x[0] in ONLY.split(",")]; rep = {}
def worker(gpu):
    while True:
        with lock:
            if not queue: return
            name, py, a, flag, sec, dolly = queue.pop(0)
        n = sec * FPS; t = time.time()
        env = f"CUDA_VISIBLE_DEVICES={gpu} GENESIS_ANIM={n} GENESIS_DOLLY={dolly}"
        out = sh(f"cd {repo} && {env} {B} -b --python studio/genesis/blender/{py} -- {W}/anim/{name}.png {a} {flag} 2>&1 | grep -E 'RENDER_DONE|Error|rror:|Traceback' ", 2000)
        sh(f"ffmpeg -loglevel error -y -framerate {FPS} -i {W}/anim/{name}_%04d.png -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p {W}/anim/GENESIS_EP00_{name}_V1.mp4 && rm {W}/anim/{name}_*.png")
        with lock:
            rep[name] = {"gpu": gpu, "frames": n, "wall_s": round(time.time() - t, 1), "samples": int(a.split()[0]), "log": out.strip()[-300:],
                         "ok": os.path.exists(f"{W}/anim/GENESIS_EP00_{name}_V1.mp4")}
            print(name, rep[name], flush=True); json.dump(rep, open(f"{W}/anim/report.json", "w"), indent=1)
ts = [threading.Thread(target=worker, args=(g,)) for g in (0, 1)]
[t.start() for t in ts]; [t.join() for t in ts]
sh(f"rm -rf {W}/blender-4.2.3-linux-x64 {W}/repo {W}/ph {W}/mpfb.zip")
