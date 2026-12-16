"""Paletas del perfil LEGACY (8bitsMedicine).

Cada «rampa» va de la sombra más profunda a la luz más alta. Las sombras se
desplazan hacia azul/violeta y las luces hacia amarillo (hue-shifting clásico
del pixel art), lo que da volumen sin recurrir a degradados suavizados.
"""
from __future__ import annotations


def hex2rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ramp(*hexes):
    return tuple(hex2rgb(h) for h in hexes)


# Fondo azul marino profundo (identidad innegociable).
NAVY = ramp("#03061a", "#060b29", "#0a1236", "#101a47", "#18245a")

RAMPS = {
    "navy": NAVY,
    # tejidos embrionarios (melocotón)
    "peach": ramp("#4a1f3a", "#8a3b4a", "#c96a5c", "#eea07a", "#ffd2a8", "#fff0d8"),
    # ectodermo / amnios (lavanda pálido translúcido)
    "amnion": ramp("#241a4a", "#3d2f72", "#5f50a0", "#8a7fc8", "#c0b8ec"),
    # epiblasto (rosa coral)
    "epiblast": ramp("#3a1238", "#7a2650", "#bd4a6a", "#e87a86", "#ffb4b0"),
    # hipoblasto / endodermo (salmón amarillento)
    "endoderm": ramp("#3b1d2a", "#7a3b36", "#b8673f", "#e39a52", "#ffd07a"),
    # saco vitelino (ocre dorado)
    "yolk": ramp("#3a2410", "#7a4a18", "#b97a22", "#e6b040", "#ffe27a", "#fff6c0"),
    # alantoides (rosa malva)
    "allantois": ramp("#341033", "#6a1f5a", "#a33a86", "#d465b0", "#f6a2d8"),
    # mesénquima / mesodermo (melocotón apagado)
    "mesoderm": ramp("#2c1630", "#59304a", "#8b5262", "#b97c80", "#e0aaa2"),
    # sangre embrionaria / aorta
    "blood": ramp("#2a0614", "#5e0d22", "#9c1a2c", "#d8343a", "#ff7a5c"),
    # tubo neural / notocorda (azul pizarra)
    "neural": ramp("#101a3a", "#20356a", "#3b5aa0", "#6a8ad0", "#a8c4f4"),
    # mesonefros (marrón rojizo)
    "kidney": ramp("#2a1018", "#57222c", "#8a3a3c", "#bb6250", "#e29470"),
    # cresta gonadal (melocotón vivo)
    "gonad": ramp("#401a2a", "#7c3240", "#ba5a50", "#ee8e62", "#ffc48a", "#fff0c8"),
    # célula germinal primordial: menta luminosa (color pedagógico, no real)
    "pgc": ramp("#06302e", "#0d5e52", "#1d9a7a", "#46d6a0", "#9cf7c4", "#e8fff0"),
    "pgc_nucleus": ramp("#061a30", "#0c3a5a", "#1a6688", "#3a9ab8"),
    # ovogonia (rosa) y espermatogonia (azul) — colores pedagógicos
    "oogonium": ramp("#3a0f30", "#7a2060", "#c0408e", "#f07cc0", "#ffc6ea"),
    "spermatogonium": ramp("#0c1a40", "#173a7a", "#2a66c0", "#56a0f0", "#a8d6ff"),
    "sertoli": ramp("#2a2030", "#4c3d52", "#76627a", "#a08ca4", "#cfbfd0"),
    # trofoblasto / corion
    "chorion": ramp("#1e0f2c", "#3a1d4c", "#5c3068", "#86508a", "#b27ab0"),
    # moléculas señalizadoras
    "signal": ramp("#3a2a00", "#8a6a00", "#e0b000", "#ffe040", "#fffac0"),
    "receptor": ramp("#20103a", "#4a2880", "#7a4ad0", "#b088ff"),
    # cuerpo (escala organismo)
    "skin": ramp("#2a1424", "#5a2c3c", "#91504e", "#c98068", "#f0b08c", "#ffdcbc"),
    "bone": ramp("#2a2a3a", "#55556a", "#8a8aa0", "#c0c0d0", "#f0f0f8"),
    "alert": ramp("#3a0a00", "#8a2000", "#e05000", "#ff9a30", "#ffe080"),
    "mito": ramp("#2a0a10", "#5a1a20", "#9a3a30", "#d86a40", "#ffb070"),
    "neuron": ramp("#1a0a3a", "#3a1a7a", "#6a3ac0", "#9a70f0", "#d0b8ff"),
    "leuko": ramp("#20203a", "#3a3a6a", "#6a6aa0", "#a0a0d0", "#e0e0ff"),
}

# Identidad por asignatura (color de acento del HUD).
SERIES = {
    "embriologia":   {"name": "EMBRIOLOGÍA",    "accent": "#ffb48a"},  # melocotón
    "anatomia":      {"name": "ANATOMÍA",       "accent": "#dc143c"},  # carmesí
    "histologia":    {"name": "HISTOLOGÍA",     "accent": "#e070c8"},  # rosa-morado
    "fisiologia":    {"name": "FISIOLOGÍA",     "accent": "#3ae0f0"},  # cian
    "bioquimica":    {"name": "BIOQUÍMICA",     "accent": "#a8f040"},  # lima
    "neurologia":    {"name": "NEUROLOGÍA",     "accent": "#a070ff"},  # púrpura
    "cardiologia":   {"name": "CARDIOLOGÍA",    "accent": "#ff3a3a"},  # rojo
    "farmacologia":  {"name": "FARMACOLOGÍA",   "accent": "#ffd83a"},  # amarillo
    "fisiopatologia": {"name": "FISIOPATOLOGÍA", "accent": "#ff8a2a"},  # naranja
    "inmunologia":   {"name": "INMUNOLOGÍA",    "accent": "#3a7aff"},  # azul eléctrico
}

TEXT = hex2rgb("#f4f6ff")
MUTED = hex2rgb("#9aa3c7")


def get(name):
    return RAMPS[name]


def dim(r, k=0.55, toward=(10, 18, 54)):
    """Perspectiva atmosférica: acerca la rampa al azul marino (estructuras lejanas)."""
    return tuple(tuple(int(c * k + n * (1 - k)) for c, n in zip(col, toward)) for col in r)
