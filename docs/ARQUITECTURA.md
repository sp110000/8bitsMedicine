# 8bitsMedicine Studio V6 — Arquitectura del motor

## Auditoría de partida (V5)
| Área | Estado encontrado | Decisión |
|---|---|---|
| Voz (`tts.py`, `narration.py`, `textnorm.py`) | Sólida: Kokoro + Piper, frase a frase con marcas exactas por frase, ajuste a 60 s | **Conservada.** Añadido `max_speed`, `gap`, `lead_in` configurables |
| Voz predeterminada | Código `ia_femenina` vs. README «em_alex» | Unificada en `kokoro:em_alex` (masculina, documentada); prueba automática que lo vigila |
| Video (`video.py`) | Titulares + viñetas + un sprite 8×8 genérico decorativo | Sustituido para BioScene por `studio/engine/`. `video.py` se mantiene para el formato clásico |
| Resaltado de palabras | Estimado por caracteres, presentado sin advertencia | Alineación real con Whisper; la estimación se etiqueta como tal |
| Servidor | Sin autenticación, expuesto por túnel público | Token obligatorio en `/api` y `/out` (comparación en tiempo constante) |
| Guion EP01 | «inducen la gónada», BMP4/epiblasto como hecho humano, teratoma por migración como mecanismo | Corregido; afirmaciones con nivel de evidencia |

## Selección tecnológica
| Opción | Veredicto | Motivo |
|---|---|---|
| **Pillow + NumPy** | **Elegida** | Polígonos/elipses sin antialiasing = píxel nítido nativo; ~70–90 ms/fotograma en CPU; sin GPU; funciona en Colab gratuito |
| FFmpeg (stdin rawvideo) | Elegida | Sin archivos intermedios (poco disco en Colab) |
| faster-whisper (int8, CPU) | Elegida (opcional) | Alineación por palabras real, MIT, modelo abierto |
| jsonschema | Elegida | Validación estándar del DSL |
| ModernGL / shaders | Descartada en V6 | Colab gratuito no garantiza GPU/EGL; el cuello de botella no es el ráster sino el diseño |
| Skia | Aplazada | Antialiasing por defecto (contrario a la estética); útil para tipografía futura |
| Pygame | Descartada | Requiere contexto de ventana/SDL; no aporta sobre Pillow para render offline |
| SVG | Descartada para el arte | Vectorial suavizado; contradice el píxel cuadrado |

## Principio clave: redibujar, nunca ampliar
El mundo se dibuja a **360×640** directamente a través de la cámara y se escala ×3 con *nearest neighbor* a 1080×1920. Cada píxel mide siempre 3×3 en pantalla. Al acercar la cámara no se amplía un mapa de bits: los componentes **redibujan** con más detalle según `View.ppu` (píxeles por unidad de mundo). Una prueba (`test_nearest_neighbor_pixel_grid`) verifica los bloques 3×3 y otra (`test_lod_reveals_detail`) que el zoom revela estructura nueva.

## Módulos
```
studio/engine/
  palette.py     rampas con desplazamiento de tono (sombras→azul, luces→amarillo); colores por asignatura
  pixel.py       View (mundo→pantalla, parallax), sombreado escalonado, blobs orgánicos, tubos, tramado Bayer
  camera.py      cámara virtual: fotogramas clave, zoom logarítmico, seguimiento de grupos, foco
  components.py  biblioteca procedural (estructuras + entidades) con metadatos, anclajes y LOD
  sim.py         comportamientos biológicos deterministas (paso fijo) + campos de señal (difusión)
  dsl.py         BioScene DSL: JSON Schema versionado, validación semántica, referencias temporales
  scene.py       runtime de escena: capas 1–9, animación de parámetros, revelado tramado, iluminación selectiva
  render.py      compositor: HUD, etiquetas con líneas guía, subtítulos karaoke, transiciones, FFmpeg
  library_sheet.py  catálogo visual y exportación de sprites
studio/align.py     alineación por palabras (Whisper) / estimación declarada
studio/bioscene.py  orquestador: narración → alineación → video → QA (+ caché de narración)
studio/qa.py        control de calidad medido + hoja de contacto
```

## Flujo
```
.bioscene.json ─validate─► narración Kokoro por escena (la voz fija la duración)
   └► alineación Whisper (palabras) ─► referencias {"word": "alantoides"} resueltas a segundos
   └► Episode: por fotograma → SceneRuntime(s) → capas 1–9 (360×640) ─×3 NN─┐
                                   rejilla de texto 540×960 (sin AA) ─×2 NN─┴► FFmpeg H.264/AAC
   └► QA (formato, audio, sincronía, textos, estática, identidad) + hoja de contacto
```

## Capas
1 fondo (viñeta tramada + partículas con parallax) · 2 estructuras profundas (corion) · 3 órganos/embrión · 4 tejidos · 5 entidades activas · 6 partículas funcionales (señales) · 7 iluminación selectiva (foco tramado) · 8 profundidad (atenuación atmosférica `dim`) · 9 líneas guía de etiquetas · 10 HUD · 11 subtítulos. Cada estructura tiene `layer` y parámetros animables por separado (`animate`), incluido `reveal` (aparición tramada).

## Simulación: pedagógica, no cuantitativa
Comportamientos: `attach` (célula ligada a tejido que se deforma), `rest`, `follow_path` (migración ameboide avance/pausa), `chemotaxis` (gradiente + ruido, reparto entre fuentes), `divide` (mitosis), `differentiate`, `apoptosis`, `bind` (ligando-receptor), `SignalField` (difusión con captura por la célula diana). **Velocidades y tiempos son representativos, no mediciones**; ningún resultado tiene valor predictivo.

## Rendimiento medido (CPU 4 núcleos, este entorno)
EP01 completo (voz Kokoro + Whisper small + 1800 fotogramas + QA): **2 min 17 s**. Render ≈70–90 ms/fotograma. Colab gratuito (2 vCPU) no medido aquí: estimación 4–6 min.
