"""Planos de la demostración del motor 3D multiescala (banco de pruebas EP06; no es producción del episodio).
Cada plano es un mundo 3D animado con cámara 3D; las capas 2D solo llevan rótulos y subtítulos.

    python3 scripts/motor3d_specs.py      → projects/bysp/motor3d/*.shot.json
El recorrido de la cámara se vacía de macromoléculas de fondo (`clear_path`) y se comprueba que no atraviesa
nucleosomas ni ADN (tests/test_v11_motor3d.py)."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.render.shot import _interp_keys  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "projects/bysp/motor3d"

ENV_NUC = {"sun": [-0.45, 0.65, 0.6], "sun_rgb": [3.6, 3.35, 3.1], "fill": [0.7, -0.1, 0.6], "fill_rgb": [0.5, 0.5, 0.62],
           "rim": [0.3, 0.4, -0.85], "rim_rgb": [0.7, 0.7, 0.85], "sky_top": [0.3, 0.3, 0.38], "sky_bot": [0.08, 0.07, 0.09],
           "fog_rgb": [0.07, 0.075, 0.12], "fog_density": 0.012, "fog_g": 0.55, "bg": [0.02, 0.022, 0.04],
           "shadow_k": 30.0, "shadow_far": 25.0, "cam_clear": 4.0, "normal_eps": 0.08, "shadow_bias": 0.35,
           "shadow_step": 0.06}


def _dirv(th, el):
    th, el = np.radians(th), np.radians(el)
    return np.array([np.cos(el) * np.cos(th), np.sin(el), np.cos(el) * np.sin(th)])


def _camara_cromatina(seed=4):
    """Nucleosoma que respira y cámara, elegidos por criterios explícitos (deterministas; se recalculan si cambia la
    disposición de la fibra): vista lateral del nucleosoma (|dirección·eje superhelicoidal| < 0,35: las vueltas del
    ADN se leen como bandas), desde el lado iluminado (dirección·sol > 0,3), con el extremo que se despega visible y
    sin obstáculos, holgura ≥ 3 nm frente a partículas y ADN en todo el acercamiento (46 → 20 nm) y el mínimo de fibra
    delante del sujeto. → (índice del nucleosoma, llaves de cámara)."""
    from scipy.spatial import cKDTree
    from studio.molecular import chromatin as C
    from studio.worlds.chromatin_world import ChromatinWorld
    S = None; best = None
    sun = np.asarray(ENV_NUC["sun"], float); sun /= np.linalg.norm(sun)
    for k in range(1, 11):
        w = ChromatinWorld(seed=seed, breathe=k); st = w.state(3.3); a = w.anchors(st)
        T, E, F = a["nucleosoma"], a["adn_respiracion"], a["fibra"]
        S = np.asarray(w.card["surface_samples_nm"]); tr = cKDTree(np.concatenate([c + S @ R.T for R, c in st["poses"]]))
        P, _ = C.dna_path(w.card, st["poses"], w.links, peel=st["peel"]); td = cKDTree(P[:, :3])
        ax = st["poses"][k][0] @ np.array([0.0, 0.0, 1.0])
        pts = np.concatenate([np.concatenate([c + S @ R.T for R, c in st["poses"]]), P[:, :3]])

        def holgura(d, r0=14.0, r1=48.0):
            return min(min(tr.query(T + d * r)[0] - 1.5, td.query(T + d * r)[0] - 2.5) for r in np.linspace(r0, r1, 18))

        def estorbo(d, r):
            e = T + d * r; v = pts - e; s_ = v @ (-d); perp = np.linalg.norm(v + np.outer(s_, d), axis=1)
            return int(np.sum((s_ > 2.0) & (s_ < r - 9.0) & (perp < 0.18 * s_ + 2.0)))

        for th in range(0, 360, 8):
            for el in range(-16, 64, 8):
                d = _dirv(th, el)
                if abs(d @ ax) > 0.35 or d @ sun < 0.3:
                    continue
                e = T + d * 20; v = E - e
                if min(min(tr.query(e + v * f)[0], td.query(e + v * f)[0]) for f in np.linspace(0.05, 0.85, 17)) < 0.8:
                    continue
                arc = [_dirv(th - 20 + 10 * i, el - 20 + 10 * i) for i in range(3)]      # el acercamiento barre 20° y 20°
                h = min(holgura(x) for x in arc)
                if h < 3.0:
                    continue
                o = sum(estorbo(x, r) for x, r in zip(arc, (46.0, 31.0, 20.0)))
                if best is None or (o, -h) < best[0]:
                    best = ((o, -h), k, th, el, T, E, F)
    _, k, th, el, T, E, F = best
    r3 = lambda v: [round(float(x), 2) for x in v]
    return k, [{"t": 0.0, "eye": r3(T + _dirv(th - 20, el - 20) * 46), "target": r3(0.5 * (F + T)), "fov": 40},
               {"t": 1.75, "eye": r3(T + _dirv(th - 10, el - 10) * 31), "target": r3(T), "fov": 39},
               {"t": 3.5, "eye": r3(T + _dirv(th, el) * 20), "target": r3(T + 0.4 * (E - T)), "fov": 38}]


def cromatina():
    """M4 · núcleo de la CGP: de la fibra de 10 nm al nucleosoma que «respira» (3,5 s)."""
    k, keys = _camara_cromatina()
    path = [[round(float(x), 2) for x in _interp_keys(keys, t, "eye")] for t in np.linspace(0, 3.5, 10)]
    params = {"seed": 4, "breathe": k, "clear_path": path, "clear_r": 14.0}
    spec = {"id": "M3D-4-cromatina", "title": "Motor 3D · cromatina: fibra de 10 nm y respiración del nucleosoma",
            "profile": "cinematic", "fps": 24, "size": [1080, 1920], "ss": 1, "steps": 220, "far": 150, "prepass": 4,
            "world": {"type": "chromatin_nucleus", "params": params}, "duration": 3.5,
            "camera": {"up": [0, 1, 0], "keys": keys},
            "lens": {"focal_mm": 50, "fstop": 5.6, "subject_mm": 3000, "focus_on": "nucleosoma"},
            "env": ENV_NUC, "grade": {"exposure": 1.15, "saturation": 1.0, "contrast": 1.06},
            "notes": {"science": "Nucleosoma: estructura experimental PDB 1KX5 (Davey 2002). Fibra irregular de 10 nm con "
                                 "conectores de 25–50 pb (Ou 2017). Respiración: exposición espontánea de sitios (Polach & "
                                 "Widom 1995; Li 2005), in vitro, escala de ms; aquí ralentizada.",
                      "limits": "Colores convencionales; colas de histonas tal como se resuelven en el cristal; "
                                "nucleoplasma con proteínas genéricas de fondo."}}
    spec["labels"] = [{"anchor": "fibra", "text": "fibra de cromatina de 10 nm", "t": [0.2, 1.4]},
                      {"anchor": "octamero", "text": "octámero de histonas (PDB 1KX5)", "t": [1.3, 2.5]},
                      {"anchor": "adn_respiracion", "text": "el extremo del ADN se despega", "t": [2.3, 3.5]}]
    spec["captions"] = [{"text": "Núcleo de una CGP · escala nanométrica", "t": [0, 3.5], "pos": [0.06, 0.035], "size": 0.022},
                        {"text": "Colores convencionales · movimiento ralentizado (ms → s)", "t": [0, 3.5], "pos": [0.06, 0.93], "size": 0.02}]
    return spec


def vistas_cromatina(t=3.3, dist=32.0):
    """Evidencia de geometría 3D real: el mismo instante de M4 desde tres puntos de vista muy separados alrededor del
    nucleosoma que respira (no es un fondo ni un recorte 2D: cada vista se calcula de nuevo con su cámara). Candidatas:
    direcciones desde el hemisferio iluminado con holgura ≥ 3 nm en todo el radio; A = la de menos fibra delante del
    sujeto cerca de la dirección final de M4; B y C maximizan la separación angular mínima (penalizando la oclusión)."""
    from scipy.spatial import cKDTree
    from studio.molecular import chromatin as C
    from studio.worlds.chromatin_world import ChromatinWorld
    m4 = cromatina(); k = m4["world"]["params"]["breathe"]
    w = ChromatinWorld(seed=4, breathe=k); st = w.state(t); a = w.anchors(st); T, E = a["nucleosoma"], a["adn_respiracion"]
    S = np.asarray(w.card["surface_samples_nm"]); nuc = np.concatenate([c + S @ R.T for R, c in st["poses"]])
    P, _ = C.dna_path(w.card, st["poses"], w.links, peel=st["peel"]); tr, td = cKDTree(nuc), cKDTree(P[:, :3])
    pts = np.concatenate([nuc, P[:, :3]])
    d0 = np.asarray(m4["camera"]["keys"][-1]["eye"], float) - T; d0 /= np.linalg.norm(d0)
    sun = np.asarray(ENV_NUC["sun"], float); sun /= np.linalg.norm(sun)
    cands = []
    for th in range(0, 360, 6):
        for el in range(-40, 71, 8):
            d = _dirv(th, el)
            if d @ sun < 0.1:                           # desde el hemisferio iluminado (no a contraluz)
                continue
            h = min(min(tr.query(T + d * r)[0] - 1.5, td.query(T + d * r)[0] - 2.5) for r in np.linspace(12, dist, 12))
            if h < 3.0:
                continue
            v = pts - (T + d * dist); s_ = v @ (-d); perp = np.linalg.norm(v + np.outer(s_, d), axis=1)
            cands.append((d, int(np.sum((s_ > 2.0) & (s_ < dist - 9.0) & (perp < 0.18 * s_ + 2.0)))))
    ang = lambda u, v: float(np.degrees(np.arccos(np.clip(u @ v, -1, 1))))
    elegidas = [min(cands, key=lambda c: (c[1], ang(c[0], d0)))[0]]
    for _ in range(2):
        elegidas.append(max(cands, key=lambda c: min(ang(c[0], x) for x in elegidas) - 2.0 * c[1])[0])
    out = []
    for vid, d in zip("ABC", elegidas):
        e = [round(float(x), 2) for x in T + d * dist]
        sp = dict(m4, id=f"M3D-4V-{vid}", title=f"Motor 3D · cromatina: vista {vid} del mismo instante", t0=t,
                  duration=1 / 24, labels=[], captions=[],
                  camera={"up": [0, 1, 0], "keys": [{"t": 0, "eye": e, "target": [round(float(x), 2) for x in T + 0.3 * (E - T)],
                                                     "fov": 40}]},
                  world={"type": "chromatin_nucleus", "params": {"seed": 4, "breathe": k, "clear_path": [e], "clear_r": 14.0}})
        out.append((f"V4_{vid}", sp))
    return out


ALL = {"M4_cromatina": cromatina}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in ALL.items():
        (OUT / f"{name}.shot.json").write_text(json.dumps(fn(), ensure_ascii=False, indent=1))
    for name, sp in vistas_cromatina():
        (OUT / f"{name}.shot.json").write_text(json.dumps(sp, ensure_ascii=False, indent=1))
    print(sorted(p.name for p in OUT.glob("*.json")))
