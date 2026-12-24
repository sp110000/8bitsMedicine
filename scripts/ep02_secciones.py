"""EP02 · cortes histológicos H&E (recreaciones originales) usados en E4, E6 y E8.

disco(semana)   corte sagital medio del disco embrionario: 2.ª semana bilaminar (epiblasto/hipoblasto), 3.ª trilaminar
transversal()   corte transversal del tronco (~5 semanas): tubo neural, notocorda, aortas, mesonefros, crestas
                gonadales, mesenterio dorsal, intestino posterior → devuelve (rgb, puntos de referencia en px)
gonada(sexo)    gónada fetal (~3.er mes): ovario (nidos germinales, ovocitos en profase I) / testículo (cordones)
Geometría en px de una imagen de 540×960 (se escala ×2 en el montaje); escala física en µm/px por corte.
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.cine3d import histologia as hi
W, H = 540, 960


def _m(fn):
    im = Image.new("L", (W, H), 0); fn(ImageDraw.Draw(im)); return np.asarray(im) > 127


def _banda(y0, grosor, curv, x0=40, x1=500):
    xs = np.linspace(x0, x1, 60); yc = y0 + curv * ((xs - 270) / 230) ** 2
    return [(x, y) for x, y in zip(xs, yc - grosor / 2)] + [(x, y) for x, y in zip(xs[::-1], (yc + grosor / 2)[::-1])]


K = 1
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def escala(k):
    """Resolución k× (las coordenadas de la geometría siguen en el espacio de 540×960)."""
    global K, YY, XX
    K = k; YY, XX = np.mgrid[0:H * k, 0:W * k].astype(np.float32) / k


def _capa(a, b, x0=40, x1=500, y0=500, curv=18):
    """Banda entre las distancias a y b (px) bajo la línea media curva del disco; extremos redondeados."""
    yr = YY - (y0 + curv * ((XX - 270) / 230) ** 2); dx = np.maximum(0, np.maximum(x0 - XX, XX - x1))
    return (yr >= a) & (yr < b) & (dx < 1) | ((dx > 0) & (dx ** 2 + (yr - (a + b) / 2) ** 2 < ((b - a) / 2) ** 2) & (dx < (b - a) / 2))


def disco(semana):
    """Corte del disco embrionario (≈ 0,55 µm/px). Línea media del epiblasto en y≈500."""
    amnio = _elip(270, 355, 210, 205); saco = _elip(270, 727, 220, 207)
    todo = np.ones(XX.shape, bool)
    epi = _capa(-23, 23)
    reg = [(todo, "mesenquima"), (amnio, "cavidad"), (saco, "cavidad")]
    reg.append((_anillo(270, 355, 212, 207, 5) & ~epi, "epitelio_cub"))                                      # amnios
    reg.append((_anillo(270, 727, 222, 209, 6), "epitelio_cub"))                                              # pared del saco
    if semana == 2:
        reg += [(epi, "epitelio_col"), (_capa(23, 37), "epitelio_cub")]
    else:
        linea = (XX - 270) ** 2 / 30 ** 2 + (YY - 520) ** 2 / 45 ** 2 < 1                                      # estría primitiva
        reg += [(_capa(23, 58), "mesodermo"), (_capa(58, 72), "epitelio_cub"), (epi | linea, "epitelio_col")]
    return hi.pintar(reg, W * K, H * K, 0.55 / K, seed=21)


def _elip(cx, cy, rx, ry):
    return ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 < 1


def _anillo(cx, cy, rx, ry, g):
    return _elip(cx, cy, rx, ry) & ~_elip(cx, cy, rx - g, ry - g)


REF = {"intestino": (270, 600), "mesenterio": (270, 470), "cresta_i": (182, 470), "cresta_d": (358, 470),
       "tubo_neural": (270, 190), "notocorda": (270, 300), "aorta": (270, 345), "mesonefros": (115, 430)}


def transversal():
    """Corte transversal del tronco, ~5 semanas (≈ 2 µm/px). Dorsal arriba."""
    cuerpo = _elip(270, 440, 245, 345)
    celoma = _elip(270, 575, 200, 150) & ~_elip(270, 575, 200, 150)[::-1, :] | (_elip(270, 575, 200, 150) & (YY > 430))
    mesent = (np.abs(XX - 270) < 16 + 6 * np.clip((YY - 430) / 140, 0, 1)) & (YY > 360) & (YY < 600)
    reg = [(cuerpo, "mesenquima"), (cuerpo & ~_elip(270, 440, 235, 335), "epitelio_cub"),         # ectodermo superficial
           (celoma & ~mesent, "cavidad")]
    for cx in (150, 390): reg.append((_elip(cx, 225, 60, 48), "mesodermo"))                          # somitas
    reg += [(_elip(270, 190, 46, 80), "epitelio_col"), (_elip(270, 190, 8, 52), "cavidad"),           # tubo neural
            (_elip(270, 300, 17, 17), "notocorda")]
    for cx in (228, 312):                                                                               # aortas dorsales
        reg += [(_elip(cx, 345, 24, 24), "epitelio_cub"), (_elip(cx, 345, 20, 20), "sangre")]
    for cx in (112, 428):                                                                               # mesonefros
        reg.append((_elip(cx, 430, 55, 70), "mesenquima"))
        for dx, dy in ((-20, -30), (18, -10), (-10, 22), (22, 38), (-25, 50)):
            reg += [(_anillo(cx + dx, 430 + dy, 13, 13, 7), "epitelio_cub"), (_elip(cx + dx, 430 + dy, 5, 5), "cavidad")]
    for cx in (182, 358):                                                                               # crestas gonadales
        reg += [(_elip(cx, 470, 34, 58), "mesenquima"), (_anillo(cx, 470, 34, 58, 8) & (np.abs(XX - cx) > 0), "epitelio_cub")]
    reg += [(mesent, "mesenquima"), (_elip(270, 600, 56, 56), "mesenquima"),                         # mesenterio dorsal
            (_elip(270, 600, 40, 40), "epitelio_col"), (_elip(270, 600, 14, 14), "cavidad")]          # intestino posterior
    reg.append((~cuerpo, "cavidad"))
    return hi.pintar(reg, W * K, H * K, 2.0 / K, seed=33)


def gonada(sexo, w=W, h=H // 2, seed=0, k=1, mascara=False):
    """Gónada fetal (~3.er mes, ≈ 1,2 µm/px). Ovario: nidos de células germinales, algunas en profase I.
    Testículo: cordones testiculares (Sertoli + gonocitos en reposo) separados por intersticio."""
    yy, xx = np.mgrid[0:h * k, 0:w * k].astype(np.float32) / k; rng = np.random.default_rng(7 + seed)
    todo = np.ones(xx.shape, bool)
    if sexo == "ovario":
        nidos = np.zeros(xx.shape, bool); meio = np.zeros(xx.shape, bool)
        for _ in range(16):
            cx, cy = rng.uniform(30, w - 30), rng.uniform(30, h - 30); rx, ry = rng.uniform(40, 70), rng.uniform(28, 50)
            e = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1; nidos |= e
            if rng.uniform() < 0.5: meio |= ((xx - cx) / (rx * 0.55)) ** 2 + ((yy - cy) / (ry * 0.55)) ** 2 < 1
        reg = [(todo, "estroma_gonada"), (nidos, "germinal"), (meio, "meiosis")]
        if mascara: return hi.pintar(reg, w * k, h * k, 1.2 / k, seed=40 + seed), meio
    else:
        cord = np.zeros(xx.shape, bool); luz = np.zeros(xx.shape, bool)
        for j in range(5):
            y0 = 50 + j * (h - 100) / 4; t = np.linspace(-40, w + 40, 80)
            yc = y0 + 28 * np.sin(t / 90 + j * 1.7)
            for x0, y1 in zip(t, yc):
                cord |= ((xx - x0) / 34) ** 2 + ((yy - y1) / 34) ** 2 < 1; luz |= ((xx - x0) / 14) ** 2 + ((yy - y1) / 14) ** 2 < 1
        reg = [(todo, "estroma_gonada"), (cord, "cordon"), (luz, "germinal")]
    return hi.pintar(reg, w * k, h * k, 1.2 / k, seed=40 + seed)
