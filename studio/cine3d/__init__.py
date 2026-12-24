"""BySP Studios (antes 8bitsMedicine) V8.1 — motor cinematográfico 3D en píxel («cine3d»).

Geometría 3D por campos de distancia con signo (SDF) generados desde DATOS (escena JSON → GLSL con plantillas
de una lista blanca; nunca código libre), trazado de rayos en GPU con ModernGL (OpenGL 3.3+; en CPU mediante
Mesa llvmpipe si no hay GPU), y el pipeline de píxel heredado (8bitsMedicine): material + luz por píxel → rampas de
paleta por material, contornos por discontinuidad de profundidad/material, reducción por cobertura
(supermuestreo temporalmente estable).

Aporta lo que el motor 2,5D no puede: profundidad real, oclusión, sombras dinámicas, translucidez,
niebla volumétrica, deformación orgánica, cámaras 3D (órbita, grúa, dolly con paralaje real),
cortes anatómicos por planos y transiciones multiescala continuas.
"""
ENGINE = "cine3d"
VERSION = "8.1.0"
