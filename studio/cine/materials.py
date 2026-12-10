"""Materiales: rampas de paleta (oscuro → claro) con desplazamiento de tono (sombras frías, luces cálidas),
más propiedades de sombreado. Todas las rampas viven sobre la identidad azul marino del estudio."""
from __future__ import annotations
import numpy as np


def hx(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ramp(*cols):
    return np.array([hx(c) for c in cols], np.uint8)


# name: (rampa, difusa, contorno, transl. (wrap), emisión)
MATERIALS = {
    "void":        (ramp("#05081a", "#080d24", "#0b1230", "#0f173a"), 0.0, 0.0, 0.0, 0.0),
    "fluid":       (ramp("#070c22", "#0b1430", "#101c40", "#16264f", "#1d3160"), 0.25, 0.0, 0.0, 0.0),
    "fluid_light": (ramp("#0e1838", "#16264f", "#21386a", "#2e4c86"), 0.0, 0.0, 0.0, 0.0),
    "mesenchyme":  (ramp("#1a0f24", "#2a1830", "#3d223c", "#55304a", "#6e4256", "#8a5866"), 0.55, 1.0, 0.35, 0.0),
    "mesen_cell":  (ramp("#2c1630", "#4a2640", "#6c3a52", "#935468", "#b87482"), 0.6, 1.0, 0.3, 0.0),
    "epiblast":    (ramp("#2a0c2c", "#4e1a44", "#7a2a5a", "#a84470", "#d06a86", "#f0a0a8"), 0.7, 1.0, 0.4, 0.0),
    "hypoblast":   (ramp("#261236", "#40205a", "#5c3480", "#7a4ea6", "#9c72c8"), 0.7, 1.0, 0.4, 0.0),
    "amnion":      (ramp("#1c1844", "#2c2868", "#423e90", "#5c58b4", "#807cd4", "#aaa8ec"), 0.6, 1.0, 0.6, 0.0),
    "endoderm":    (ramp("#2a120e", "#4c2414", "#74401c", "#a06228", "#c88a3a", "#ecb860"), 0.75, 1.0, 0.4, 0.0),
    "yolk":        (ramp("#2a1606", "#4e2c0a", "#7a4a10", "#a8701a", "#d49c2c", "#f4c850", "#fff0a0"), 0.6, 0.0, 0.7, 0.15),
    "vessel_wall": (ramp("#2a0a1a", "#4c1228", "#74203a", "#9c3450", "#c4506a"), 0.7, 1.0, 0.4, 0.0),
    "blood":       (ramp("#2a0410", "#56081a", "#8a1226", "#c02030", "#e8443e", "#ff7a5a"), 0.8, 1.0, 0.5, 0.0),
    "ridge":       (ramp("#20142a", "#3a2240", "#583458", "#7c4c70", "#a46a8a", "#cc90a8"), 0.7, 1.0, 0.4, 0.0),
    "mesonephros": (ramp("#1e1022", "#361c34", "#542c48", "#764060", "#985a78"), 0.65, 1.0, 0.3, 0.0),
    "pgc":         (ramp("#06302a", "#0c5248", "#167a66", "#28a888", "#56d6aa", "#a0f4cc", "#e6fff2"), 0.75, 1.0, 0.6, 0.25),
    "pgc_nucleus": (ramp("#041a26", "#082e44", "#0e4866", "#1a6a8c", "#3290b0"), 0.6, 1.0, 0.0, 0.1),
    "nucleus":     (ramp("#14081e", "#241034", "#381a4e", "#502a6a", "#6a3e86"), 0.6, 1.0, 0.0, 0.0),
    "nucleolus":   (ramp("#020810", "#06121e", "#0c1e2e"), 0.3, 0.0, 0.0, 0.0),
    "ovo":         (ramp("#3a0f30", "#6a1e54", "#a0347c", "#d058a8", "#f490d0", "#ffc8ec"), 0.75, 1.0, 0.5, 0.2),
    "esperma":     (ramp("#0a1640", "#14307a", "#2254b8", "#3c84e8", "#78b8ff", "#c0e0ff"), 0.75, 1.0, 0.5, 0.2),
    "sertoli":     (ramp("#22182a", "#3a2c44", "#56445e", "#76627c", "#9c88a0"), 0.6, 1.0, 0.3, 0.0),
    "signal":      (ramp("#3a2a00", "#7a5a00", "#c49a00", "#f0cc20", "#fff27a", "#fffce0"), 0.2, 0.0, 0.0, 0.8),
    "receptor":    (ramp("#20103a", "#40206e", "#6a40b0", "#9a70ec", "#c8a8ff"), 0.5, 1.0, 0.0, 0.3),
    "apoptotic":   (ramp("#1a1414", "#2e2422", "#463632", "#604a42", "#7c6254"), 0.6, 1.0, 0.2, 0.0),
    "alert":       (ramp("#3a0a00", "#7a1c00", "#c04000", "#f07a20", "#ffb860", "#ffe8b0"), 0.6, 1.0, 0.3, 0.5),
    "skin":        (ramp("#2a1424", "#4a2236", "#703648", "#985060", "#c07280", "#e09ca0"), 0.7, 1.0, 0.5, 0.0),
    "bone":        (ramp("#1e1e2c", "#34344a", "#50506a", "#74748e", "#a0a0b8"), 0.6, 1.0, 0.2, 0.0),
    "aorta":       (ramp("#2e0612", "#560c20", "#841830", "#b02a40", "#d84a56"), 0.7, 1.0, 0.4, 0.0),
    "coelom":      (ramp("#060a1e", "#0a1028", "#0e1632", "#121c3c"), 0.3, 0.0, 0.0, 0.0),
    "neural":      (ramp("#0e1438", "#1a2660", "#2a3e8c", "#4060b8", "#6488dc", "#9cb8f4"), 0.7, 1.0, 0.4, 0.0),
    "notochord":   (ramp("#1a2030", "#2c3650", "#465474", "#687898", "#94a4c0"), 0.6, 1.0, 0.5, 0.0),
    "vitelline":   (ramp("#22161a", "#34221e", "#4a3022", "#623f28", "#7c5230", "#96683a"), 0.45, 0.0, 0.5, 0.0),
    "amniotic":    (ramp("#0a1028", "#0e1636", "#131e44", "#1a2852"), 0.2, 0.0, 0.0, 0.0),
    "shaft":       (ramp("#141e44", "#1c2a58", "#26386c"), 0.0, 0.0, 0.0, 0.0),
}
NAMES = list(MATERIALS)
INDEX = {n: i for i, n in enumerate(NAMES)}
RAMPS = [MATERIALS[n][0] for n in NAMES]
NMAX = max(len(r) for r in RAMPS)
# tabla [material, índice] → color real de la rampa (rellena con el último color)
LUT = np.zeros((len(NAMES), NMAX, 3), np.uint8)
for i, r in enumerate(RAMPS):
    LUT[i, :len(r)] = r; LUT[i, len(r):] = r[-1]
LEVELS = np.array([len(r) for r in RAMPS])
PROPS = np.array([[MATERIALS[n][1], MATERIALS[n][2], MATERIALS[n][3], MATERIALS[n][4]] for n in NAMES], np.float32)


def describe():
    return {n: {"colors": len(MATERIALS[n][0]), "diffuse": MATERIALS[n][1], "outline": bool(MATERIALS[n][2]),
                "translucency": MATERIALS[n][3], "emission": MATERIALS[n][4]} for n in NAMES}
