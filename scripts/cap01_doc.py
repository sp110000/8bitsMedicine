"""Capítulo 01 con dirección documental (EP07–EP15): cada bloque narrado (E1…En, narración canónica intacta) se divide en
planos de 4–6 s (ritmo de comprensión) que alternan CGI 3D y recursos gráficos elegidos por el contenido de la frase:

  · datos       cifras narradas (DATOS de cap01_planos3d) → barras o tarjetas animadas;
  · cronologia  semanas/meses narrados → línea temporal;
  · hipotesis   «se propone», «hipótesis», «podría», «controversia» → tarjeta rotulada como hipótesis/debate;
  · 3D          mundo según el tema (plantillas existentes y mundos piloto), con CÁMARA PROPIA de cada plano (órbita,
                distancia, altura y óptica sembradas por episodio/bloque/plano) y momento propio del mecanismo (t0).

  python3 scripts/cap01_doc.py specs 07 08 …       → projects/bysp/epNN/doc/E*/NN_epNN_E*.shot.json + doc/plan.json
  python3 scripts/cap01_doc.py graficos 07 …       → output/v11/epNN_doc/graf/*.mp4 (CPU)
  python3 scripts/cap01_doc.py bloques NN DIR3D    → output/v11/epNN_doc/trabajo/{es,limpio}/E*.mp4 (para cap01_sonido/entrega)
"""
import copy, glob, hashlib, json, math, os, re, subprocess, sys

import numpy as np
from PIL import Image, ImageDraw

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "scripts"))
import cap01_planos3d as C  # noqa: E402
import pilotos_doc as D  # noqa: E402
import pilotos_v7 as V  # noqa: E402

FPS, WW, HH = 24, 1080, 1920
PIL_BASE = {"MIGR_ADH": V.p07, "QUIMIO": V.p08, "TERAT": V.p13}
NOTA = dict(C.NOTA, MIGR_ADH="recreación CGI · tiempo acelerado · integrinas en turquesa (color convencional)",
            QUIMIO="recreación CGI · CXCL12 dorado y CXCR4 azul (colores convencionales) · moléculas aumentadas",
            TERAT="recreación CGI esquemática · tiempo comprimido · colores convencionales")
TEMAS = [(r"ameboide|migraci|desplaz|prolongaciones|integrin|matriz", ["MIGR_ADH", "MIGR"]),
         (r"CXCL12|CXCR4|quimio|gradiente|KITLG|ligando|receptor|WNT5A|orientarse|señal", ["QUIMIO", "MICRO"]),
         (r"apoptosis|muer|extravi|tumor|teratoma|germinal fuera", ["TERAT"]),
         (r"metil|ADN|cromatina|impronta|UHRF1|cromosoma X|memoria|borra|marca", ["CROM_A", "CROM_B", "CROM_C", "CROM", "NUCLEO"]),
         (r"gónada|cresta|mesonefros|celómic|ovario|testículo", ["CORTE", "EMB16"]),
         (r"divid|prolifer|ciclo celular", ["CELULA", "NUCLEO"]),
         (r"plegamiento|embrión|semana", ["EMB16", "EMB10"])]
HIPO = re.compile(r"se ha propuesto|se propone|propuso|hipótesis|podría|controversia|sigue abierta|discrepan|no se ha demostrado", re.I)
SEM = re.compile(r"(cuarta|quinta|sexta|séptima|octava|novena|\d+(?:[.,]\d+)?)\s+(semanas?|mes(?:es)?)|(tercer|quinto|segundo)\s+(mes|trimestre)", re.I)


def _rng(*k):
    return np.random.default_rng(int(hashlib.sha1("|".join(map(str, k)).encode()).hexdigest()[:8], 16))


def camara_propia(keys, d, rng, amplio=False):
    """Órbita/altura/distancia/óptica propias del plano alrededor del mismo objetivo (no se repite trayectoria).
    `amplio`: planos rehechos por el control de originalidad (otro lado del sujeto, otra escala)."""
    keys = C.camara(keys, d)
    if amplio:
        yaw = math.radians(rng.uniform(70, 160) * rng.choice([-1, 1]))
        esc, alt, dfov = rng.choice([rng.uniform(0.55, 0.7), rng.uniform(1.35, 1.7)]), rng.uniform(-0.3, 0.35), rng.uniform(-8, 8)
    else:
        yaw = math.radians(rng.uniform(18, 48) * rng.choice([-1, 1]))
        esc, alt, dfov = rng.uniform(0.86, 1.16), rng.uniform(-0.12, 0.18), rng.uniform(-5, 4)
    cy, sy = math.cos(yaw), math.sin(yaw); out = []
    for k in keys:
        e, g = np.array(k["eye"], float), np.array(k["target"], float); v = e - g
        v = np.array([cy * v[0] + sy * v[2], v[1], -sy * v[0] + cy * v[2]]) * esc
        v[1] += alt * np.linalg.norm(v)
        out.append(dict(k, eye=(g + v).round(3).tolist(), fov=round(float(k.get("fov", 40)) + dfov, 2)))
    return out


def plano3d(nn, s, tpl, d, rng, chip, idx, amplio=False):
    if tpl in PIL_BASE:
        sp = PIL_BASE[tpl](); sp.update(duration=round(d, 3), t0=0.0)
        sp["camera"]["keys"] = camara_propia(sp["camera"]["keys"], d, rng, amplio)
        sp["labels"] = []
    else:
        sp = C.plano(nn, s, tpl, d)
        sp["camera"]["keys"] = camara_propia(sp["camera"]["keys"], d, rng, amplio)
        sp["t0"] = round(float(rng.uniform(0.0, 6.0)), 2)          # momento propio del mecanismo
    sp["captions"] = ([{"text": C.limpio(chip), "t": [0.4, round(d - 0.3, 2)], "pos": [0.07, 0.18], "size": 0.03}] if chip else []) + \
                     [{"text": NOTA[tpl], "t": [0.2, round(d - 0.2, 2)], "pos": [0.07, 0.955], "size": 0.018}]
    sp.update(id=f"EP{nn}-{s['id']}-{idx}", title=f"EP{nn} · {s['id']} · {idx}")
    sp["notes"] = dict(sp.get("notes") or {}, guion=f"narración canónica EP{nn} {s['id']} (sin cambios)", plantilla=tpl, direccion="documental")
    return sp


PILOTO_G = {("07", "E1"): ("P07", "timeline07"), ("07", "E3"): ("P07", "ciclo07"), ("07", "E4"): ("P07", "traza07"),
            ("08", "E1"): ("P08", "curva08"), ("08", "E2"): ("P08", "split08"), ("08", "E3"): ("P08", "via08"),
            ("13", "E2"): ("P13", "mapa13"), ("13", "E3"): ("P13", "cifra13"), ("13", "E4"): ("P13", "hipotesis13")}


def recurso_grafico(nn, s):
    txt = s["narration"]
    if (nn, s["id"]) in PILOTO_G:
        return "piloto"
    if (nn, s["id"]) in C.DATOS:
        return "datos"
    if len(SEM.findall(txt)) >= 2:
        return "cronologia"
    if HIPO.search(txt):
        return "hipotesis"
    return "concepto"


def candidatos(nn, s, i):
    base = C.MAPA[nn][i]; out = [base]
    for rx, tpls in TEMAS:
        if re.search(rx, s["narration"] + " " + s.get("visual", ""), re.I):
            out += [t for t in tpls if t not in out]
    return out


EMB = ("EMB10", "EMB16")
ALT_EMB = ["SACO", "CORTE", "RUTA", "MEDIA"]   # anatomía alternativa al embrión completo (control de originalidad)

# planos rehechos tras el control de originalidad (id → ronda); la ronda cambia semilla y cámara
_RH = f"{R}/projects/bysp/doc_rehacer.json"
REHACER = json.load(open(_RH)) if os.path.exists(_RH) else {}
# plantilla elegida a mano por frase del guion cuando la automática repetía imagen entre episodios
_FZ = f"{R}/projects/bysp/doc_forzar.json"
FORZAR = json.load(open(_FZ)) if os.path.exists(_FZ) else {}
# reutilización declarada con razón pedagógica (CLAUDE.md, originalidad): id → {de, razon}
_RU = f"{R}/projects/bysp/doc_reuso.json"
REUSO = json.load(open(_RU)) if os.path.exists(_RU) else {}


def specs(eps):
    for nn in eps:
        plan = json.load(open(f"{R}/plans/ep{nn}/ep{nn}_narracion.json")); dd = f"{R}/projects/bysp/ep{nn}/doc"
        resumen = []; usados = {"emb": False, "alt": int(nn)}
        for i, s in enumerate(plan["shots"]):
            d = float(json.load(open(glob.glob(f"{R}/projects/bysp/ep{nn}/final/{s['id']}/*.shot.json")[0]))["duration"])
            n = max(1, round(d / 5.0)); ds = [round(d / n, 3)] * n; ds[-1] = round(d - sum(ds[:-1]), 3)
            graf = recurso_grafico(nn, s); cand = candidatos(nn, s, i); labels = s.get("labels") or []
            os.makedirs(f"{dd}/{s['id']}", exist_ok=True)
            for f in glob.glob(f"{dd}/{s['id']}/*.json"):
                os.remove(f)
            k3 = 0
            for j, dj in enumerate(ds):
                ronda = REHACER.get(f"EP{nn}-{s['id']}-{j}", 0)
                rng = _rng("cap01doc", nn, s["id"], j, *(["r", ronda] if ronda else []))
                if n > 1 and j == 1 or (n == 1 and graf in ("datos", "piloto")):
                    resumen.append({"E": s["id"], "j": j, "tipo": graf, "dur": dj}); continue
                tpl = cand[k3 % len(cand)]; chip = labels[k3 % len(labels)] if labels else None; k3 += 1
                if tpl in EMB:                                   # embrión completo: un solo plano de orientación por episodio
                    if usados["emb"]:
                        tpl = ALT_EMB[usados["alt"] % len(ALT_EMB)]; usados["alt"] += 1
                    usados["emb"] = True
                tpl = FORZAR.get(f"EP{nn}-{s['id']}-{j}", tpl)
                sp = plano3d(nn, s, tpl, dj, rng, chip, j, amplio=bool(ronda))
                if sp["id"] in REUSO:
                    sp["notes"]["reuso"] = REUSO[sp["id"]]
                json.dump(sp, open(f"{dd}/{s['id']}/{j:02d}_ep{nn}_{s['id']}.shot.json", "w"), ensure_ascii=False, indent=1)
                resumen.append({"E": s["id"], "j": j, "tipo": "3d", "plantilla": tpl, "dur": dj, "chip": chip})
        json.dump(resumen, open(f"{dd}/plan.json", "w"), ensure_ascii=False, indent=1)
        n3 = sum(1 for r in resumen if r["tipo"] == "3d")
        print(nn, len(resumen), "planos;", n3, "3D;", len(resumen) - n3, "gráficos; media", round(sum(r["dur"] for r in resumen) / len(resumen), 2), "s")


# ─────────────────────────────── gráficos genéricos (texto y cifras SOLO del guion canónico)
ACC = {"07": (224, 160, 96), "08": (232, 196, 82), "09": (120, 200, 170), "10": (150, 180, 240), "11": (200, 140, 220),
       "12": (240, 150, 150), "13": (196, 150, 200), "14": (160, 210, 120), "15": (230, 200, 140)}


def _lienzo(acc):
    a = np.linspace(0, 1, HH)[:, None, None]; top = np.array([14, 16, 22]) + np.array(acc) * 0.06; bot = top * 0.4
    return Image.fromarray(((top * (1 - a) + bot * a) * np.ones((1, WW, 1))).astype(np.uint8), "RGB")


def _envolver(texto, px, ancho):
    pal = texto.split(); lin, cur = [], ""
    for w in pal:
        t = (cur + " " + w).strip()
        if D.F(px).getlength(t) > ancho and cur:
            lin.append(cur); cur = w
        else:
            cur = t
    return lin + ([cur] if cur else [])


def g_datos(nn, s, t, dur):
    acc = ACC[nn]; im = _lienzo(acc); d = ImageDraw.Draw(im); k = D.sv(t, 0, 0.5)
    tit = (s.get("labels") or ["datos"])[0]
    D.txt(d, (80, 330), C.limpio(tit), 60, D.FG, k); d.line([(80, 415), (80 + 560 * k, 415)], fill=acc, width=5)
    y = 560
    for i, ln in enumerate(C.DATOS[(nn, s["id"])]):
        ln = C.limpio(ln); ki = D.sv(t, 0.5 + 0.9 * i, 1.1 + 0.9 * i)
        m = re.search(r"(\d+(?:,\d+)?)\s*%\s*→\s*(\d+(?:,\d+)?)\s*%", ln)
        if m:                                               # barra antes → después (cifras narradas)
            a, b = (float(x.replace(",", ".")) for x in m.groups()); top = max(a, b)
            D.txt(d, (80, y), ln.split(":")[0], 38, D.DIM, ki)
            for j, (v, lab) in enumerate(((a, m.group(1) + " %"), (b, m.group(2) + " %"))):
                kk = D.sv(t, 0.8 + 0.9 * i + 0.5 * j, 1.6 + 0.9 * i + 0.5 * j); x0 = 120 + j * 420; h = 520 * v / top * kk
                d.rectangle([x0, y + 640 - h, x0 + 260, y + 640], fill=acc if j else (110, 110, 120))
                D.txt(d, (x0 + 130, y + 600 - h), lab, 48, D.FG, kk, "mm")
            y += 760
        else:
            for ln2 in _envolver(ln, 44, 900):
                D.txt(d, (80, y), ln2, 44, D.FG, ki); y += 64
            y += 50
    D.pie(d, f"cifras citadas en la narración canónica EP{nn}", k)
    return im


def g_cronologia(nn, s, t, dur):
    acc = ACC[nn]; im = _lienzo(acc); d = ImageDraw.Draw(im); k = D.sv(t, 0, 0.5)
    D.txt(d, (80, 330), "Cronología", 60, D.FG, k); d.line([(80, 415), (80 + 420 * k, 415)], fill=acc, width=5)
    frases = [f.strip() for f in re.split(r"(?<=[.;:])\s+", s["narration"]) if SEM.search(f)][:4]
    x0, y0 = 140, 600
    for i, f in enumerate(frases):
        ki = D.sv(t, 0.4 + 0.8 * i, 1.0 + 0.8 * i); y = y0 + i * 270; m = SEM.search(f).group(0)
        d.ellipse([x0 - 16, y - 16, x0 + 16, y + 16], fill=acc if ki > 0.5 else (70, 70, 80))
        if i < len(frases) - 1:
            d.line([(x0, y + 20), (x0, y + 20 + 230 * D.sv(t, 1.0 + 0.8 * i, 1.3 + 0.8 * i))], fill=acc, width=4)
        D.txt(d, (x0 + 50, y - 36), m, 44, acc, ki)
        for j, ln in enumerate(_envolver(C.limpio(f), 30, 820)[:3]):
            D.txt(d, (x0 + 50, y + 20 + 40 * j), ln, 30, D.FG, ki)
    D.pie(d, f"narración canónica EP{nn}", k)
    return im


def g_hipotesis(nn, s, t, dur):
    acc = ACC[nn]; im = _lienzo(acc); d = ImageDraw.Draw(im); k = D.sv(t, 0, 0.5)
    deb = re.search(r"controversia|sigue abierta|discrepan", s["narration"], re.I)
    tag = "EN DEBATE" if deb else "HIPÓTESIS"
    d.rounded_rectangle([80, 520, 80 + 60 + D.F(46).getlength(tag), 610], 18, outline=acc, width=4); D.txt(d, (110, 565), tag, 46, acc, k, "lm")
    frase = next((f for f in re.split(r"(?<=[.;])\s+", s["narration"]) if HIPO.search(f)), s.get("visual", ""))
    y = 700
    for i, ln in enumerate(_envolver(C.limpio(frase), 50, 900)[:7]):
        D.txt(d, (80, y), ln, 50, D.FG, D.sv(t, 0.4 + 0.25 * i, 0.9 + 0.25 * i)); y += 74
    if s.get("visual"):
        for ln in _envolver(C.limpio(s["visual"]), 32, 900)[:3]:
            D.txt(d, (80, y + 60), ln, 32, D.DIM, D.sv(t, 1.6, 2.2)); y += 48
    D.pie(d, f"rotulado según la narración canónica EP{nn}: no es un hecho demostrado" if not deb else f"pregunta abierta · narración canónica EP{nn}", k)
    return im


def g_concepto(nn, s, t, dur):
    """Tarjeta de concepto: términos del bloque y su anotación visual del guion (esquema cualitativo, sin cifras)."""
    acc = ACC[nn]; im = _lienzo(acc); d = ImageDraw.Draw(im); k = D.sv(t, 0, 0.5); lab = [C.limpio(x) for x in (s.get("labels") or [])]
    D.txt(d, (80, 330), lab[0] if lab else "en síntesis", 60, D.FG, k); d.line([(80, 415), (80 + 520 * k, 415)], fill=acc, width=5)
    y = 560
    for i, ln in enumerate(_envolver(C.limpio(s.get("visual", "")), 46, 900)[:6]):
        D.txt(d, (80, y), ln, 46, D.FG, D.sv(t, 0.4 + 0.25 * i, 0.9 + 0.25 * i)); y += 70
    x, y = 80, y + 80
    for i, l in enumerate(lab[1:5]):
        w = D.F(36).getlength(l) + 50; kk = D.sv(t, 1.4 + 0.3 * i, 1.8 + 0.3 * i)
        if x + w > 1000: x, y = 80, y + 90
        if kk > 0:
            d.rounded_rectangle([x, y, x + w, y + 66], 30, outline=acc, width=3); D.txt(d, (x + 25, y + 33), l, 36, D.FG, kk, "lm")
        x += w + 20
    D.pie(d, f"esquema cualitativo · narración canónica EP{nn}", k)
    return im


def g_piloto(nn, s, t, dur):
    P, fn = PILOTO_G[(nn, s["id"])]
    return getattr(D, fn)(P, t, dur)


def graficos(eps):
    G = {"datos": g_datos, "cronologia": g_cronologia, "hipotesis": g_hipotesis, "concepto": g_concepto, "piloto": g_piloto}
    for nn in eps:
        plan = {s["id"]: s for s in json.load(open(f"{R}/plans/ep{nn}/ep{nn}_narracion.json"))["shots"]}
        out = f"{R}/output/v11/ep{nn}_doc/graf"; os.makedirs(out, exist_ok=True)
        for r in json.load(open(f"{R}/projects/bysp/ep{nn}/doc/plan.json")):
            if r["tipo"] == "3d":
                continue
            s = plan[r["E"]]; mp4 = f"{out}/{r['E']}_{r['j']:02d}.mp4"; n = int(round(r["dur"] * FPS))
            pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WW}x{HH}", "-r", str(FPS),
                                   "-i", "-", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", mp4], stdin=subprocess.PIPE)
            for i in range(n):
                pr.stdin.write(np.asarray(G[r["tipo"]](nn, s, i / FPS, r["dur"]).convert("RGB")).tobytes())
            pr.stdin.close(); pr.wait(); print(mp4)


def bloques(nn, dir3d):
    """Une los planos de cada bloque narrado en el orden del plan → trabajo/{es,limpio}/E*.mp4."""
    W = f"{R}/output/v11/ep{nn}_doc/trabajo"; os.makedirs(f"{W}/es", exist_ok=True); os.makedirs(f"{W}/limpio", exist_ok=True)
    plan = json.load(open(f"{R}/projects/bysp/ep{nn}/doc/plan.json")); faltan = []
    for E in dict.fromkeys(r["E"] for r in plan):
        partes = []
        for r in [x for x in plan if x["E"] == E]:
            src = (f"{R}/output/v11/ep{nn}_doc/graf/{E}_{r['j']:02d}.mp4" if r["tipo"] != "3d" else f"{dir3d}/ep{nn}/{E}_{r['j']:02d}.mp4")
            if not os.path.exists(src):
                faltan.append(src); continue
            dst = f"{W}/.{E}_{r['j']:02d}.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-t", str(r["dur"]), "-vf", f"scale={WW}:{HH},fps={FPS},setsar=1,format=yuv420p",
                            "-an", "-c:v", "libx264", "-crf", "15", dst], check=True)
            partes.append(dst)
        lst = f"{W}/.{E}.txt"; open(lst, "w").write("".join(f"file '{p}'\n" for p in partes))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", f"{W}/es/{E}.mp4"], check=True)
        subprocess.run(["cp", f"{W}/es/{E}.mp4", f"{W}/limpio/{E}.mp4"], check=True)
    print(nn, "bloques listos" if not faltan else f"FALTAN {len(faltan)}: {faltan[:3]}")
    return not faltan


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "specs":
        specs(sys.argv[2:])
    elif c == "graficos":
        graficos(sys.argv[2:])
    else:
        bloques(sys.argv[2], sys.argv[3])
