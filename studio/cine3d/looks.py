"""Direcciones de arte (paletas + iluminación) para el motor 3D. Todas sobre la identidad azul marino.

Cada «look» define: rampas por material (oscuro → claro, sombras frías y luces cálidas), luz clave/relleno/
borde, niebla y fondo. El director médico elige una; el resto del pipeline no cambia.
"""
from __future__ import annotations
import numpy as np


def _hx(h):
    h = h.lstrip("#"); return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def _r(*c):
    return [_hx(x) for x in c]


# material → (rampa, translucidez 0–1, emisión 0–1, contorno)
BASE = {
    "bg":          (_r("#04071a", "#070c24", "#0b1330", "#101b40", "#16244f"), 0, 0, 0),
    "chorion":     (_r("#1a0f24", "#2c1a34", "#43263f", "#5e344d", "#7c4760", "#9c6074"), 0, 0, 1),
    "amnion":      (_r("#1b2350", "#2a3772", "#3d4f95", "#5a70b8", "#87a0dc", "#c0d0f4"), 0.75, 0, 0),
    "skin":        (_r("#2a1424", "#45202f", "#65303c", "#88444b", "#ad5e5c", "#d0806f", "#f0aa8a"), 0.35, 0, 1),
    "neural":      (_r("#14183c", "#1f2a5e", "#2f4486", "#4566b0", "#6a92d4", "#a2c4f0"), 0.2, 0, 1),
    "somite":      (_r("#3a1a2c", "#572638", "#7a3646", "#a04c56", "#c66a68", "#e8907e"), 0.3, 0, 1),
    "heart":       (_r("#2a060e", "#4e0c18", "#7a1424", "#a82232", "#d23a40", "#f2705a"), 0.25, 0.05, 1),
    "yolk":        (_r("#2a1406", "#4a260c", "#714014", "#9c5e1e", "#c6822c", "#eaae48", "#fcd88a"), 0.5, 0.08, 1),
    "vessel":      (_r("#32060e", "#5a0c1a", "#86182a", "#b42a38", "#de4a4a"), 0.2, 0, 1),
    "endothelium": (_r("#2a0a1a", "#4a1428", "#702236", "#983448", "#c0505e", "#e47c84"), 0.3, 0, 1),
    "ecm":         (_r("#1c1424", "#2a1e34", "#3c2c48", "#52405e", "#6c5878"), 0.1, 0, 0),
    "blood":       (_r("#3a0408", "#680a12", "#9c1420", "#cc2a2c", "#f05a44"), 0.1, 0, 1),
    "gut":         (_r("#2c1606", "#4c280c", "#744012", "#a05e1c", "#ca8228", "#eeaa44"), 0.3, 0, 1),
    "mesenchyme":  (_r("#24122a", "#3a1e3c", "#55304e", "#734462", "#925a72", "#b47a88"), 0.35, 0, 1),
    "mesen_cell":  (_r("#2a1430", "#42203e", "#5e3050", "#7e4462", "#a05c76", "#c47c8e"), 0.3, 0, 1),
    "epithelium":  (_r("#2a1030", "#46184a", "#682466", "#903482", "#b84c9e", "#de74ba"), 0.3, 0, 1),
    "ridge":       (_r("#26122a", "#3e1c40", "#5c2a5a", "#7e3c76", "#a45494", "#c876b0"), 0.3, 0, 1),
    "pgc":         (_r("#06262a", "#0c4044", "#16625e", "#24887a", "#3ab096", "#64d6b2", "#a8f4d6"), 0.55, 0.12, 1),
    "pgc_nucleus": (_r("#081830", "#0e2848", "#183c66", "#26568a", "#3a76ae"), 0.0, 0, 1),
    "nucleolus":   (_r("#04060e", "#0a0e1e", "#141a32"), 0, 0, 0),
    "notochord":   (_r("#1c2440", "#2a3660", "#3c4e84", "#5a70a8", "#86a0cc"), 0.2, 0, 1),
    "coelom":      (_r("#03050f", "#060a1a", "#0a1026", "#0e1632"), 0, 0, 0),
    "lipid_head":  (_r("#2a2038", "#40304e", "#5c4468", "#7c5e86", "#a080a8", "#c8a8cc"), 0.2, 0, 1),
    "lipid_tail":  (_r("#1e1424", "#2c1e32", "#3c2a42", "#4e3854"), 0.1, 0, 0),
    "kit":         (_r("#0a2a3a", "#104458", "#186078", "#22809a", "#32a4bc", "#56c8dc", "#9ae8f2"), 0.2, 0.05, 1),
    "kinase":      (_r("#0e1e3c", "#163060", "#224686", "#3260ac", "#4a80cc", "#70a6e8"), 0.2, 0, 1),
    "scf":         (_r("#3a2a04", "#5e4408", "#86620e", "#b08418", "#d8a826", "#f6d050", "#fff0a0"), 0.2, 0.25, 1),
    "phosphate":   (_r("#3a0a2a", "#601040", "#901a5a", "#c02a76", "#ec4c96", "#ff8cc0"), 0.0, 0.7, 1),
    "signal":      (_r("#2a3a08", "#46600e", "#668a16", "#8ab622", "#b2de3a", "#e0ff80"), 0.0, 0.8, 0),
    # --- Fase A (2026-12): añadidos AL FINAL para no alterar los índices de los materiales anteriores ---
    # CGP en durazno (identidad Cap01, aprobada conceptualmente). Emisión = convención de lectura constante.
    "pgc_peach":   (_r("#2c120c", "#4a2216", "#723622", "#9c4e30", "#c66e44", "#e8945e", "#ffbe8c", "#ffe0c4"), 0.55, 0.12, 1),
    "pgc_peach_nucleus": (_r("#120a1c", "#1e1028", "#2e1a38", "#42284c", "#583a62"), 0.0, 0, 1),
    # miocardio: como «heart» pero SIN emisión (el corazón se contrae; no es una fuente de luz)
    "myocardium":  (_r("#2a060e", "#4e0c18", "#7a1424", "#a82232", "#d23a40", "#f2705a"), 0.25, 0.0, 1),
    # --- Fase A.1: tejidos del embrión maestro (rampas largas y suaves; sin moteado) ---
    "embryo_skin": (_r("#2a141e", "#3c1c28", "#522632", "#6a323c", "#844248", "#9e5656", "#b86c64", "#cc8476", "#de9e8a", "#ecb9a2"), 0.45, 0, 1),
    "body_wall":   (_r("#3a1c26", "#583038", "#7a4a4c", "#a06a64", "#c4907e", "#e6b8a0"), 0.6, 0, 1),
    "retina_pigment": (_r("#07060e", "#0e0b18", "#171224", "#221a30"), 0.0, 0, 1),
    "lens":        (_r("#2a2232", "#3a3044", "#4c4258", "#60566c"), 0.3, 0, 1),
    # CGP C-1 (Fase A.1): membrana y nucléolo propios para el primer plano celular
    "pgc_peach_membrane": (_r("#4a2416", "#7a3e26", "#a85a38", "#d07c4e", "#f0a26c", "#ffcca0"), 0.3, 0.08, 1),
    "nucleolus_peach": (_r("#0c0610", "#180c18", "#261420"), 0, 0, 0),
    # Fase A.4 · compartimentos interiores de la C-1 (sólo visibles en el modo multicapa opt-in o en cortes)
    "c1_citoplasma": (_r("#3a1a12", "#5c2c1c", "#80422a", "#a65c3a", "#c8784c", "#e49a66"), 0.4, 0.04, 1),
    "c1_nucleoplasma": (_r("#1c1030", "#2c1a44", "#3e2858", "#52386e", "#684a84", "#7e5e98"), 0.2, 0, 1),
    # Fase A.5 · C-1 v2: envoltura nuclear (banda visible en cortes) y nucléolo con rampa legible (oscuro → magenta)
    "c1_envoltura": (_r("#120818", "#24102a", "#3a1a3c", "#542a50"), 0, 0, 1),
    "c1_nucleolo": (_r("#160812", "#2c0f22", "#4a1834", "#6e2448", "#94345c", "#b84a6e"), 0, 0, 1),
    # EP00 · C-1 integrada en el tejido: membrana mate (menos luz envolvente y sin emisión → sin aspecto gelatinoso)
    "c1_membrana_tejido": (_r("#3a1a12", "#5e2e1e", "#86462c", "#ac623e", "#cc8052", "#e8a070"), 0.12, 0.0, 1),
    # EP00 · cromatina (fibras del núcleo; esquemática) — el contraste con el nucleoplasma la hace legible en el corte
    "cromatina": (_r("#0c0616", "#180c28", "#26143c", "#381e52", "#4c2a68"), 0.1, 0, 1),
    # --- BySP Studios V11: escala molecular e histología del EP06 (añadidos AL FINAL; índices anteriores intactos).
    # Las rampas sirven a los looks de paleta; el perfil CINEMATIC usa data/materials/bio_pbr.json.
    "tubulin_alpha":  (_r("#0e1a2e", "#1a2e4c", "#2a4670", "#406494", "#5e86b8", "#8fb3d9"), 0.1, 0, 1),
    "tubulin_beta":   (_r("#0a1424", "#14243e", "#203860", "#305284", "#4670a8", "#5f86bf"), 0.1, 0, 1),
    "kinesin_motor":  (_r("#2a1a06", "#4a300c", "#704a14", "#9c6a20", "#c89034", "#f0c06a"), 0.1, 0, 1),
    "kinesin_neck":   (_r("#2e1206", "#52200c", "#7c3214", "#aa4a22", "#d66a34", "#ff8a4a"), 0.1, 0, 1),
    "kinesin_stalk":  (_r("#2a1a06", "#46300e", "#6a4a18", "#946a28", "#c08e40", "#e8b060"), 0.1, 0, 1),
    "trak_adaptor":   (_r("#1c1028", "#30204a", "#4a346c", "#684e92", "#8a6cb6", "#b98ad8"), 0.1, 0, 1),
    "miro":           (_r("#0c2018", "#163a2c", "#245a44", "#387e62", "#56a684", "#8ad0b0"), 0.1, 0, 1),
    "mito_outer_membrane": (_r("#2a100c", "#481c16", "#6e2e24", "#984636", "#b8604e", "#d07a68"), 0.3, 0, 1),
    "atp":            (_r("#3a0a1c", "#601430", "#8e2048", "#c03466", "#ff5a8a"), 0.0, 0, 1),
    "adp_pi":         (_r("#2a0e3a", "#46185e", "#6a2a86", "#9650b0", "#c07ae0"), 0.0, 0, 1),
    "cytosol_crowder": (_r("#14161c", "#22262e", "#363c48", "#4e5666", "#6c7486", "#9aa0b0"), 0.1, 0, 1),
    "basement_membrane": (_r("#2a2420", "#443a34", "#62564c", "#8a7c6e", "#b8aa98", "#e8dccc"), 0.35, 0, 1),
    "aorta_wall":     (_r("#2a0c0c", "#4a1818", "#702828", "#984040", "#b85a54", "#c8706a"), 0.25, 0, 1),
    "mesonephros":    (_r("#2a1412", "#46221e", "#6a3630", "#8e5048", "#b06e64", "#c98a80"), 0.3, 0, 1),
    "coelomic_epithelium": (_r("#2c1614", "#4a2622", "#703c36", "#985650", "#c07a72", "#e0a8a0"), 0.3, 0, 1),
    "ganglion":       (_r("#2a2220", "#463834", "#6a564e", "#90786c", "#b89e8e", "#e2c8b8"), 0.3, 0, 1),
    # V11 · paisaje molecular mesoescalar: colores CONVENCIONALES de ilustración (no reales)
    "mol_ribosome": (_r("#16080f", "#2e111f", "#4d1c34", "#6e294b", "#933764", "#b8457e"), 0.1, 0, 1),
    "mol_teal": (_r("#071212", "#0f2726", "#19423f", "#245e5b", "#307e79", "#3c9e98"), 0.1, 0, 1),
    "mol_green": (_r("#0e1408", "#1e2b11", "#32481c", "#486728", "#608a36", "#78ad44"), 0.1, 0, 1),
    "mol_orange": (_r("#1a0f06", "#36210e", "#5b3718", "#824f22", "#ad692e", "#d9843a"), 0.1, 0, 1),
    "mol_gold": (_r("#191408", "#342a12", "#58471e", "#7e662b", "#a88839", "#d2aa48"), 0.1, 0, 1),
    "mol_blue": (_r("#080d17", "#121d30", "#1f3051", "#2c4574", "#3b5c9b", "#4a74c2"), 0.1, 0, 1),
    "mol_pink": (_r("#190c10", "#351a22", "#592b39", "#7f3e52", "#a9536e", "#d4688a"), 0.1, 0, 1),
    "mol_lipid": (_r("#181511", "#322c23", "#554b3b", "#796b55", "#a28f71", "#cbb38e"), 0.1, 0, 1),
    "mol_membrane_protein": (_r("#0f0a15", "#21162d", "#37244b", "#4f346c", "#694690", "#8458b4"), 0.1, 0, 1),
    "mol_actin": (_r("#191307", "#35280f", "#5a441a", "#816125", "#ac8131", "#d7a23e"), 0.1, 0, 1),
    "mol_clathrin": (_r("#1b1709", "#383013", "#5f511f", "#88742d", "#b59b3c", "#e3c24c"), 0.1, 0, 1),
    "mol_chromatin": (_r("#060c13", "#0e1a29", "#182b45", "#223e63", "#2e5384", "#3a68a6"), 0.1, 0, 1),
    "mol_mito_matrix": (_r("#140811", "#2a1223", "#461f3b", "#642c55", "#863b71", "#a84a8e"), 0.1, 0, 1),
    "mol_glyco": (_r("#141217", "#2a2631", "#464052", "#655c75", "#877b9c", "#a99ac4"), 0.1, 0, 1),
    # V11 · matriz y célula orgánicas v2 (docs/v11/ESTANDAR_VISUAL_BYSP.md)
    "ecm_hidratada": (_r("#1a1418", "#2c2228", "#44363c", "#5e4c52", "#7a666a"), 0.1, 0, 0),
    # V11 · perfiles de representación molecular (convenciones declaradas; las moléculas no tienen color a esta escala)
    "cpk_c": (_r("#141414", "#2e2e2e", "#4a4a4a", "#6a6a6a", "#909090"), 0.0, 0, 1),
    "cpk_n": (_r("#060a24", "#0c1650", "#16267e", "#2238b8", "#3050f8"), 0.0, 0, 1),
    "cpk_o": (_r("#240404", "#500808", "#800a0a", "#c00c0c", "#ff0d0d"), 0.0, 0, 1),
    "cpk_s": (_r("#24240a", "#505014", "#80801e", "#c0c028", "#ffff30"), 0.0, 0, 1),
    "cpk_p": (_r("#241200", "#502800", "#804000", "#c06000", "#ff8000"), 0.0, 0, 1),
    "conv_h3": (_r("#0a1430", "#14285e", "#20408e", "#3060c0", "#4a80e8"), 0.0, 0, 1),
    "conv_h4": (_r("#0a2412", "#144a24", "#20703a", "#30a052", "#46c86c"), 0.0, 0, 1),
    "conv_h2a": (_r("#2a2408", "#5a4e10", "#8a7a18", "#c4ae24", "#f0d636"), 0.0, 0, 1),
    "conv_h2b": (_r("#2a0a0a", "#5a1414", "#8a2020", "#c03030", "#e84848"), 0.0, 0, 1),
    "conv_adn": (_r("#1e1e22", "#3c3c44", "#64646e", "#9a9aa6", "#d8d8e2"), 0.0, 0, 1),
    "org_proteina": (_r("#2a1e18", "#4e382c", "#7a5a46", "#a8826a", "#d8b49a"), 0.2, 0, 0),
    "org_adn": (_r("#141a2a", "#26304c", "#3c4a72", "#5a6c9c", "#8496c8"), 0.2, 0, 0),
    # V6 · sistema de endomembranas (colores convencionales declarados en pantalla)
    "er_membrane": (_r("#10141e", "#1e2838", "#2e3e56", "#425878", "#5a769c", "#7a96bc"), 0.2, 0, 1),
    "golgi_membrane": (_r("#1e1408", "#3a2812", "#5c401e", "#82602e", "#a88044", "#d0a462"), 0.2, 0, 1),
    "vesicle_membrane": (_r("#1c1018", "#36202e", "#56344a", "#7a4c6a", "#a0688c", "#c88cb0"), 0.2, 0, 1),
    # EP06 · trazado luminoso (ruta migratoria, línea media): convención gráfica en 3D, no una estructura biológica
    "ruta_luz": (_r("#3a2a08", "#6a4c10", "#a07a1c", "#d6aa34", "#f4d270", "#fff0b8"), 0.0, 1.0, 0),
}

LOOKS = {
    # Fase A.1 · referencia anatómica: luz clave ligada a la cámara (frontal ¾), sin gradación ni viñeta, contraste
    # moderado y difusión ordenada entre niveles. Mismas geometrías que Atlas: sólo cambia la luz.
    "neutro": {
        "title": "Anatómico neutro",
        "desc": "Iluminación anatómica neutra de referencia: clave ligada a la cámara, relleno simétrico, sin perspectiva aérea.",
        "key": [-0.55, 0.7, 0.45], "key_i": 0.85, "fill": [0.6, -0.2, 0.5], "fill_i": 0.35, "rim_i": 0.25,
        "ambient": 0.22, "fog": 0.0, "shadow_k": 6.0, "contrast": 0.9, "emissive_boost": 1.0,
        "ramps": {}, "camera_key": True, "dither": True,
    },
    # Fase A.1 · Cinematic Atlas v2 (propuesta): igual identidad que «atlas» + luz relativa a la cámara (sin caras
    # muertas), difusión ordenada 2×2 entre niveles de la rampa (gradientes orgánicos sin bandas), contraluz más alto.
    "atlas_v2": {
        "title": "Cinematic Atlas v2 (propuesta)",
        "desc": "Atlas con clave relativa a la cámara, contraluz frío, difusión ordenada y perspectiva aérea.",
        "key": [-0.55, 0.7, 0.45], "key_i": 1.0, "fill": [0.6, -0.2, 0.5], "fill_i": 0.24, "rim_i": 0.7,
        "ambient": 0.14, "fog": 0.0018, "shadow_k": 10.0, "contrast": 1.05, "emissive_boost": 1.0,
        "depth_cue": 0.45, "vignette": 0.22, "ramps": {}, "camera_key": True, "dither": True,
    },
    # Fase A.5 · variantes experimentales de identidad pixel art (misma geometría, cámara y luz relativa a la cámara
    # que atlas_v2). El píxel forma parte del proceso: resolución interna baja (plan.size) con escalado entero por
    # vecino más próximo (plan.upscale), rampas cortas, contorno de silueta, limpieza de píxeles huérfanos.
    "atlas_pixel": {
        "title": "Cinematic Atlas Pixel (experimental)",
        "desc": "Pixel art claramente visible: rampas de ≤5 tonos, sombreado escalonado sin difusión, contorno de "
                "silueta azul marino, sombras duras, píxeles huérfanos eliminados.",
        "key": [-0.55, 0.7, 0.45], "key_i": 1.0, "fill": [0.6, -0.2, 0.5], "fill_i": 0.3, "rim_i": 0.7,
        "ambient": 0.2, "fog": 0.0, "shadow_k": 10.0, "contrast": 1.0, "emissive_boost": 1.0,
        "depth_cue": 0.3, "vignette": 0.1, "ramps": {}, "camera_key": True, "dither": False,
        "max_levels": 5, "edges": "silueta", "outline_rgb": [6, 8, 26], "clean": True, "halo": False, "detail_scale": 0.0,
    },
    "atlas_hd2d": {
        "title": "Cinematic Atlas HD-2D (experimental)",
        "desc": "Pixel art con profundidad: rampas completas con difusión ordenada 2×2, contorno selectivo (tono oscuro del propio "
                "material), halo de contraluz y desenfoque de planos lejanos en pasos cuantizados y reajustados a la paleta.",
        "key": [-0.55, 0.7, 0.45], "key_i": 1.0, "fill": [0.6, -0.2, 0.5], "fill_i": 0.24, "rim_i": 0.8,
        "ambient": 0.15, "fog": 0.0018, "shadow_k": 12.0, "contrast": 1.08, "emissive_boost": 1.2,
        "depth_cue": 0.45, "vignette": 0.12, "ramps": {}, "camera_key": True, "dither": True,
        "edges": "selectivo", "clean": False, "dof": 0.35, "rim_glow": 0.5, "detail_scale": 0.5,
    },
    "atlas_cine": {
        "title": "Cinematic Atlas (A.6, candidato experimental)",
        "desc": "Base HD-2D (270×480 → ×4) SIN tramado (evita la rejilla y su desplazamiento en movimiento), con el contorno de "
                "silueta azul marino y la limpieza de píxeles huérfanos de la variante B; rampas completas; halo de contraluz y "
                "desenfoque lejano cuantizados.",
        "key": [-0.55, 0.7, 0.45], "key_i": 1.0, "fill_i": 0.26, "fill": [0.6, -0.2, 0.5], "rim_i": 0.8,
        "ambient": 0.16, "fog": 0.0018, "shadow_k": 12.0, "contrast": 1.08, "emissive_boost": 1.2,
        "depth_cue": 0.45, "vignette": 0.12, "ramps": {}, "camera_key": True, "dither": False,
        "edges": "silueta", "outline_rgb": [6, 8, 26], "clean": True, "dof": 0.35, "rim_glow": 0.5, "detail_scale": 0.5,
    },
    # EP00 v3 · dirección documental (propuesta): mismo motor y geometría; sombreado continuo (sin escalones de paleta),
    # sin contornos, antialiasing ×3, luz más suave y envolvente, perspectiva aérea, profundidad de campo y grano finos.
    "documental": {
        "title": "Documental médico (EP00 v3, propuesta)",
        "desc": "Sombreado continuo sin pixelado ni contornos; luz clave suave relativa a la cámara, relleno cálido, "
                "contraluz frío tenue, profundidad de campo y perspectiva aérea continuas.",
        "key": [-0.55, 0.7, 0.45], "key_i": 0.95, "fill": [0.6, -0.2, 0.5], "fill_i": 0.3, "rim_i": 0.45,
        "ambient": 0.2, "fog": 0.0014, "shadow_k": 7.0, "contrast": 1.04, "emissive_boost": 0.6,
        # tonos de tejido fresco (sin código de colores esquemático): rosados, cremas y violáceos apagados
        "ramps": {"neural": _r("#3a2a34", "#5e4652", "#86687a", "#a88c9c", "#c8b0bc", "#e2d0d8"),
                  "endothelium": _r("#40141a", "#6a2228", "#923a3a", "#b45a52", "#d07a6c"),
                  "vessel": _r("#40141a", "#6a2228", "#923a3a", "#b45a52", "#d07a6c"),
                  "blood": _r("#2a0808", "#4a1010", "#6e1a18", "#902a22", "#b03c2e"),
                  "gut": _r("#3e2a1e", "#6a4a34", "#94704e", "#b8946c", "#d6b890"),
                  "somite": _r("#3a2030", "#5a3446", "#7c4c5e", "#9c6678", "#ba8494"),
                  "ridge": _r("#4a2a2a", "#704040", "#985a54", "#bc786c", "#d89888"),
                  "notochord": _r("#3c3640", "#605866", "#867e8a", "#aca4ae", "#cec8d0"),
                  "mesenchyme": _r("#2e1a26", "#4a2c3c", "#664056", "#82566c", "#9e6e84", "#ba8aa0"),
                  "mesen_cell": _r("#34202c", "#523646", "#704c60", "#8e647a", "#ac7e94", "#c89cb0"),
                  "epithelium": _r("#3a2430", "#5c3a4a", "#7e5466", "#a07084", "#c090a2"),
                  "c1_membrana_tejido": _r("#4a2c22", "#76483a", "#a06a54", "#c48c72", "#deae92", "#f0cab0"),
                  "ecm": _r("#262636", "#36364a", "#4a4a60", "#606078")},
        "camera_key": True, "continuo": True, "depth_cue": 0.5, "dof": 0.7, "vignette": 0.35,
        "bloom": 0.25, "grain": 2.2, "rim_tint": 0.12, "saturation": 0.88, "detail_scale": 1.6,
    },
    # BySP · lenguaje documental oficial: realismo médico contemporáneo, iluminación naturalista (studio/cine3d/naturalista.py)
    "naturalista": {
        "title": "Documental naturalista (BySP)",
        "desc": "Sombreado físico suave: sol con sombras blandas, cielo frío, transluminación, oclusión, profundidad de campo.",
        "key": [-0.55, 0.7, 0.45], "key_i": 1.0, "fill": [0.6, -0.2, 0.5], "fill_i": 0.3, "rim_i": 0.4,
        "ambient": 0.2, "fog": 0.002, "shadow_k": 8.0, "contrast": 1.0, "emissive_boost": 0.5,
        "camera_key": True, "naturalista": True, "dof": 1.2, "bloom": 0.12, "exposure": 0.9, "vignette": 0.3,
        "grain": 1.6, "detail_scale": 1.6, "ramps": {"neural": _r("#3a2a34", "#5e4652", "#86687a", "#a88c9c", "#c8b0bc", "#e2d0d8"),
                  "endothelium": _r("#40141a", "#6a2228", "#923a3a", "#b45a52", "#d07a6c"),
                  "vessel": _r("#40141a", "#6a2228", "#923a3a", "#b45a52", "#d07a6c"),
                  "blood": _r("#2a0808", "#4a1010", "#6e1a18", "#902a22", "#b03c2e"),
                  "gut": _r("#3e2a1e", "#6a4a34", "#94704e", "#b8946c", "#d6b890"),
                  "somite": _r("#3a2030", "#5a3446", "#7c4c5e", "#9c6678", "#ba8494"),
                  "ridge": _r("#4a2a2a", "#704040", "#985a54", "#bc786c", "#d89888"),
                  "notochord": _r("#3c3640", "#605866", "#867e8a", "#aca4ae", "#cec8d0"),
                  "mesenchyme": _r("#2e1a26", "#4a2c3c", "#664056", "#82566c", "#9e6e84", "#ba8aa0"),
                  "mesen_cell": _r("#34202c", "#523646", "#704c60", "#8e647a", "#ac7e94", "#c89cb0"),
                  "epithelium": _r("#3a2430", "#5c3a4a", "#7e5466", "#a07084", "#c090a2"),
                  "c1_membrana_tejido": _r("#4a2c22", "#76483a", "#a06a54", "#c48c72", "#deae92", "#f0cab0"),
                  "ecm": _r("#262636", "#36364a", "#4a4a60", "#606078")},
    },
    "atlas": {
        "title": "Cinematic Atlas",
        "desc": "Luz clave cálida desde arriba-izquierda, relleno frío, sombras suaves, perspectiva aérea azul marino "
                "y viñeta escalonada; legible, docente y con profundidad cinematográfica. Dirección de arte por defecto.",
        "key": [-0.55, 0.7, 0.45], "key_i": 1.0, "fill": [0.6, -0.2, 0.5], "fill_i": 0.28, "rim_i": 0.55,
        "ambient": 0.16, "fog": 0.0018, "shadow_k": 10.0, "contrast": 1.0, "emissive_boost": 1.0,
        "depth_cue": 0.45, "vignette": 0.22,  # Cinematic Atlas: separación de planos + encuadre (cuantizados)
        "ramps": {},
    },
    "biolum": {
        "title": "Bioluminiscente",
        "desc": "Clave baja, entorno muy oscuro, borde y emisión intensos (células y señales «brillan»).",
        "key": [-0.3, 0.8, 0.5], "key_i": 0.55, "fill": [0.7, -0.4, 0.3], "fill_i": 0.12, "rim_i": 1.0,
        "ambient": 0.08, "fog": 0.0035, "shadow_k": 6.0, "contrast": 1.15, "emissive_boost": 2.2,
        "ramps": {"bg": _r("#020410", "#04081a", "#060c24", "#0a1230", "#0e1a3e"),
                  "skin": _r("#160a1e", "#26102e", "#3c1a44", "#58285e", "#7a3a7c", "#a054a0", "#cc7ec6")},
    },
    "dramatico": {
        "title": "Clínico dramático",
        "desc": "Luz lateral dura, contraluz marcado y sombras largas; máximo volumen y profundidad.",
        "key": [-0.85, 0.35, 0.3], "key_i": 1.25, "fill": [0.5, 0.1, 0.8], "fill_i": 0.1, "rim_i": 0.9,
        "ambient": 0.06, "fog": 0.0025, "shadow_k": 22.0, "contrast": 1.3, "emissive_boost": 1.3,
        "ramps": {},
    },
}

NAMES = list(BASE)
INDEX = {n: i for i, n in enumerate(NAMES)}


def palette(look="atlas"):
    """→ (LUT[mat, i, 3], niveles[mat], props[mat, 3] = translucidez, emisión, contorno)."""
    L = LOOKS[look]
    ramps = [L["ramps"].get(n, BASE[n][0]) for n in NAMES]
    if L.get("max_levels"):  # Fase A.5: rampas cortas (se conservan los extremos y tonos equiespaciados)
        k = int(L["max_levels"])
        ramps = [r if len(r) <= k else [r[int(round(i))] for i in np.linspace(0, len(r) - 1, k)] for r in ramps]
    nmax = max(len(r) for r in ramps)
    lut = np.zeros((len(NAMES), nmax, 3), np.uint8)
    for i, r in enumerate(ramps):
        lut[i, :len(r)] = r; lut[i, len(r):] = r[-1]
    lev = np.array([len(r) for r in ramps])
    props = np.array([[BASE[n][1], BASE[n][2], BASE[n][3]] for n in NAMES], np.float32)
    return lut, lev, props
