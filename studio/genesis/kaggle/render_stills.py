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
os.makedirs(f"{W}/ph", exist_ok=True); os.environ["GENESIS_ASSETS"] = f"{W}/ph"; os.environ["GENESIS_PREVIEW"] = "100"
repo = os.path.dirname(os.path.dirname(os.path.dirname(glob.glob(f"{W}/repo/**/blender/common.py", recursive=True)[0])))
repo = repo.rsplit("/studio", 1)[0] if "/studio" in repo else repo
os.makedirs("stills", exist_ok=True)
ONLY = os.environ.get("ONLY", "")
SHOTS = [("P01", "shot_p01.py", "512", ""), ("P04", "shot_p04.py", "512", ""), ("P05", "shot_p05.py", "384 10", ""),
         ("P06", "shot_p06.py", "512", ""), ("P02", "shot_p02.py", "384", ""), ("P03", "shot_p03.py", "384", ""),
         ("P07", "shot_p07.py", "512", ""), ("P08A", "shot_p08a.py", "512", ""), ("P08B", "shot_p08b.py", "384", ""),
         ("P09", "shot_p01.py", "512", "--night"), ("P10", "shot_p03.py", "384", "--dawn")]
peak = {"mib": 0}; stop = False
def mon():
    while not stop:
        try:
            v = max(int(x) for x in subprocess.check_output("nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits", shell=True, text=True).split())
            peak["mib"] = max(peak["mib"], v)
        except Exception: pass
        time.sleep(1)
threading.Thread(target=mon, daemon=True).start()
rep = {}
for name, py, a, flag in [s for s in SHOTS if not ONLY or s[0] in ONLY.split(",")]:
    peak["mib"] = 0; t = time.time(); a = a.split()
    out = sh(f"cd {repo} && {B} -b --python studio/genesis/blender/{py} -- {W}/stills/{name}.png {' '.join(a)} {flag} 2>&1 | grep -E 'RENDER_DONE|Error|rror:|Traceback' ", 3000)
    rep[name] = {"wall_s": round(time.time() - t, 1), "samples": int(a[0]), "peak_vram_mib": peak["mib"], "log": out.strip()[-400:],
                 "ok": os.path.exists(f"{W}/stills/{name}.png")}
    print(name, rep[name], flush=True); json.dump(rep, open(f"{W}/stills/report.json", "w"), indent=1)
stop = True
for f in glob.glob(f"{W}/ph/**/assets_used.json", recursive=True) + glob.glob(f"{repo}/**/assets_used.json", recursive=True): sh(f"cp {f} {W}/stills/")
sh(f"rm -rf {W}/blender-4.2.3-linux-x64 {W}/repo {W}/ph {W}/mpfb.zip")
