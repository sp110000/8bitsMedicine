"""EP00 v3 · cuatro pruebas visuales de la nueva dirección documental (sin tocar el plan del episodio).

    python3 scripts/ep00_v3_pruebas.py <salida>

1. apertura académica (plantilla permanente: asignatura · capítulo · episodio)
2. corte transversal embrionario (look «documental» + textura histológica)
3. C-1 integrada en un tejido tridimensional (sin plataforma: mesénquima en volumen + matriz)
4. sistema de anotaciones y medidas (minúsculas, una familia, líneas finas, barra calibrada en mm)
Las escenas y la cámara se toman del plan EP00 v2; sólo cambian el look y las opciones de render declaradas aquí.
"""
import copy, json, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio import brand
from studio.cine3d import anotaciones as an
from studio.cine3d.director import Director, camera_at, project, _resolve
from studio.cine3d.mechanisms import MECHANISMS

W, H, SS, OUT_W, OUT_H = 720, 1280, 2, 1080, 1920
JER = {"asignatura": "Embriología", "capitulo": {"n": 1, "titulo": "Células germinales primordiales"},
       "episodio": {"n": 0, "titulo": "Prólogo"}}
# textura celular del corte: separación ILUSTRATIVA (≈3× el tamaño celular real a 0,24 mm/unidad) para que se lea
HIST = {"mesenchyme": 0.13, "mesen_cell": 0.11, "somite": 0.1, "neural": 0.085, "epithelium": 0.08, "ridge": 0.085,
        "gut": 0.08, "notochord": 0.09, "endothelium": 0.07, "embryo_skin": 0.09}


def tejido_3d(P):
    """C-1 en mesénquima tridimensional: vecinas distribuidas en volumen (arriba, abajo, detrás) en lugar de un suelo."""
    sc = copy.deepcopy(P["scenes"]["campo"])
    sc["entities"] = [e for e in sc["entities"] if e["type"] != "tissue_block"]
    for e in sc["entities"]:
        if e["type"] == "cell_population" and e["params"]["group"] == "mesen": e["params"]["max"] = 64
        if e["type"] == "ecm_fibers": e["params"].update(lo=[-45, -22, -40], hi=[45, 20, 16], n=24, r=0.09)
    sc["fog"] = 0.006
    rng = np.random.default_rng(3); vec = []
    while len(vec) < 60:
        p = rng.uniform([-48, -24, -44], [48, 22, 18])
        if np.linalg.norm((p - [-2, 1.9, 0]) / [1, 1.2, 1]) < 11: continue  # espacio libre alrededor de C-1
        if all(np.linalg.norm(p - q[:3]) > 7.5 for q in vec): vec.append([*p.round(2).tolist(), float(rng.uniform(2.2, 2.9))])
    return sc, vec


LOOK = "documental"


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    P = json.loads((ROOT / "plans" / "ep00" / "ep00_prologo.json").read_text(encoding="utf-8"))
    P["scenes"]["corte"]["render"]["hist"] = HIST
    P["scenes"]["emb"].setdefault("render", {})["hist"] = {"embryo_skin": 0.0}
    sc, vec = tejido_3d(P); P["scenes"]["tejido3d"] = sc
    S = {s["id"]: s for s in P["shots"]}
    s4 = copy.deepcopy(S["P04"]); s4.update(id="T3", scene="tejido3d", labels=[])
    s4["mechanism"]["params"]["vecinas"] = vec; s4["mechanism"]["params"]["contacto"] = 0.0; s4["camera"].update(dist=[80, 80], yaw=[18, 18], pitch=[14, 14])
    P["shots"].append(s4)
    D = Director(P, look=LOOK, size=(W, H), ss=SS)
    S = {s["id"]: s for s in D.plan["shots"]}

    def frame(sid, ts):
        s = S[sid]; img, _ = D._shot_frame(s, ts, LOOK)
        big = np.asarray(Image.fromarray(img).resize((OUT_W, OUT_H), Image.LANCZOS))
        root, A, _ = D.scene(s["scene"]); mech = s.get("mechanism") or {"type": "ninguno"}
        inst = MECHANISMS[mech["type"]]["fn"](mech.get("params", {}), ts, set(D.renderer(s["scene"], LOOK).groups))
        cam = camera_at(s["camera"], ts / s["dur"], A, inst, ts)
        def px(anchor):
            p = _resolve(anchor, A, inst); return None if p is None else project(p, *cam, OUT_W, OUT_H)
        return big, A, cam, px

    res = {}
    # 2 · corte transversal
    img, A, cam, px = frame("P03", 9.0)
    lab = [("Tubo neural", px("e.cut_neural_tube")), ("Notocorda", px("e.cut_notochord")), ("Aorta dorsal", px("e.cut_aorta")),
           ("Mesonefros", px("e.cut_mesonephros")), ("Cresta gonadal", px("e.cut_gonadal_ridge")), ("Intestino posterior", px("e.cut_gut"))]
    bar = an.scale_px(0.5, A["e.mm_per_unit"], *cam, OUT_W, OUT_H, project)
    Image.fromarray(img).save(out / "2_corte_sin_rotulos.png")
    Image.fromarray(an.draw(img, lab, (bar, "0,5 mm"))).save(out / "2_corte_transversal.png"); res["corte_bar_px"] = bar
    # 3 · C-1 en tejido tridimensional
    img, A, cam, px = frame("T3", 10.0)
    Image.fromarray(img).save(out / "3_c1_tejido_sin_rotulos.png")
    Image.fromarray(an.draw(img, [("Célula germinal primordial", px({"follow": "c1"})),
                                  ("Célula mesenquimal", project(np.array(vec[int(np.argmin([np.linalg.norm(np.subtract(v[:3], [12, 2, 6])) for v in vec]))][:3]), *cam, OUT_W, OUT_H))])
                    ).save(out / "3_c1_tejido.png")
    # 4 · sistema de anotaciones y medidas (embrión CS16, barra calibrada de 1 mm)
    img, A, cam, px = frame("P02", 4.0)
    bar = an.scale_px(1.0, A["e.mm_per_unit"], *cam, OUT_W, OUT_H, project)
    Image.fromarray(an.draw(img, [("Miembro superior", px("e.hand_plate")), ("Miembro inferior", px("e.foot_plate"))], (bar, "1 mm"))
                    ).save(out / "4_anotaciones_medidas.png"); res["embrion_bar_px"] = bar
    if LOOK != "documental":
        (out / "pruebas.json").write_text(json.dumps({"look": LOOK, "render": [W, H, SS], **res}, ensure_ascii=False, indent=1))
        print(json.dumps(res)); return
    # 1 · apertura académica (fotograma + 4 s animados sobre el embrión desenfocado)
    brand.academic_opening(OUT_W, OUT_H, JER, background=img).save(out / "1_apertura_academica.png")
    fr = out / "_ap"; fr.mkdir(exist_ok=True)
    for i in range(int(4.0 * 30)):
        brand.academic_opening(OUT_W, OUT_H, JER, background=img, t=i / 30).save(fr / f"{i:04d}.png")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "30", "-i", str(fr / "%04d.png"), "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-crf", "16", str(out / "1_apertura_academica.mp4")], check=True)
    for f in fr.iterdir(): f.unlink()
    fr.rmdir()
    (out / "pruebas_v3.json").write_text(json.dumps({"look": LOOK, "render": [W, H, SS], "salida": [OUT_W, OUT_H],
                                                      "jerarquia": JER, "hist_ilustrativo": HIST, **res}, ensure_ascii=False, indent=1))
    print(json.dumps(res))


if __name__ == "__main__":
    if len(sys.argv) > 2: LOOK = sys.argv[2]
    if len(sys.argv) > 3: W, H = map(int, sys.argv[3].split("x"))
    main(sys.argv[1] if len(sys.argv) > 1 else "output/ep00/pruebas_v3")
