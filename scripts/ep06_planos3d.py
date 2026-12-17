"""EP06 «Anatomía de la migración» · planos 3D de producción (guion canónico plans/ep06/ep06_narracion.json, sin cambios).

    python3 scripts/ep06_planos3d.py        → projects/bysp/ep06/final/E1..E8/<n>_<parte>.shot.json

Cada plano es una carpeta con una o más partes 3D que scripts/progresion_estadios.py renderiza (render_multigpu,
perfil de producción 0,75) y une con fundidos de 0,5 s en un MP4 por plano. Duración de cada plano = voz A + 0,35 s
de entrada + respiro, de modo que la narración cabe (cap01_entrega.py lo comprueba).
"""
import copy, json, math, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); OUT = ROOT / "projects/bysp/ep06/final"
F = 0.5                                                                  # fundido entre partes (s)
DUR = {"E1": 9.5, "E2": 15.0, "E3": 25.0, "E4": 41.0, "E5": 16.5, "E6": 19.5, "E7": 7.5, "E8": 8.5}

ENV_EMB = {"fog_density": 0.002, "fog_rgb": [0.05, 0.07, 0.09], "bg": [0.02, 0.028, 0.04], "sun": [-0.35, 0.8, 0.5], "sun_rgb": [3.6, 3.4, 3.1],
           "sky_top": [0.18, 0.2, 0.24], "sky_bot": [0.06, 0.05, 0.05], "fill_rgb": [0.45, 0.5, 0.6], "rim": [0.4, 0.3, -0.85], "rim_rgb": [0.75, 0.75, 0.85]}
ENV_CUT = {"fog_density": 0.0, "bg": [0.03, 0.035, 0.045], "sun": [-0.55, 0.75, 0.35], "sun_rgb": [4.6, 4.3, 4.0], "sky_top": [0.22, 0.24, 0.28],
           "sky_bot": [0.08, 0.07, 0.07], "fill_rgb": [0.55, 0.55, 0.6], "rim": [0.6, 0.3, -0.7], "rim_rgb": [0.6, 0.62, 0.7], "bump": 0.0, "bump_freq": 0.02}
CAP_CUT = "recreación CGI · corte transversal aprox. CS16 (5,5–6 semanas) · células y proporciones esquemáticas · colores convencionales"


def base(id_, dur, world, keys, env, labels=(), captions=(), lens=None, extra=None):
    s = {"id": id_, "title": f"EP06 · {id_}", "profile": "cinematic", "world": world, "duration": round(dur, 3), "fps": 24, "size": [1080, 1920],
         "ss": 1, "steps": 220, "camera": {"up": [0, 1, 0], "keys": keys}, "env": env, "grade": {"exposure": 1.2, "saturation": 1.05},
         "lens": lens or {"focal_mm": 85, "fstop": 11, "subject_mm": 3000, "focus_on": "target"},
         "labels": list(labels), "captions": list(captions), "t0": 0.0,
         "notes": {"guion": "narración canónica EP06 V4.1.1 sin cambios (plans/ep06/ep06_narracion.json)"}}
    if extra: s.update(extra)
    return s


def emb(stage, **kw):
    return {"type": "cine3d_compose", "params": {"entities": [{"id": "emb", "type": "embryo_carnegie", "params": dict(stage=stage, **kw)}]}}


def orbit(t0, t1, a0, a1, r, h, tgt=(0, -6, 0), fov=34, n=3):
    out = []
    for k in range(n):
        u = k / (n - 1); a = math.radians(a0 + (a1 - a0) * (1 - (1 - u) ** 2))      # órbita que se detiene (desaceleración)
        out.append({"t": round(t0 + (t1 - t0) * u, 3), "eye": [tgt[0] + r * math.sin(a), tgt[1] + h, tgt[2] + r * math.cos(a)], "target": list(tgt), "fov": fov})
    return out


def anc(world, name):
    from studio.cine3d.library import compose
    return [round(float(x), 2) for x in compose(world["params"])[1][name]]


def lab(text, anchor, t): return {"text": text, "anchor": anchor, "t": list(t)}


def cap(text, t, pos=(0.07, 0.955), size=0.019): return {"text": text, "t": list(t), "pos": list(pos), "size": size}


def corte(**kw):
    return {"type": "trunk_cross_section", "params": dict({"thickness": 500, "celular": True, "pgc": False}, **kw)}


def k(t, eye, tgt, fov=34): return {"t": t, "eye": list(eye), "target": list(tgt), "fov": fov}


def main():
    if OUT.exists(): shutil.rmtree(OUT)
    P = {}
    # E1 · embrión 3D de 3 a 6 semanas: estadios 10 → 12 → 14 → 16 (10 procedural; 12–16 reconstrucción NIH 3D CC BY)
    ED = {10: 22, 12: 26, 14: 32, 16: 37}; d1 = (DUR["E1"] + 3 * F) / 4
    for i, st in enumerate((10, 12, 14, 16)):
        w = emb(st) if st == 10 else {"type": "cine3d_compose", "params": {"entities": [{"id": "emb", "type": "embryo_mesh", "params": {"name": f"carnegie_cs{st}_nih3d"}}]}}
        src = "modelo procedural esquemático BySP" if st == 10 else "reconstrucción de cortes seriados, Carnegie Collection (NIH 3D, CC BY 4.0)"
        P.setdefault("E1", []).append(base(f"EP06-E1-{i}", d1, w, orbit(0, d1, -25 + 30 * i, 5 + 30 * i if i < 3 else 95, 165 if st == 10 else 120, 20, (0, -8 if st == 10 else 0, 0)),
            ENV_EMB, captions=[cap("3–6 semanas", (0, d1), (0.07, 0.05), 0.034),
                               cap(f"estadio de Carnegie {st} · edad estimada aprox. {ED[st]} días", (0, d1), (0.07, 0.085), 0.022),
                               cap(src + " · escala normalizada", (0, d1), (0.07, 0.94), 0.018)]))
    # E2 · saco vitelino con CGP cerca de la base del alantoides (aprox. CS11): revelación con transparencia
    d = DUR["E2"]
    w2 = emb(11, alantoides=True, cgp="saco"); y2 = anc(w2, "emb.yolk_sac"); c2 = anc(w2, "emb.cgp")
    mid = [(a + b) / 2 for a, b in zip(y2, c2)]
    P["E2"] = [base("EP06-E2", d, w2,
                    [k(0, (-50, 30, 175), (0, -8, 0), 36), k(6, (mid[0] - 10, mid[1] + 5, 120), mid, 32), k(d, (c2[0] + 20, c2[1] + 6, 58), c2, 30)],
                    ENV_EMB, labels=[lab("saco vitelino", "emb.yolk_sac", (1.2, d - 0.3)), lab("alantoides", "emb.alantoides", (7.5, d - 0.3))],
                    captions=[cap("recreación CGI · aprox. CS11 (unas 3,5–4 semanas) · CGP ilustrativas en color convencional", (0.3, d - 0.2))],
                    lens={"focal_mm": 85, "fstop": 11, "subject_mm": 3000, "focus_on": "target"},
                    extra={"transparency": {"gut": 0.35, "embryo_skin": 0.15}})]
    # E3 · plegamiento craneocaudal y lateral (CS9 → 10 → 11 → 12) y CGP en el epitelio del intestino posterior
    parts = [(9, 4.6, False), (10, 5.0, True), (11, 5.4, True), (12, 11.5, True)]
    for i, (st, dd, gut) in enumerate(parts):
        labs = []
        if st == 11: labs = [lab("intestino primitivo", "emb.intestino", (1.0, dd - 0.2))]
        if st == 12: labs = [lab("intestino primitivo", "emb.intestino", (0.0, dd - 0.3)), lab("intestino posterior", "emb.intestino_posterior", (2.5, dd - 0.3))]
        w = emb(st, intestino=gut, cgp="intestino" if st == 12 else None)
        if st == 12: hp = [(a + b) / 2 for a, b in zip(anc(w, "emb.intestino_posterior"), [0, -6, 0])]
        keys = [k(0, (-40 + 12 * i, 25, 150), (0, -6, 0), 34), k(dd, (-25 + 12 * i, 12, 140), (0, -6, 0), 34)] if st < 12 else \
               [k(0, (-20, 10, 150), (0, -6, 0), 34), k(6.0, (hp[0] - 10, hp[1] + 4, 100), hp, 32), k(dd, (hp[0] - 4, hp[1] + 2, 78), hp, 30)]
        P.setdefault("E3", []).append(base(f"EP06-E3-{i}", dd, w, keys, ENV_EMB, labels=labs,
            captions=[cap(f"recreación CGI · estadio de Carnegie {st} · interior visible por transparencia · CGP en color convencional", (0, dd))],
            extra={"transparency": {"embryo_skin": 0.6 if gut else 0.15, "gut": 0.0}}))
    # E4 · corte transversal del tronco (aprox. T10, CS16): corte progresivo y rótulos secuenciales al ritmo de la voz
    d = DUR["E4"]
    keys = [k(0, (-700, 900, 3700), (0, 150, 250), 36), k(5.5, (-250, 80, 1500), (0, -40, 250), 34), k(11.0, (-180, 350, 1350), (0, 260, 250), 34),
            k(16.5, (-640, 260, 1350), (-330, 150, 250), 34), k(23.0, (-300, 80, 820), (-200, 30, 250), 32), k(29.0, (-280, 60, 650), (-190, 10, 250), 30),
            k(34.5, (60, 420, 1000), (60, 360, 250), 32), k(d, (-200, 250, 2300), (0, 120, 250), 34)]
    P["E4"] = [base("EP06-E4", d, corte(), keys, ENV_CUT,
                    labels=[lab("intestino", "intestino", (4.0, 11.5)), lab("mesenterio dorsal", "mesenterio_dorsal", (6.5, 13.0)),
                            lab("aorta dorsal", "aorta_dorsal", (11.0, 17.0)), lab("mesonefros", "mesonefros", (15.5, 23.0)),
                            lab("cresta gonadal", "cresta_gonadal", (21.0, 33.5)), lab("epitelio celómico", "mesotelio", (23.5, 33.5)),
                            lab("aorta dorsal", "aorta_dorsal", (35.0, d - 0.3))],
                    captions=[cap(CAP_CUT, (0.3, d - 0.2))], lens={"focal_mm": 60, "fstop": 11, "subject_mm": 1500, "focus_on": "target"})]
    # E5 · distribución observada a 4,5 y 5,5 semanas (Mamsen et al. 2012): dos cortes comparados
    dd = (DUR["E5"] + F) / 2
    for i, (stg, txt) in enumerate((("4.5", "4,5 semanas"), ("5.5", "5,5 semanas"))):
        P.setdefault("E5", []).append(base(f"EP06-E5-{i}", dd, corte(pgc=True, pgc_stage=stg),
            [k(0, (-120, 40, 1900), (0, -40, 250), 32), k(dd, (-40, 20, 1750), (0, -40, 250), 32)], ENV_CUT,
            captions=[cap(txt, (0, dd), (0.07, 0.05), 0.04), cap("CGP (color convencional): distribución observada, posiciones ilustrativas · Mamsen et al. 2012", (0, dd), (0.07, 0.1), 0.018),
                      cap(CAP_CUT, (0, dd))], lens={"focal_mm": 60, "fstop": 11, "subject_mm": 1500, "focus_on": "target"}))
    # E6 · ruta completa como línea de luz (convención gráfica), seguimiento continuo
    d = DUR["E6"]
    P["E6"] = [base("EP06-E6", d, corte(pgc=True, pgc_stage="ruta", ruta_luz=True),
                    [k(0, (0, -500, 1700), (0, -420, 250), 34), k(4.5, (0, -150, 1500), (0, -120, 250), 34), k(8.5, (0, 120, 1450), (0, 100, 250), 34),
                     k(12.5, (-40, 260, 1450), (-60, 220, 250), 34), k(16.0, (-150, 120, 1500), (-120, 60, 250), 34), k(d, (0, 100, 2600), (0, 80, 250), 36)],
                    ENV_CUT, labels=[lab("ruta migratoria", "linea_media", (2.0, d - 0.3))],
                    captions=[cap("línea de luz: ruta migratoria (convención gráfica) · desde el saco vitelino, ventral, fuera del corte", (0.3, d - 0.2), (0.07, 0.92), 0.018),
                              cap(CAP_CUT, (0.3, d - 0.2))], lens={"focal_mm": 60, "fstop": 11, "subject_mm": 1500, "focus_on": "target"})]
    # E7 · línea media resaltada; plano fijo
    d = DUR["E7"]
    P["E7"] = [base("EP06-E7", d, corte(linea_media=True), [k(0, (0, 150, 3000), (0, 150, 250), 36), k(d, (0, 150, 2900), (0, 150, 250), 36)], ENV_CUT,
                    labels=[lab("línea media", "linea_media", (0.8, d - 0.3))], captions=[cap(CAP_CUT, (0.3, d - 0.2))],
                    lens={"focal_mm": 60, "fstop": 11, "subject_mm": 1500, "focus_on": "target"})]
    # E8 · transición de escala: del corte a una sola CGP en el epitelio del intestino posterior (mundo celular)
    d1, d2 = 4.2, DUR["E8"] - 4.2 + F
    P["E8"] = [base("EP06-E8-0", d1, corte(pgc=True, pgc_stage="4.5"), [k(0, (-60, -60, 1300), (-30, -110, 250), 32), k(d1, (-50, -105, 330), (-44, -110, 250), 30)], ENV_CUT,
                    captions=[cap(CAP_CUT, (0, d1))], lens={"focal_mm": 60, "fstop": 11, "subject_mm": 1500, "focus_on": "target"})]
    e8b = json.loads((ROOT / "projects/bysp/ep06/produccion/E8b_microentorno.shot.json").read_text(encoding="utf-8"))
    e8b.update(id="EP06-E8-1", duration=round(d2, 3), ss=1, captions=[cap("recreación CGI · una CGP en la base del epitelio del intestino posterior · colores convencionales", (0, d2))])
    e8b["camera"]["keys"][-1]["t"] = round(d2, 3)
    P["E8"].append(e8b)
    for sid, parts in P.items():
        dd = OUT / sid; dd.mkdir(parents=True, exist_ok=True)
        tot = sum(p["duration"] for p in parts) - F * (len(parts) - 1)
        assert abs(tot - DUR[sid]) < 0.05, (sid, tot)
        for i, p in enumerate(parts):
            (dd / f"{i}_{p['id']}.shot.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    print({s: len(p) for s, p in P.items()}, sum(DUR.values()), "s")


if __name__ == "__main__":
    main()
