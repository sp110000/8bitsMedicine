# 8bitsMedicine Studio V8 — Biomedical Cinematic Engine: arquitectura y decisiones

## Pipeline

```
ChatGPT (MCP) / REST / CLI ── ops.py ──► validación BioScene 2.1 (cine/schema.py: catálogo real, límites, datos puros)
        │                                         │
        │                              Kokoro (voz primero) → faster-whisper (palabras) → línea de tiempo
        │                                         │                      (narration.py: nunca recorta voz)
        ▼                                         ▼
  CineEpisode (cine/episode.py) ── por escena: Mundo (cine/worlds.py) + Cámara (cine/camera.py) + Rótulos
        │      Mundo = geometría anatómica procedural (geom.py, entities.py) + simulación de agentes (sim.py)
        │              + estado morfológico (p. ej. plegamiento 0→1) + anclas con nombre e IDs persistentes
        ▼
  Raster diferido de píxel (cine/raster.py) a 540×960:
     máscaras sin antialiasing → altura por transformada de distancia (bisel) → normales → luz clave envolvente
     (translucidez), luz de borde, oclusión de contacto + sombra proyectada, emisión → rampas de paleta por material
     con tramado Bayer 4×4 anclado al mundo → contornos selectivos de 1 px → brillo cuantizado → viñeta en niveles
        ▼
  Compositor (engine/render.Episode): ×2 vecino-más-cercano a 1080×1920; HUD, rótulos, subtítulos y pie
  dibujados a la rejilla de texto sin antialiasing; identidad de asignatura (azul marino + acento)
        ▼
  Render paralelo por segmentos de 10 s con caché/reanudación (hash incluye el código del motor) → FFmpeg
  H.264 + AAC → QA (qa.py + cine/metrics.py) → Drive verificado por API (storage.py)
```

## Módulos

| módulo | responsabilidad |
|---|---|
| `cine/materials.py` | 30+ materiales: rampa de paleta, difusa, contorno, translucidez, emisión |
| `cine/raster.py` | `Canvas`: búferes de material, nivel de luz, borde, z, emisión, IDs; `paint()`; `resolve()` cuantiza con tramado |
| `cine/geom.py` | ruido de valor/fBm/Worley anclado al mundo, Catmull-Rom, remuestreo por longitud de arco, ondulación orgánica, coordenadas de banda (s, d) |
| `cine/view.py` | cámara → píxel con encaje a la rejilla entera (sin «nadado» del tramado) y parallax por plano |
| `cine/entities.py` | fondo con profundidad, tejido (células de Worley), epitelio (membranas, núcleos basales), tubo (pared + luz + flujo laminar), eritrocito bicóncavo, `CellShape` (lóbulos, pseudópodos, división con surco, apoptosis con burbujas y fragmentación, núcleo/nucléolos/mitocondrias con LOD, receptores) |
| `cine/sim.py` | agentes: paseo aleatorio persistente (OU), guía de contacto por corredor, quimiotaxis a campo gaussiano, confinamiento, repulsión, división conservativa, apoptosis de extraviadas; determinista y cacheado |
| `cine/camera.py` | claves con easing Bézier, zoom logarítmico, seguimiento críticamente amortiguado, deriva «cámara en mano» determinista |
| `cine/worlds.py` | mundos: `embrion_sagital` (disco trilaminar → embrión plegado en C, amnios, saco vitelino con islotes, alantoides, pedículo, intestino posterior, tubo neural, notocorda, somitas, corazón, corion con vellosidades), `corte_transversal` (tubo neural, notocorda, aorta con flujo, mesonefros, crestas gonadales, mesenterio dorsal, celoma, intestino), `gonada_destino` |
| `cine/episode.py` | escenas, continuidad (`continue`), transiciones `cut`/`section`/`dither`, rótulos anclados, informe de entidades |
| `cine/schema.py` | BioScene 2.1: validación, capacidades, avisos, clasificación de fidelidad |
| `cine/metrics.py` | métricas objetivas del MP4 |
| `storage.py` | persistencia con estados y verificación por API (ver `docs/PERSISTENCIA.md`) |

## Evaluación de tecnologías (decisiones)

| tecnología | evaluación en este proyecto | decisión |
|---|---|---|
| NumPy | base de todos los búferes; vectoriza sombreado y cuantización | **usada** |
| OpenCV (headless) | `fillPoly` LINE_8 (polígonos sin antialiasing), `distanceTransformWithLabels` (bisel y coordenadas de banda), métricas | **usada** |
| SciPy | utilidades numéricas | dependencia ligera |
| Numba | probada; la simulación es corta (≤ 64 agentes) y se cachea: no es el cuello de botella | opcional, no requerida |
| ModernGL | instalada; **no hay contexto OpenGL/EGL** en este contenedor (ni en todos los Colab gratuitos) | no usada; el raster CPU es determinista y portable |
| PyTorch / Taichi | no aportan sin GPU; añaden cientos de MB | descartadas por ahora |
| Blender | no disponible aquí; render 3D fotorrealista contrario a la identidad pixel-art | descartado |
| FFmpeg | codificación H.264/AAC, recortes, comparativas | **usada** |
| GPU | `get_capabilities().system` la detecta; el motor no la requiere | CPU por defecto |

**2D / 2.5D / 3D.** Se eligió **2.5D en píxel**: geometría 2D procedural con altura implícita (bisel por distancia),
normales y luz, planos con parallax y orden en z. Da volumen y profundidad sin perder la nitidez del píxel ni
introducir el aspecto de 3D genérico. Un 3D real (mallas) haría falta para rotaciones de órganos completos:
queda como capacidad no implementada (`get_capabilities().missing`).

## Antiparpadeo («shimmer»)

- El desplazamiento de cámara se encaja a píxeles enteros; el ruido y el tramado se anclan a coordenadas de
  mundo (no de pantalla): al moverse la cámara, la textura viaja con el tejido.
- Zoom continuo: el tramado Bayer usa el desfase entero de la cámara; las texturas se muestrean en mundo.
- Medido en el MP4 con `metrics.temporal` (píxeles A→B→A).

## Seguridad

Los proyectos son datos: claves ejecutables y rutas prohibidas, tamaños y conteos limitados, mundos/mecanismos
sólo del catálogo. El servidor sigue exigiendo token; ninguna credencial en el repositorio; Drive privado por defecto.

## Licencias

Todo el código del motor es propio. Dependencias: NumPy (BSD-3), OpenCV (Apache-2.0), SciPy (BSD-3),
Pillow (MIT-CMU), FFmpeg (LGPL/GPL según compilación, invocado como programa externo), Kokoro-82M (Apache-2.0),
kokoro-onnx (MIT), faster-whisper (MIT), google-api-python-client (Apache-2.0). Tipografías: las ya
documentadas en V6/V7. No se usan recursos gráficos de terceros: toda la geometría es procedural.
