"""EP11 «Reprogramación epigenética» — escenas E1–E7 (1080×1920, 24 fps). Guion V5 (narración canónica V4.1.1, sin cambios).

Lenguaje molecular 2D de EP05 (doble hélice esquemática); cifras del guion (Tang et al. 2015, embriones humanos):
  E1  doble hélice con grupos metilo en citosinas (5mC); poblaciones de comparación > 79 %
  E2  encadenado escala embrionaria → molecular: el borrado ocurre mientras migran y colonizan
  E3  curva de metilación: 16 % (5,5 semanas, células femeninas) → 4,5 % (7) → igual de baja a las 9
  E4  maquinaria: UHRF1 indetectable, DNMT3A/3B reprimidas, TET1/TET2 activas; dilución por división
      (unos 6 días por ciclo → unas 4 semanas; ratón: unos 5 días)
  E5  cromosoma X inactivo que pierde la marca represiva
  E6  regiones resistentes (más de cien mil, ricas en repeticiones); transmisión entre generaciones = hipótesis
  E7  pocos embriones; paso a la impronta
Uso: python3 scripts/ep11_escenas.py <trabajo> [E1,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep02_escenas as b
_COMP, _DUR = b.componer, b.dur
import ep05_escenas as e5
import ep08_escenas as e8
b.componer, b.dur = _COMP, _DUR
from ep02_escenas import W, H, BG, ORO, TINTA, Vista, Lapiz, texto, tramo, rotulos, an
import cap01_comun as cc

PLAN = json.loads((ROOT / "plans/ep11/ep11_narracion.json").read_text(encoding="utf-8"))
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
tv, dur = b.tv, b.dur
METIL = (255, 214, 90); OXID = (120, 220, 200); FONDO = (6, 8, 16)


def fondo(): return Image.new("RGB", (W, H), FONDO)


def adn(L, y, a, fase, frac, seed=0, x0=60, x1=1020, oxid=0.0, amp=34):
    """Hélice de EP05 con grupos metilo (esferas doradas) en una fracción `frac` de las citosinas; `oxid` los tiñe de
    verde azulado (oxidación por TET). Devuelve las posiciones de las marcas."""
    e5.helice(L, x0, x1, y, a, fase); rng = np.random.default_rng(seed); pos = []
    for k, x in enumerate(np.arange(x0 + 20, x1 - 10, 38.0)):
        u = rng.uniform()
        if u < frac:
            yy = y + amp * np.sin(x / 38 + fase) - 14; col = tuple(int(c1 * (1 - oxid) + c2 * oxid) for c1, c2 in zip(METIL, OXID))
            L.circ((x, yy), 10, col, a * 0.95, (255, 246, 210), 2); pos.append((x, yy))
    return pos


def E1(t, T):
    sid = "E1"; Te = dur(sid); tf = Te - 0.3; tm, tc, tp = tv(sid, "es la metilación"), tv(sid, "a las citosinas"), tv(sid, "superan el setenta")
    img = fondo(); L = Lapiz(); pos = adn(L, 900, tramo(t, 0.3, 1.0), 0.3 * t, 0.8 * tramo(t, tm, tc + 1.0), 3)
    img = L.sobre(img)
    rotulos(T, Vista(), t, [("ADN", (300, 870), (60, 600), "lm", 0.6)], 0.0, tf, an.font(36))
    if pos:
        rotulos(T, Vista(), t, [("grupo metilo", pos[len(pos) // 2], (1020, 600), "rm", tc), ("citosina", (pos[1][0], pos[1][1] + 30), (60, 1220), "lm", tc + 0.4),
                                ("5mC", pos[-2], (1020, 1220), "rm", tc + 0.8)], 0.0, tf, an.font(36))
    texto(T, (540, 1450), "comparación: gónada femenina de 7 semanas y células madre embrionarias", 26, TINTA, tramo(t, tp - 2.5, tp - 1.8))
    texto(T, (540, 1520), "más del 79 % de metilación", 40, METIL, tramo(t, tp, tp + 0.6))
    texto(T, (60, 1860), "esquema molecular · no a escala", 24, TINTA, 0.75, "lm")
    return img


def E2(t, T):
    sid = "E2"; Te = dur(sid); tb = tv(sid, "Debe borrarla"); tm = tv(sid, "en que migra")
    k = tramo(t, 0.3, tb)
    C = e8.Corte(c=(0, 60), z=0.82); sec = C.pinta(b.lienzo()); Ls = Lapiz()
    for i in range(9): e8.cgp(Ls, e8.ruta_pt(C, i, 0.2 + 0.7 * tramo(t, 0, Te)), C.z)
    sec = Ls.sobre(sec); mol = fondo(); L = Lapiz(); adn(L, 960, 1.0, 0.3 * t, 0.8 * (1 - tramo(t, tb, Te - 1.0)), 3); mol = L.sobre(mol)
    img = Image.blend(mol, sec, 0.0 if t < tm - 0.5 else tramo(t, tm - 0.5, tm + 0.5)) if t > tb else mol
    texto(T, (540, 380), "reprogramación epigenética", 40, TINTA, tramo(t, tb, tb + 0.6))
    texto(T, (60, 1860), "esquema", 24, TINTA, 0.75, "lm")
    return img


def E3(t, T):
    sid = "E3"; Te = dur(sid); t55, t7, t9 = tv(sid, "de cinco semanas y media"), tv(sid, "A las siete semanas"), tv(sid, "a las nueve")
    img = fondo(); L = Lapiz(); X = lambda w: 160 + (w - 5) / 4 * 800; Y = lambda p: 1500 - p / 100 * 900; a = tramo(t, 0.3, 1.0)
    L.linea([(X(5), Y(0)), (X(9), Y(0))], TINTA, 3, 0.7 * a); L.linea([(X(5), Y(0)), (X(5), Y(100))], TINTA, 3, 0.7 * a)
    for w in range(5, 10): L.linea([(X(w), Y(0)), (X(w), Y(0) + 12)], TINTA, 2, 0.7 * a); texto(T, (X(w), Y(0) + 44), str(w), 28, TINTA, a)
    for p in (0, 50, 100): texto(T, (X(5) - 24, Y(p)), f"{p} %", 24, TINTA, 0.8 * a, "rm")
    L.discont((X(5), Y(79)), (X(9), Y(79)), (200, 200, 210), 2, 0.6 * a, 16)
    pts = [(5.5, 16, t55, "16 %"), (7, 4.5, t7, "4,5 %"), (9, 4.5, t9, "igual de baja (ambos sexos)")]; vis = [(X(w), Y(p)) for w, p, tt, _ in pts if t > tt]
    if len(vis) > 1: L.linea(vis, METIL, 5, 0.95)
    for w, p, tt, et in pts:
        al = tramo(t, tt, tt + 0.5); L.circ((X(w), Y(p)), 14, METIL, al, (255, 246, 210), 2)
        texto(T, (X(w) + (20 if w < 9 else 0), Y(p) - (44 if w < 9 else -60)), et, 32 if w < 9 else 26, METIL, al, "lm" if w < 9 else "rm")
    img = L.sobre(img)
    texto(T, (X(9), Y(79) - 30), "referencia somática > 79 %", 24, TINTA, 0.8 * a, "rm")
    texto(T, (540, 1640), "semanas de desarrollo", 28, TINTA, a)
    texto(T, (60, 330), "mediana de metilación CpG · células germinales", 30, TINTA, a, "lm")
    L2 = Lapiz(); cc.etiqueta_tag(T, L2, (60, 250), "embriones humanos", tramo(t, 0.6, 1.2)); img = L2.sobre(img)
    texto(T, (60, 1860), "datos: Tang et al. 2015 (Cell) · 5,5 sem: células femeninas", 24, TINTA, 0.75, "lm")
    return img


def E4(t, T):
    sid = "E4"; Te = dur(sid); tf = Te - 0.3
    tu, td, tt_, tp, tr = (tv(sid, x) for x in ("la proteína UHRF1", "las metiltransferasas", "aumentan las enzimas", "Los autores proponen", "Y como cada división"))
    img = fondo(); L = Lapiz(); n_div = int(np.clip((t - tp) / 2.2, 0, 4)) if t > tp else 0; frac = 0.8 / (2 ** n_div)
    ox = tramo(t, tt_ + 0.5, tt_ + 2.0)
    adn(L, 760, 1.0, 0.3 * t, frac, 3 + n_div, oxid=ox)
    if t > tp:
        adn(L, 1080, tramo(t, tp, tp + 0.8), 0.3 * t + 1.3, frac * 0.5 if n_div < 4 else frac, 9 + n_div, oxid=ox)    # hebra hija sin copiar marcas
    for k, (nom, tt0, col, x) in enumerate((("UHRF1", tu, (150, 150, 160), 180), ("DNMT3A", td, (150, 150, 160), 450), ("DNMT3B", td + 0.4, (150, 150, 160), 720),
                                             ("TET1", tt_, OXID, 330), ("TET2", tt_ + 0.4, OXID, 600))):
        a = tramo(t, tt0, tt0 + 0.5); y = 420 if k < 3 else 1330
        texto(T, (x + 60, y), nom, 32, col, a)
        if k < 3: L.linea([(x, y + 4), (x + 120, y + 4)], (230, 90, 90), 4, a)                          # apagada / reprimida
    img = L.sobre(img)
    texto(T, (540, 1460), f"divisiones: {n_div}", 30, TINTA, tramo(t, tp, tp + 0.5))
    texto(T, (540, 1560), "dilución pasiva", 38, METIL, tramo(t, tp + 0.5, tp + 1.1))
    texto(T, (540, 1650), "humano: unos 6 días por división → unas 4 semanas · ratón: unos 5 días", 26, TINTA, tramo(t, tr, tr + 0.6))
    texto(T, (60, 1860), "esquema molecular · verde azulado: metilo oxidado por TET (convención)", 24, TINTA, 0.75, "lm")
    return img


def cromosoma_x(L, c, h, col, a, marcas=0.0):
    x, y = c; w = h * 0.22
    for s in (-1, 1):
        L.linea([(x - s * w, y - h / 2), (x + s * w * 0.15, y), (x - s * w, y + h / 2)], col, int(w * 0.9), a)
    if marcas > 0.02:
        for k in range(12):
            yy = y - h / 2 + h * (k + 0.5) / 12; L.circ((x - w * 0.5, yy), 9, (60, 60, 80), marcas * a); L.circ((x + w * 0.5, yy), 9, (60, 60, 80), marcas * a)


def E5(t, T):
    sid = "E5"; Te = dur(sid); tl = tv(sid, "pierde una marca"); img = fondo(); L = Lapiz(); a = tramo(t, 0.3, 1.0)
    cromosoma_x(L, (340, 960), 560, (170, 140, 210), a); cromosoma_x(L, (740, 960), 560, (170, 140, 210), a, 1.0 - tramo(t, tl, Te - 0.8))
    img = L.sobre(img)
    texto(T, (340, 1330), "X activo", 32, TINTA, a); texto(T, (740, 1330), "X inactivo → se reactiva", 32, TINTA, a * tramo(t, tl, tl + 0.6) + 0.0)
    texto(T, (740, 1330), "X inactivo", 32, TINTA, a * (1 - tramo(t, tl, tl + 0.6)))
    rotulos(T, Vista(), t, [("cromosoma X", (740, 700), (1020, 470), "rm", 0.6)], 0.0, Te - 0.3, an.font(36))
    texto(T, (60, 1860), "esquema · células femeninas; puntos oscuros: marca represiva", 24, TINTA, 0.75, "lm")
    return img


def E6(t, T):
    sid = "E6"; Te = dur(sid); tr, th = tv(sid, "Más de cien mil"), tv(sid, "es, por ahora")
    img = fondo(); L = Lapiz(); rng = np.random.default_rng(12); a = tramo(t, 0.3, 1.0)
    for r in range(14):
        y = 520 + r * 66; L.linea([(80, y), (1000, y)], (70, 80, 110), 10, 0.8 * a)
        for k in range(2):
            x = rng.uniform(100, 940); L.linea([(x, y), (x + 40, y)], METIL, 12, tramo(t, tr, tr + 0.8) * (0.7 + 0.3 * np.sin(t * 3 + r + k) ** 2))
    cc.etiqueta_tag(T, L, (60, 330), "hipótesis", tramo(t, th - 1.2, th - 0.6), ORO)
    img = L.sobre(img)
    texto(T, (540, 1560), "más de 100 000 regiones resistentes · ricas en secuencias repetidas", 28, TINTA, tramo(t, tr, tr + 0.6))
    texto(T, (60, 250), "regiones resistentes", 36, METIL, tramo(t, tr, tr + 0.6), "lm")
    texto(T, (60, 1860), "esquema · cada franja: un tramo del genoma (no a escala)", 24, TINTA, 0.75, "lm")
    return img


def E7(t, T):
    sid = "E7"; Te = dur(sid); ti = tv(sid, "la impronta genómica"); img = fondo(); L = Lapiz()
    adn(L, 960, 1.0 - tramo(t, ti - 0.6, Te - 0.4) * 0.6, 0.3 * t, 0.05, 21)
    cc.etiqueta_tag(T, L, (60, 250), "pocos embriones", tramo(t, 0.4, 1.0), ORO)
    img = L.sobre(img); texto(T, (540, 1450), "impronta genómica", 40, TINTA, tramo(t, ti, ti + 0.6))
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6, "E7": E7}
b.ESC = ESC; b.HISTO = set(); b.PIE = {}

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
