"""EP09 «Sobrevivir al viaje» — escenas E1–E7 (1080×1920, 24 fps), estilo EP00–EP05: una imagen por oración del guion
canónico, sincronizada con la voz A. Cifras solo del guion (casi 4 veces; ~6 días frente a ~12 horas).

  E1  la célula viaja rodeada de su entorno (células vecinas que la sostienen)
  E2  KITLG soluble y anclado a la membrana de las vecinas; ambas necesarias; nicho que acompaña a la célula (ratón)
  E3  fuera de la ruta pierde KITLG → Bax → apoptosis; línea media ≈ 4× lateral; sin Bax más ectópicas que luego
      desaparecen; NANOS3 protege a las que migran bien
  E4  CXCL12 induce genes antiapoptóticos en células humanas semejantes a germinales (sugiere)
  E5  división durante la migración: ~6 días (humano) frente a ~12 h (ratón); importancia para el borrado epigenético
  E6  balance proliferación / apoptosis; ratón: mueren casi todas las extraviadas; humano: se supone, no observado
  E7  las que permanecen en la ruta llegan a la gónada
Uso: python3 scripts/ep09_escenas.py <trabajo> [E1,E2,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep08_escenas as e8
from ep08_escenas import (b, W, H, ORO, TINTA, Lapiz, texto, tramo, fondo, mezcla, titulo, etiqueta, celula, pie,
                          ROJO, VERDE, LIG, REC, KITC, CEL, receptor, cgp, gradiente)

NN = "09"
PLAN = json.loads((ROOT / f"plans/ep{NN}/ep{NN}_narracion.json").read_text())
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
dur = e8.dur; tv = b.tv
VEC = (150, 120, 140); NAN = (130, 220, 255); BAXC = (240, 90, 90)


def vecinas(L, c, a, n=9, r=60, R=190, fase=0.0):
    for i in range(n):
        ang = 2 * np.pi * i / n + fase; celula(L, (c[0] + R * np.cos(ang), c[1] + R * np.sin(ang)), r, VEC, a, i, nucleo=True, borde=(190, 170, 180))


def apoptosis(L, q, r, u, a=1.0):
    """u∈[0,1]: retracción, burbujas de membrana y fragmentación en cuerpos apoptóticos."""
    if u < 0.5:
        celula(L, q, r * (1 - 0.35 * u / 0.5), CEL, a, 0)
        for k in range(7):
            ang = k * 0.9; L.circ((q[0] + r * 0.8 * np.cos(ang), q[1] + r * 0.8 * np.sin(ang)), r * 0.25 * u / 0.5, CEL, a)
    else:
        v = (u - 0.5) / 0.5
        for k in range(6):
            ang = k * 1.05; L.circ((q[0] + r * (0.3 + 0.7 * v) * np.cos(ang), q[1] + r * (0.3 + 0.7 * v) * np.sin(ang)), r * 0.28, CEL, a * (1 - 0.6 * v), (110, 70, 130), 2)


def E1(t, T):
    sid = "E1"; Te = dur(sid); img = fondo(); L = Lapiz(); x = 300 + 400 * tramo(t, 0.5, Te - 0.5); c = (x, 1080)
    L.circ(c, 260, LIG, 0.08 * tramo(t, 1.0, 2.0)); vecinas(L, c, tramo(t, 0.5, 1.4), fase=t * 0.2)
    celula(L, c, 80, CEL, 1, t * 2, [(0, 0.3)]); img = L.sobre(img)
    titulo(T, "sobrevivir al viaje", tramo(t, 0.2, 0.8)); texto(T, (60, 450), "cada célula depende de su entorno", 32, TINTA, tramo(t, 1.0, 1.6), "lm")
    texto(T, (60, 1650), "célula germinal (clara) · células vecinas", 28, TINTA, tramo(t, 1.4, 2.0), "lm"); pie(T, "esquema · colores convencionales")
    return img


def E2(t, T):
    sid = "E2"; Te = dur(sid); tr = tv(sid, "En el ratón"); ta = tv(sid, "Ambas son necesarias"); tn = tv(sid, "un nicho"); img = fondo(); L = Lapiz()
    k = tramo(t, tn - 0.5, tn + 0.3)
    if k < 1:
        a = 1 - k; c = (540, 1050); celula(L, c, 150, CEL, a, t)
        for i in range(10):
            ang = np.pi * (0.15 + 0.07 * i) + np.pi; m = (c[0] + 150 * np.cos(ang), c[1] + 150 * np.sin(ang)); receptor(L, m, ang, KITC, a, 1.2)
        vc = (540, 1400); celula(L, vc, 130, VEC, a * tramo(t, tr + 1.5, tr + 2.2), 0)                       # vecina con KITLG anclado
        for i in range(6):
            x = 440 + 40 * i; L.linea([(x, 1275), (x, 1235)], LIG, 6, a * tramo(t, tr + 2.0, tr + 2.6)); L.circ((x, 1228), 9, LIG, a * tramo(t, tr + 2.0, tr + 2.6))
        rng = np.random.default_rng(2)
        for i in range(30): L.circ((rng.uniform(120, 960), rng.uniform(600, 900)), 7, LIG, a * tramo(t, tr + 0.6, tr + 1.2))
    if k > 0:
        x = 250 + 500 * tramo(t, tn, Te - 0.5); c = (x, 1080); vecinas(L, c, k, fase=t * 0.15)
        for i in range(9):
            ang = 2 * np.pi * i / 9; L.circ((c[0] + 115 * np.cos(ang), c[1] + 115 * np.sin(ang)), 9, LIG, k)
        celula(L, c, 80, CEL, k, t * 2, [(0, 0.3)])
    img = L.sobre(img)
    titulo(T, "KITLG: señal de supervivencia", tramo(t, 0.2, 0.8) * (1 - k))
    texto(T, (60, 560), "soluble", 32, LIG, tramo(t, tr + 0.6, tr + 1.2) * (1 - k), "lm")
    texto(T, (60, 1560), "anclada en la membrana de una vecina", 32, LIG, tramo(t, tr + 2.0, tr + 2.6) * (1 - k), "lm")
    texto(T, (60, 1620), "receptor KIT en la célula germinal", 30, KITC, tramo(t, 0.8, 1.4) * (1 - k), "lm")
    etiqueta(T, (60, 1700), "ambas necesarias", TINTA, tramo(t, ta, ta + 0.6) * (1 - k), 30)
    titulo(T, "un nicho que viaja con ella", k); texto(T, (60, 450), "ratón", 30, TINTA, k, "lm")
    pie(T, "esquema · ratón · moléculas aumentadas")
    return img


def E3(t, T):
    sid = "E3"; Te = dur(sid); tb = tv(sid, "a través de la proteína Bax"); tl = tv(sid, "Allí, las células"); tx = tv(sid, "Si se elimina Bax")
    tn = tv(sid, "Otras proteínas"); img = fondo(); L = Lapiz()
    k1, k2, k3 = tramo(t, tl - 0.4, tl + 0.3), tramo(t, tx - 0.4, tx + 0.3), tramo(t, tn - 0.4, tn + 0.3)
    if k1 < 1:                                                                     # 1) se aleja y muere
        a = 1 - k1; L.linea([(60, 800), (1020, 800)], LIG, 50, 0.15 * a)
        u = tramo(t, 0.5, 3.0); q = (300 + 200 * u, 800 + 500 * u)
        if t < tb: celula(L, q, 60, CEL, a, t * 2)
        else: apoptosis(L, q, 60, tramo(t, tb + 0.6, tl - 0.8), a)
        texto(T, (1020, 1500), "Bax", 40, BAXC, a * tramo(t, tb, tb + 0.5), "rm")
    if 0 < k1 and k2 < 1:                                                          # 2) línea media ≈ 4× lateral (cifra del guion)
        a = k1 * (1 - k2); y0 = 1500; g = tramo(t, tl + 1.0, tl + 2.0)
        L.rect(200, y0 - 120 * g, 440, y0, (150, 150, 170), a); L.rect(640, y0 - 470 * g, 880, y0, BAXC, a)
        texto(T, (320, y0 + 50), "lateral", 32, TINTA, a); texto(T, (760, y0 + 50), "línea media", 32, TINTA, a)
        texto(T, (760, y0 - 470 * g - 40), "≈ 4 ×".replace("≈", "casi"), 40, BAXC, a * g)
        texto(T, (540, 900), "apoptosis de células germinales · ratón", 32, TINTA, a)
    if 0 < k2 and k3 < 1:                                                          # 3) sin Bax
        a = k2 * (1 - k3); rng = np.random.default_rng(3); u = tramo(t, tx + 2.0, tn - 0.8)
        for j, nom in enumerate(("con Bax", "sin Bax")):
            x0 = 80 + 480 * j; L.rect(x0, 850, x0 + 440, 1450, (26, 30, 46), a); L.circ((x0 + 220, 980), 70, (200, 160, 150), a)
            n = 2 if j == 0 else 10
            for i in range(n): cgp(L, (x0 + rng.uniform(40, 400), rng.uniform(1120, 1420)), a * (1 - (0.9 * u if j == 1 else 0)), 12)
            texto(T, (x0 + 220, 820), nom, 32, TINTA, a)
        texto(T, (540, 1520), "más células ectópicas…", 30, TINTA, a); texto(T, (540, 1580), "…que con el tiempo también desaparecen", 30, ROJO, a * u)
        texto(T, (540, 1640), "mecanismo desconocido", 28, TINTA, a * u)
    if k3 > 0:                                                                     # 4) NANOS3
        L.linea([(60, 1050), (1020, 1050)], LIG, 50, 0.15 * k3)
        for i in range(5):
            q = (180 + 180 * i, 1050); L.circ(q, 58, NAN, 0.18 * k3, NAN, 3); celula(L, q, 40, CEL, k3, t + i)
    img = L.sobre(img)
    titulo(T, "fuera de la ruta: apoptosis", (1 - k1) * tramo(t, 0.2, 0.8))
    texto(T, (60, 450), "muerte celular programada", 30, TINTA, (1 - k1) * tramo(t, tb, tb + 0.6), "lm")
    titulo(T, "más apoptosis en la línea media", k1 * (1 - k2)); titulo(T, "sin Bax en las células germinales", k2 * (1 - k3))
    titulo(T, "NANOS3 protege a las que migran bien", k3)
    pie(T, "ratón · esquema cualitativo salvo la cifra citada en la narración")
    return img


def E4(t, T):
    """Comparación lado a lado (composición propia de EP09): sin CXCL12 / con CXCL12 → genes antiapoptóticos."""
    sid = "E4"; Te = dur(sid); tc = tv(sid, "CXCL12 induce"); ts = tv(sid, "lo que sugiere"); img = fondo(); L = Lapiz()
    g = tramo(t, tc + 1.0, tc + 1.8)
    for j, (nom, con) in enumerate((("sin CXCL12", False), ("con CXCL12", True))):
        y0 = 560 + 560 * j; L.rect(60, y0, 1020, y0 + 480, (22, 26, 40), 1)
        if con:
            rng = np.random.default_rng(5)
            for _ in range(60): L.circ((rng.uniform(80, 1000), rng.uniform(y0 + 20, y0 + 460)), 4, LIG, tramo(t, tc, tc + 0.8))
        celula(L, (300, y0 + 240), 130, CEL, 1, t + j)
        if con: L.rect(520, y0 + 200, 980, y0 + 280, VERDE, 0.85 * g)
        else: L.rect(520, y0 + 200, 980, y0 + 280, (90, 96, 112), 0.6)
        texto(T, (80, y0 + 40), nom, 30, LIG if con else TINTA, 1, "lm")
    img = L.sobre(img)
    texto(T, (750, 800), "programa basal", 28, TINTA, 1); texto(T, (750, 1360), "genes antiapoptóticos", 28, (20, 30, 20), g)
    titulo(T, "células humanas · in vitro", tramo(t, 0.2, 0.8))
    etiqueta(T, (60, 1720), "sugiere: orientación y supervivencia conectadas", ORO, tramo(t, ts, ts + 0.6), 30)
    pie(T, "esquema · modelo celular humano (semejantes a germinales)")
    return img


def E5(t, T):
    sid = "E5"; Te = dur(sid); th = tv(sid, "En el ser humano"); tr = tv(sid, "en el ratón, unas"); tl = tv(sid, "Esta lentitud")
    img = fondo(); L = Lapiz(); a0 = 1 - tramo(t, th - 0.4, th)
    u = (t * 0.6) % 1; q = (540, 1050)
    if a0 > 0:
        if u < 0.6: celula(L, q, 110 * (1 + 0.2 * u), CEL, a0, t)
        else: v = (u - 0.6) / 0.4; [celula(L, (540 + s * 110 * v, 1050), 100, CEL, a0, t) for s in (-1, 1)]
    k = tramo(t, th - 0.4, th + 0.3); y = 1100
    L.rect(120, y - 200, 120 + 860 * tramo(t, th + 0.3, th + 1.6), y - 140, VERDE, k)
    L.rect(120, y + 100, 120 + 860 * (0.5 / 6) * tramo(t, tr + 0.3, tr + 1.0), y + 160, ORO, k)
    img = L.sobre(img)
    titulo(T, "se dividen mientras migran", tramo(t, 0.2, 0.8))
    texto(T, (120, y - 240), "humano: unos 6 días por duplicación", 32, VERDE, k * tramo(t, th + 0.3, th + 0.9), "lm")
    texto(T, (120, y + 60), "ratón: unas 12 horas", 32, ORO, k * tramo(t, tr + 0.3, tr + 0.9), "lm")
    texto(T, (540, 1450), "barras a escala con las cifras de la narración", 26, TINTA, k * 0.8)
    etiqueta(T, (60, 1620), "lentitud → clave para el borrado epigenético", ORO, tramo(t, tl, tl + 0.6), 30)
    pie(T, "esquema · tiempos de duplicación citados")
    return img


def E6(t, T):
    sid = "E6"; Te = dur(sid); tr = tv(sid, "En el ratón"); th = tv(sid, "en el ser humano se supone"); img = fondo(); L = Lapiz()
    inc = 0.12 * np.sin(t * 1.2); c = np.array([540, 900]); d = np.array([np.cos(inc), np.sin(inc)]) * 300
    L.linea([tuple(c - d), tuple(c + d)], TINTA, 6, 1); L.linea([(540, 900), (540, 1150)], TINTA, 6, 1)
    for sgn, nom, col in ((-1, "proliferación", VERDE), (1, "apoptosis", BAXC)):
        q = c + sgn * d; L.circ(tuple(q + (0, 60)), 75, col, 0.35); texto(T, tuple(q + (0, 60)), nom, 28, TINTA, 1)
    k = tramo(t, tr - 0.3, tr + 0.4)
    for i in range(6):
        q = (200 + 120 * i, 1400); apoptosis(L, q, 26, tramo(t, tr + 0.5, tr + 2.0), k) if i % 2 else celula(L, (q[0], 1400 + 10 * np.sin(t + i)), 26, CEL, k, i)
    img = L.sobre(img)
    titulo(T, "¿cuántas llegan a la gónada?", tramo(t, 0.2, 0.8))
    texto(T, (60, 1500), "ratón: casi todas las extraviadas mueren", 30, TINTA, k, "lm")
    etiqueta(T, (60, 1620), "humano: se supone igual · no observado directamente", ORO, tramo(t, th, th + 0.6), 28)
    pie(T, "esquema cualitativo")
    return img


def E7(t, T):
    sid = "E7"; Te = dur(sid); img = fondo(); L = Lapiz(); L.circ((860, 1050), 150, (200, 160, 150), tramo(t, 0.5, 1.2), TINTA, 3)
    L.linea([(60, 1050), (860, 1050)], LIG, 40, 0.15)
    for i in range(6):
        u = tramo(t, 0.3 + 0.3 * i, Te - 1.0); celula(L, (120 + 720 * u + 18 * np.cos(i * 2), 1050 + 50 * np.sin(i * 1.7) * (1 - 0.3 * u)), 30, CEL, 1, t + i)
    img = L.sobre(img)
    titulo(T, "las que siguen la ruta…", tramo(t, 0.2, 0.8)); texto(T, (860, 1250), "…llegan a la gónada", 32, TINTA, tramo(t, 1.2, 1.8))
    pie(T, "esquema")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6, "E7": E7}
b.ESC = ESC

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
    (Path(sys.argv[1]) / "escenas.json").write_text(json.dumps({"ep": NN, "estilo": "escenas por oración (EP00–EP05)"}))
