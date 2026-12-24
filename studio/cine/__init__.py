"""BySP Studios (antes 8bitsMedicine Studio) V8 — Biomedical Cinematic Engine (motor «cine»).

Pipeline por fotograma (resolución interna 540×960, escalado entero ×2 → 1080×1920):
  mundo (geometría procedural, simulación) → cámara (encuadre, parallax, enfoque)
  → G-buffer por capas (material, nivel de luz, altura, profundidad)
  → iluminación (clave + relleno + contorno + oclusión de contacto + sombras proyectadas + emisión + haces volumétricos)
  → cuantización a rampas de paleta con tramado anclado al mundo → contorno pixel art → niebla/enfoque por capa
  → compositor (texto, HUD y subtítulos a resolución final, heredados de V7).
"""
ENGINE = "cine"
VERSION = "8.0.0"
