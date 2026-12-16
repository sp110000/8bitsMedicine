"""Prueba molecular mejorada (decisión del director, 16-12-2026): la MISMA estructura experimental (nucleosoma, PDB 1KX5)
en cinco perfiles de representación — convencional, superficie, atómico, orgánico cinematográfico y microscopía
simulada (crio-ME) — con el mismo giro 3D en cada perfil (misma orientación: comparación directa). Las coordenadas son siempre las del PDB; los colores son
convenciones declaradas en pantalla (no propiedades ópticas).

    python3 scripts/molecular_perfiles.py specs     → projects/bysp/molecular/P_<perfil>.shot.json
    python3 scripts/molecular_perfiles.py render    → planos (caché por hash) + panel + vídeo en output/v11/molecular/<fecha>/
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
OUT_SPECS = ROOT / "projects/bysp/molecular"
FPS = 24; DUR = 2.5; SPIN = 24.0
ORDEN = ["convencional", "superficie", "atomico", "organico"]
ENV = {"sun": [-0.45, 0.65, 0.6], "sun_rgb": [3.4, 3.2, 3.0], "fill": [0.7, -0.1, 0.6], "fill_rgb": [0.55, 0.55, 0.66],
       "rim": [0.3, 0.4, -0.85], "rim_rgb": [0.8, 0.8, 0.95], "sky_top": [0.32, 0.32, 0.4], "sky_bot": [0.08, 0.07, 0.09],
       "fog_rgb": [0.07, 0.075, 0.12], "fog_density": 0.004, "fog_g": 0.55, "bg": [0.018, 0.02, 0.035],
       "shadow_k": 24.0, "shadow_far": 20.0, "normal_eps": 0.03, "shadow_bias": 0.2, "shadow_step": 0.05}
PERFIL = {
    "convencional": {"env": {"fill_rgb": [0.9, 0.9, 0.95], "sky_top": [0.55, 0.55, 0.6], "bg": [0.93, 0.93, 0.95],
                             "fog_density": 0.0, "shadow_k": 8.0},
                     "grade": {"exposure": 1.0, "contrast": 1.0, "outline": 0.85, "vignette": 0.0, "grain": 0.0, "bloom": 0.0},
                     "lens": None, "nota": "Colores por histona (convención de figuras) · contorno de lámina"},
    "superficie": {"env": {}, "grade": {"exposure": 1.1, "contrast": 1.06}, "lens": {"fstop": 8.0},
                   "nota": "Superficie molecular (~4 Å) · paleta BySP (convención)"},
    "atomico": {"env": {"shadow_k": 16.0}, "grade": {"exposure": 1.1, "contrast": 1.08}, "lens": {"fstop": 8.0},
                "nota": "Átomos pesados ≈ esferas de van der Waals · colores CPK"},
    "organico": {"env": {"rim_rgb": [1.3, 1.15, 1.2], "sun_rgb": [3.8, 3.3, 2.9], "fog_density": 0.01},
                 "grade": {"exposure": 1.1, "contrast": 1.1, "saturation": 1.05}, "lens": {"fstop": 2.8},
                 "nota": "Forma global (~7 Å) · material y color artísticos"},
}
TITULOS = {"convencional": "Convencional", "superficie": "Superficie molecular", "atomico": "Atómico",
           "organico": "Orgánico cinematográfico", "crioem": "Microscopía simulada (crio-ME)"}
COMUN = "Misma estructura: nucleosoma, PDB 1KX5 (histonas de Xenopus, 94–100 % idénticas a las humanas)"
AVISO = "A esta escala no hay color: todos los colores son convenciones"


def spec(perfil, k):
    pf = PERFIL[perfil]
    s = {"id": f"MOL-P-{perfil}", "title": f"Perfiles moleculares · {TITULOS[perfil]} (nucleosoma 1KX5)",
         "profile": "cinematic", "fps": FPS, "size": [1080, 1920], "ss": 1, "steps": 200, "far": 120, "prepass": 4,
         "world": {"type": "perfiles_moleculares", "params": {"perfil": perfil, "spin_deg_s": SPIN, "tilt_deg": 18.0,
                                                              "phase_deg": 0.0}},
         "duration": DUR, "camera": {"up": [0, 1, 0], "keys": [{"t": 0, "eye": [0.0, 2.0, 46.0], "target": [0, 0, 0], "fov": 34}]},
         "env": dict(ENV, **pf["env"]), "grade": pf["grade"],
         "notes": {"science": "Nucleosoma: estructura experimental PDB 1KX5 (Davey et al. 2002, J Mol Biol 319:1097). "
                              "Verificación de organismo e identidad: data/molecular/verificacion_estructuras.json.",
                   "limits": "Colores convencionales o artísticos; giro de presentación (no es un movimiento molecular)."}}
    if pf["lens"]:
        s["lens"] = dict({"focal_mm": 50, "subject_mm": 3000, "focus_on": "centro"}, **pf["lens"])
    s["captions"] = [{"text": f"Perfil: {TITULOS[perfil]}", "t": [0, DUR], "pos": [0.06, 0.035], "size": 0.026},
                     {"text": pf["nota"], "t": [0, DUR], "pos": [0.06, 0.078], "size": 0.019},
                     {"text": COMUN, "t": [0, DUR], "pos": [0.06, 0.915], "size": 0.0165},
                     {"text": AVISO, "t": [0, DUR], "pos": [0.06, 0.945], "size": 0.0165}]
    return s


def write_specs():
    OUT_SPECS.mkdir(parents=True, exist_ok=True)
    for k, p in enumerate(ORDEN):
        (OUT_SPECS / f"P_{p}.shot.json").write_text(json.dumps(spec(p, k), ensure_ascii=False, indent=1))


def render():
    from studio.cine3d.anotaciones import font
    from studio.render.layers import encode, missing_glyphs, render_labels
    from studio.render.microscopy import cryoem_particles
    from studio.render.shot import render_shot
    out = ROOT / "output/v11/molecular" / time.strftime("%Y%m%d-%H%M"); out.mkdir(parents=True, exist_ok=True)
    clips, med, panel = [], {}, []
    for p in ORDEN:
        sp = json.loads((OUT_SPECS / f"P_{p}.shot.json").read_text())
        for c in sp["captions"]:
            assert not missing_glyphs(c["text"]), (c["text"], missing_glyphs(c["text"]))
        rep = render_shot(sp, ROOT / "output/v11/shots")
        d = Path(rep["dir"]); ld = render_labels(sp, d)
        mp4 = out / f"P_{p}.mp4"; encode(d, mp4, FPS, labels_dir=ld); clips.append(mp4)
        ts = [float(v) for v in rep["times_s"].values()]
        med[sp["id"]] = {"carpeta": d.name, "s_por_fotograma_mediana": round(float(np.median(ts)), 2) if ts else None,
                         "compilacion_s": rep.get("compile_s"), "fotogramas": rep.get("frames")}
        im = Image.open(d / "master" / f"f{int(DUR * FPS) // 2:05d}.png").convert("RGB").resize((540, 960))
        panel.append((p, im))
    # perfil 5: crio-ME simulada (fotograma fijo con acercamiento lento)
    cr = cryoem_particles(out / "crioem_1080.png", size=(1080, 1920), px_A=1.0, n=28, seed=5)
    med["crioem"] = {k: v for k, v in cr.items() if k != "png"}
    cim = Image.open(out / "crioem_1080.png").convert("RGB")
    seq = out / "seq_cr"; seq.mkdir(exist_ok=True)
    for i in range(int(2.5 * FPS)):
        z = 1.0 + 0.12 * i / (2.5 * FPS); w, h = int(1080 / z), int(1920 / z)
        f = cim.crop(((1080 - w) // 2, (1920 - h) // 2, (1080 - w) // 2 + w, (1920 - h) // 2 + h)).resize((1080, 1920))
        dr = ImageDraw.Draw(f)
        dr.text((65, 67), f"Perfil: {TITULOS['crioem']}", font=font(1080 * 0.026), fill=(250, 250, 250))
        dr.text((65, 150), "Proyección proporcional a Z + CTF 300 kV + ruido de Poisson", font=font(1080 * 0.019), fill=(235, 235, 235))
        dr.text((65, 1757), COMUN, font=font(1080 * 0.0165), fill=(240, 240, 240))
        dr.text((65, 1814), "Simulación: no es una micrografía real · barra = 10 nm", font=font(1080 * 0.0165), fill=(240, 240, 240))
        f.save(seq / f"f{i:05d}.png")
    crm = out / "P_crioem.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", str(seq / "f%05d.png"), "-c:v", "libx264", "-crf", "16",
                    "-pix_fmt", "yuv420p", str(crm)], check=True)
    for f in seq.glob("*.png"):
        f.unlink()
    seq.rmdir(); clips.append(crm)
    panel.append(("crioem", cim.resize((540, 960))))
    lst = out / "lista.txt"; lst.write_text("".join(f"file '{c.name}'\n" for c in clips))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:v", "libx264", "-crf", "16",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out / "BySP_perfiles_moleculares_9x16.mp4")], check=True)
    P = Image.new("RGB", (540 * len(panel), 1030), (12, 12, 16)); dr = ImageDraw.Draw(P)
    for j, (p, im) in enumerate(panel):
        P.paste(im, (540 * j, 70)); dr.text((540 * j + 18, 18), TITULOS[p], font=font(28), fill=(236, 238, 242))
    P.save(out / "panel_perfiles.png")
    med["_entorno"] = {"cpu": "4 núcleos, sin GPU (Mesa llvmpipe)", "resolucion": [1080, 1920]}
    (out / "medidas.json").write_text(json.dumps(med, ensure_ascii=False, indent=1))
    print(out)


if __name__ == "__main__":
    write_specs() if sys.argv[1:] == ["specs"] else render()
