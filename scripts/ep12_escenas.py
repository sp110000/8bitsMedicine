"""EP12 «La impronta» — escenas E1–E6 (1080×1920, 24 fps), estilo EP00–EP05 con más imagen y menos texto:
FISH e inmunofluorescencia simuladas, cromosomas animados y mapa de calor. Cifras solo del guion
(22 regiones; 6 con > 20 %; IGF2R y PEG10; ~87 % en el espermatozoide; cromosoma 15; 11p15).

  E1  núcleo con FISH de ARN: gen bialélico (dos señales) frente a gen con impronta (una señal); región de control
      metilada solo en un alelo (materno rosa, paterno azul; colores convencionales)
  E2  árbol familiar: la mujer recibe improntas paternas; sus óvulos deben llevar maternas → borrar y reescribir
  E3  mapa de calor de 22 regiones de control: a las 5,5 semanas 6 conservan > 20 %; a las 7 casi todas borradas
      salvo IGF2R y PEG10; el borrado humano ocurre en la colonización, antes que en el ratón
  E4  línea masculina: remetilación desde el 2.º trimestre; espermatozoide ~87 %
  E5  cariotipo FISH: deleción de 15q en la copia paterna → Prader-Willi; en la materna → Angelman; 11p15 →
      Beckwith-Wiedemann (sobrecrecimiento)
  E6  flexibilidad (la célula cambia de forma y de destino posible); riesgo propuesto si una célula extraviada sobrevive
Uso: python3 scripts/ep12_escenas.py <trabajo> [E1,E2,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import ImageFilter
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep11_escenas as e11
import ep03_escenas as e3
from ep08_escenas import (b, W, H, ORO, TINTA, Lapiz, texto, tramo, fondo, mezcla, titulo, etiqueta, celula, pie,
                          ROJO, VERDE, CEL, cache)
from ep11_escenas import DAPI, MC, MET, chip, elip

NN = "12"
PLAN = json.loads((ROOT / f"plans/ep{NN}/ep{NN}_narracion.json").read_text())
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
dur = e11.dur; tv = b.tv
MAT = (255, 110, 190); PAT = (80, 160, 255); SEN = (90, 255, 120); FISH_R = (255, 60, 60); FISH_G = (80, 255, 110)


def nucleo_fish(seed, señales, r=360, c=(540, 1050)):
    """Núcleo DAPI con señales puntiformes [(x, y, color, intensidad)]."""
    m = elip(c[0], c[1], r, r * 1.1); img = cache(("nucfish", seed, r), lambda: e3.fluo_base([(m, 0.5, DAPI)], seed=seed)).copy()
    L = Lapiz()
    for x, y, col, a in señales:
        if a > 0.02: L.circ((x, y), 34, col, 0.35 * a); L.circ((x, y), 15, col, a); L.circ((x, y), 6, (255, 255, 255), 0.8 * a)
    return L.sobre(img).filter(ImageFilter.GaussianBlur(1.0))


def cromosoma(L, x, y, h, col, a, w=46, marcas=0.0, col_m=MET, delec=None, centro=0.35):
    """Cromosoma metafásico vertical con centrómero; `delec`=(y0,y1) fracción eliminada; marcas de metilación."""
    if a <= 0.02: return
    yc = y + h * centro
    for y0, y1 in ((y, yc - 8), (yc + 8, y + h)):
        segs = [(y0, y1)]
        if delec:
            d0, d1 = y + h * delec[0], y + h * delec[1]; segs = [(y0, min(y1, d0)), (max(y0, d1), y1)]
        for s0, s1 in segs:
            if s1 > s0: L.rect(x - w / 2, s0, x + w / 2, s1, col, a)
    L.circ((x, yc), w * 0.32, col, a)
    for k in range(4):
        if marcas > 0.02: L.circ((x + w / 2 + 14, y + h * (0.55 + 0.08 * k)), 9, col_m, a * marcas)


# ── E1 · una sola copia se expresa ───────────────────────────────────────────────────────────────────────────
def E1(t, T):
    sid = "E1"; Te = dur(sid); tg = tv(sid, "Pero en un grupo"); tr = tv(sid, "se controla mediante"); k = tramo(t, tr - 0.4, tr + 0.4)
    imp = tramo(t, tg + 0.5, tg + 1.5)
    s = [(380, 900, SEN, tramo(t, 0.5, 1.2)), (700, 1180, SEN, tramo(t, 0.8, 1.5) * (1 - imp))]       # gen con dos señales → una
    A = nucleo_fish(21, s)
    B = fondo(); L = Lapiz()
    for j, (col, met) in enumerate(((MAT, 1.0), (PAT, 0.0))):
        y = 900 + 300 * j; L.linea([(120, y), (960, y)], col, 26, 1)
        L.rect(450, y - 30, 630, y + 30, (255, 255, 255), 0.25)
        for x in (480, 520, 560, 600): L.circ((x, y - 46), 13, MET, met * tramo(t, tr + 0.6, tr + 1.4))
        L.rect(700, y - 34, 860, y + 34, SEN if j == 1 else (70, 70, 90), 0.9)
    B = L.sobre(B); img = mezcla(A, B, k)
    chip(T, (60, 1600), "expresión de un gen (FISH de ARN)", SEN, tramo(t, 0.6, 1.2) * (1 - k), 28)
    chip(T, (60, 1650), "impronta: una sola copia activa", ORO, imp * (1 - k), 30)
    chip(T, (120, 830), "alelo materno", MAT, k, 28); chip(T, (120, 1130), "alelo paterno", PAT, k, 28)
    texto(T, (540, 1400), "región de control metilada", 30, MET, k * tramo(t, tr + 0.6, tr + 1.2))
    pie(T, "FISH simulada · esquema · colores convencionales (materno rosa, paterno azul)")
    return img


# ── E2 · el problema de la línea germinal ─────────────────────────────────────────────────────────────────────
def E2(t, T):
    sid = "E2"; Te = dur(sid); tu = tv(sid, "La única solución"); tv_ = tv(sid, "En el varón"); img = fondo(); L = Lapiz()
    L.rect(240, 560, 360, 680, PAT, tramo(t, 0.3, 0.8)); L.circ((780, 620), 60, MAT, tramo(t, 0.3, 0.8))   # abuelo / abuela
    L.linea([(300, 680), (300, 740), (780, 740), (780, 680)], TINTA, 3, tramo(t, 0.6, 1.0)); L.linea([(540, 740), (540, 840)], TINTA, 3, tramo(t, 0.6, 1.0))
    L.circ((540, 910), 70, MAT, tramo(t, 0.8, 1.3))                                                    # la mujer
    borra = tramo(t, tu, tu + 1.2); escribe = tramo(t, tu + 1.4, tu + 2.6)
    for j in range(2):                                                                                 # sus cromosomas
        x = 420 + 240 * j; col = PAT if j == 0 else MAT
        cromosoma(L, x, 1050, 280, col, tramo(t, 1.0, 1.6), marcas=1.0 if j == 1 else 0)
        if j == 0: cromosoma(L, x, 1050, 280, PAT, 0.0, marcas=0)
        for k in range(4):
            y = 1050 + 280 * (0.55 + 0.08 * k)
            if j == 0:
                L.circ((x + 37, y), 9, PAT, (1 - borra) * tramo(t, 1.0, 1.6)); L.circ((x + 37, y), 9, MAT, escribe)
    for i in range(3):                                                                                  # óvulos
        q = (300 + 240 * i, 1560); L.circ(q, 66, (250, 220, 200), tramo(t, tu - 1.0, tu - 0.4), (200, 160, 150), 3)
        for k in range(3): L.circ((q[0] - 24 + 24 * k, q[1]), 8, MAT, escribe)
    img = L.sobre(img)
    chip(T, (60, 430), "improntas paternas", PAT, tramo(t, 1.0, 1.6)); chip(T, (600, 430), "→ óvulos: maternas", MAT, tramo(t, tu - 1.0, tu - 0.4))
    texto(T, (540, 1720), "borrar y reescribir", 40, ORO, tramo(t, tu, tu + 0.6))
    texto(T, (540, 1780), "en el varón, a la inversa", 28, TINTA, tramo(t, tv_, tv_ + 0.6))
    pie(T, "esquema · colores convencionales")
    return img


# ── E3 · mapa de calor de 22 regiones ─────────────────────────────────────────────────────────────────────────
def color_met(v):
    v = float(np.clip(v, 0, 1)); return tuple(int(a + (b_ - a) * v) for a, b_ in zip((25, 30, 70), MC))


def E3(t, T):
    sid = "E3"; Te = dur(sid); t55 = tv(sid, "A las cinco semanas"); t7 = tv(sid, "Hacia la séptima"); th = tv(sid, "En humanos, por tanto")
    img = fondo(); L = Lapiz(); rng = np.random.default_rng(12)
    ini = rng.uniform(0.5, 0.95, 22); quedan = set(rng.choice(22, 6, replace=False)); excep = {sorted(quedan)[0]: "IGF2R", sorted(quedan)[3]: "PEG10"}
    a1 = tramo(t, t55 - 1.0, t55); a2 = tramo(t, t7, t7 + 1.2)
    for i in range(22):
        c, f = i % 2, i // 2; x, y = 240 + 330 * c, 560 + 82 * f
        v = ini[i] * (1 - a1 * (0.0 if i in quedan else 0.8)) * (1 - a2 * (0.0 if i in excep else 0.85))
        L.rect(x, y, x + 270, y + 66, color_met(v), tramo(t, 0.3 + 0.05 * i, 0.6 + 0.05 * i))
    kh = tramo(t, th - 0.3, th + 0.5); L.rect(0, 1480, W, 1900, (6, 8, 16), 0.9 * kh)
    L.linea([(120, 1640), (960, 1640)], TINTA, 3, kh)
    L.rect(300, 1610, 420, 1670, MC, kh); L.rect(700, 1610, 820, 1670, (150, 150, 170), kh * tramo(t, th + 1.0, th + 1.6))
    img = L.sobre(img)
    for i, nom in excep.items():
        c, f = i % 2, i // 2; texto(T, (240 + 330 * c + 135, 560 + 82 * f + 33), nom, 28, (255, 255, 255), a2)
    texto(T, (540, 470), "22 regiones de control · 5,5 semanas: solo 6 con > 20 %", 30, TINTA, tramo(t, t55, t55 + 0.6) * (1 - a2))
    texto(T, (540, 470), "7.ª semana: casi todas borradas", 32, MC, a2)
    texto(T, (360, 1720), "humano", 28, MC, kh); texto(T, (760, 1720), "ratón (más tarde)", 28, TINTA, kh * tramo(t, th + 1.0, th + 1.6))
    texto(T, (540, 1580), "momento del borrado · colonización de la gónada", 26, TINTA, kh)
    pie(T, "mapa de calor ilustrativo · recuentos del guion; valores por región no reales")
    return img


# ── E4 · reescritura masculina ───────────────────────────────────────────────────────────────────────────────
def E4(t, T):
    sid = "E4"; Te = dur(sid); tm = tv(sid, "En la línea masculina"); ts = tv(sid, "el espermatozoide maduro"); img = fondo(); L = Lapiz()
    e11.helice(L, 60, 1020, 900, 1, t * 1.5, 90, 240, lambda i: tramo(t, tm + 0.1 * (i % 25), tm + 0.5 + 0.1 * (i % 25)) * (i % 2 == 0), col_m=PAT)
    k = tramo(t, ts - 0.3, ts + 0.5); x = 300 + 60 * np.sin(t * 2)
    L.circ((x, 1350), 60, (220, 220, 240), k); L.linea([(x + 60 + 40 * s, 1350 + 30 * np.sin(6 * s + t * 8)) for s in np.linspace(0, 12, 60)], (220, 220, 240), 6, k)
    L.rect(120, 1560, 120 + 840 * 0.87 * tramo(t, ts + 0.6, ts + 1.6), 1620, PAT, k); L.rect(120, 1560, 960, 1620, (60, 66, 90), 0.4 * k)
    img = L.sobre(img)
    chip(T, (60, 430), "línea masculina · desde el 2.º trimestre", PAT, tramo(t, tm, tm + 0.6))
    texto(T, (120 + 840 * 0.87, 1520), "~87 %", 46, PAT, k * tramo(t, ts + 1.2, ts + 1.8), "rm")
    pie(T, "esquema · remetilación (azul) · cifra del guion")
    return img


# ── E5 · enfermedades de la impronta: FISH en metafase ───────────────────────────────────────────────────────
def E5(t, T):
    sid = "E5"; Te = dur(sid); tp = tv(sid, "Prader-Willi"); ta = tv(sid, "Angelman"); tb = tv(sid, "11p15"); kb = tramo(t, tb - 0.5, tb + 0.3)
    img = cache("metafase", lambda: e3.fluo_base([(elip(540, 1000, 480, 520), 0.12, DAPI)], seed=33)).copy(); L = Lapiz()
    if kb < 1:
        a = 1 - kb
        for j, (pad_del, nom, tt, col) in enumerate(((True, "Prader-Willi", tp, PAT), (False, "Angelman", ta, MAT))):
            x0 = 300 + 480 * j; g = tramo(t, tt - 0.8, tt)
            for i, (cc, dele) in enumerate(((PAT, pad_del), (MAT, not pad_del))):
                xx = x0 - 70 + 140 * i; cromosoma(L, xx, 800, 420, (140, 150, 220), a, 50, delec=(0.40, 0.52) if dele and g > 0.5 else None)
                L.circ((xx, 800 + 420 * 0.46), 18, FISH_R, a * (0 if (dele and g > 0.5) else 1)); L.circ((xx, 800 + 420 * 0.85), 16, FISH_G, a)
                L.rect(xx - 25, 1250, xx + 25, 1262, cc, a)
    if kb > 0:
        for i, cc in enumerate((PAT, MAT)): cromosoma(L, 440 + 200 * i, 760, 440, (140, 150, 220), kb, 54, centro=0.4); L.circ((440 + 200 * i, 780), 20, ORO, kb)
        s = 1 + 0.25 * tramo(t, tb + 1.2, tb + 2.6); L.circ((540, 1500), 60 * s, CEL, kb * 0.9)
    img = L.sobre(img).filter(ImageFilter.GaussianBlur(0.7))
    if kb < 1:
        a = 1 - kb
        texto(T, (300, 1330), "deleción paterna", 26, PAT, a * tramo(t, tp - 0.8, tp)); texto(T, (300, 1380), "Prader-Willi", 38, (255, 255, 255), a * tramo(t, tp, tp + 0.5))
        texto(T, (780, 1330), "deleción materna", 26, MAT, a * tramo(t, ta - 0.8, ta)); texto(T, (780, 1380), "Angelman", 38, (255, 255, 255), a * tramo(t, ta, ta + 0.5))
        chip(T, (60, 430), "cromosoma 15 · FISH: señal roja en la región, verde de control", TINTA, a * tramo(t, 0.6, 1.2), 26)
    texto(T, (540, 700), "11p15", 44, ORO, kb); texto(T, (540, 1650), "Beckwith-Wiedemann · sobrecrecimiento", 32, (255, 255, 255), kb * tramo(t, tb + 1.2, tb + 1.8))
    pie(T, "FISH en metafase simulada · esquema")
    return img


# ── E6 · flexibilidad y riesgo ───────────────────────────────────────────────────────────────────────────────
def E6(t, T):
    sid = "E6"; Te = dur(sid); tr = tv(sid, "Pero se ha propuesto"); img = fondo(); L = Lapiz(); k = tramo(t, tr - 0.3, tr + 0.4)
    cols = [(255, 120, 200), (90, 255, 140), (90, 170, 255), (255, 210, 90)]
    for i, c in enumerate(cols):
        ang = 2 * np.pi * i / 4 + t * 0.3; q = (540 + 300 * np.cos(ang), 1000 + 300 * np.sin(ang))
        L.circ(q, 50, c, 0.5 * (1 - k)); L.linea([(540, 1000), q], c, 3, 0.4 * (1 - k))
    fase = t * 2.2; celula(L, (540 + 380 * k, 1000 + 450 * k), 110 - 30 * k, CEL, 1, fase, [(fase % 6.28, 0.5), ((fase + 2) % 6.28, 0.4)])
    L.circ((540 + 380 * k, 1000 + 450 * k), 150, ROJO, 0.25 * k * (0.6 + 0.4 * np.sin(t * 5)))
    img = L.sobre(img)
    texto(T, (540, 1550), "flexible", 44, ORO, tramo(t, 0.5, 1.1) * (1 - k))
    etiqueta(T, (60, 1700), "riesgo propuesto: célula extraviada que sobrevive", ORO, tramo(t, tr, tr + 0.6), 28)
    pie(T, "esquema")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6}
b.ESC = ESC

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
    (Path(sys.argv[1]) / "escenas.json").write_text(json.dumps({"ep": NN, "estilo": "escenas por oración (EP00–EP05)"}))
