# Referencia visual, revisión científica, limitaciones y hoja de ruta

## 1. Videos originales de @8bitsMedicine — PENDIENTE
**No se han proporcionado** y no están en el repositorio. Por tanto **no se afirma** que V6 iguale o supere su calidad. En cuanto se suban (p. ej. `reference/originales/*.mp4`), el análisis previsto es:
- extracción fotograma a fotograma (`ffmpeg -vf fps=…`) y medición de: tamaño de píxel efectivo (detección de bloques), paleta (k-means / histograma), densidad de detalle (bordes por área), proporción de pantalla ocupada por texto vs. animación, cadencia de cambios visuales (diferencia entre fotogramas), duración de planos y transiciones;
- tabla comparativa original ↔ V6 y documentación explícita de cualquier pérdida de detalle;
- incorporación de fotogramas originales a la regresión visual.

Mientras tanto, el estándar aplicado es la especificación de identidad del encargo:

| Rasgo | Implementación V6 | Verificación |
|---|---|---|
| Fondo azul marino profundo | rampa `navy` + viñeta tramada Bayer | QA: 77 % de píxeles de margen en azul marino |
| Píxel cuadrado, nearest neighbor, sin suavizado | arte nativo 360×640 ×3; texto 540×960 sin AA ×2 | prueba de bloques 3×3 (>97 % del área) |
| Sombras escalonadas, luz volumétrica en píxel | capas concéntricas desplazadas hacia la luz; rampas con desplazamiento de tono | inspección humana |
| Profundidad multicapa | parallax de partículas, atenuación atmosférica, foco tramado | inspección humana |
| Anatomía reconocible y rica | componentes con LOD (epiblasto/hipoblasto celular, islotes sanguíneos, túbulos mesonéfricos, receptores KIT…) | `test_lod_reveals_detail` |
| HUD discreto | banda superior (asignatura, unidad, episodio, tema, semana, escala) ≈ 8 % de la altura | QA de recortes |
| Textos legibles en móvil | subtítulos 46 px, etiquetas 30 px, HUD 24–34 px (sobre 1080) | QA de recortes y solapes |
| Animación protagonista | ≥ 75 % de la superficie es mundo animado; 0 s de periodos estáticos > 4 s medidos | QA |

## 2. EP01 — cambios científicos respecto al guion anterior
| Antes | Ahora | Motivo |
|---|---|---|
| «Señales como BMP4 inducen su especificación en el epiblasto» (como hecho humano) | «En humanos su origen exacto aún se estudia; en primates apunta al amnios o al epiblasto posterior» + rótulo «Origen humano: en estudio» | BMP4/epiblasto procede sobre todo del ratón; en macaco se especifican en el amnios naciente (Sasaki 2016) |
| «Si no llegan, la gónada no se desarrolla correctamente» / viñeta «Inducen la gónada» | Las crestas se muestran formándose (epitelio celómico) independientemente; las CGP las colonizan | Las CGP no inducen por sí mismas la formación de la gónada |
| «Si quedan en ubicación anómala pueden originar teratomas, como el sacrococcígeo» | «Algunos tumores germinales surgen en la línea media… su origen exacto sigue en estudio» + rótulo de evidencia | Hipótesis plausible, no mecanismo establecido |
| SCF/c-KIT como guía, sin nivel de evidencia | «En modelos animales…» + rótulo «Evidencia: modelos animales» | Datos mayoritariamente murinos |
| — | Apoptosis de CGP extraviadas, con «Evidencia: sobre todo ratón» | Coherente con la correlación clínica |

Simplificaciones pedagógicas y afirmaciones con nivel de evidencia: ver bloque `science` del archivo BioScene.
**Referencias citadas de memoria por el asistente (sin DOI)**: todas marcadas `"verify": true`. Deben verificarse antes de publicar.
**Estado de revisión**: `pendiente`. El motor avisa en cada producción; la aprobación final corresponde al Dr. Santiago Polo (cambiar `review.status` a `aprobado` con `approved_by` y `date`).

## 3. Resultados reales de pruebas (este entorno, CPU 4 núcleos)
- `tests/test_engine.py`: 10/10 (DSL y versionado, referencias temporales, determinismo, rejilla NN, LOD, comportamientos con significado —proliferación aumenta células, la extraviada se elimina, CGP terminan en las crestas—, sprites distintos por tipo celular, regresión visual frente a `tests/golden/`, token del servidor, voz predeterminada).
- `tests/test_studio.py`: 3/3 (incluye síntesis real Kokoro).
- QA del EP01 final: 18/18 comprobaciones (`samples/ep01_cgp_v6/qa_report.json`): 1080×1920, 30 fps, H.264+AAC, 60,0 s, voz en todas las frases, narración termina en 58,9 s, velocidad 1,065×, alineación Whisper 93,4 % de palabras, 0 textos cortados, 0 solapes, 0 fotogramas negros, 0 s estáticos.
- **La evaluación humana sigue siendo obligatoria**: las métricas no certifican calidad estética ni rigor.

## 4. Limitaciones conocidas
1. Sin comparación con los originales (no disponibles).
2. La geometría del embrión sagital es esquemática (arco paramétrico); faltan esbozos de extremidades, placodas y la cola en detalle.
3. El paso epiblasto → pared del saco vitelino se representa como trayectoria directa (vía real no establecida en humanos; declarado).
4. Los rótulos en la escena de destino gonadal pueden tapar parcialmente células en planos cercanos.
5. Texto con DejaVu sin antialiasing: legible, pero no es una fuente pixel diseñada a medida.
6. La previsualización en la PWA usa tiempos estimados (sin voz) para ser instantánea.
7. Alineación: siglas expandidas (SCF → «ese ce efe») no se reconocen y se interpolan (marcadas `aligned: false`).
8. La caché de narración se pierde al reiniciar Colab (salvo que la salida se guarde en Drive).
9. Rendimiento en Colab gratuito no medido en esta sesión.
10. Biblioteca inicial: faltan corazón adulto, pulmón, riñón, hígado, ojo, oído, epitelios, músculo, Golgi/RE/lisosomas, canales iónicos, anticuerpos; y comportamientos de meiosis, endo/exocitosis, ósmosis, potencial de acción, contracción, ventilación, invaginación.

## 5. Hoja de ruta
- **V6.1** — Subir originales → informe comparativo + golden de referencia. Fuente pixel propia (bitmap 5×7/8×8 con tildes). Pasada de arte sobre el embrión sagital (extremidades, cola, placoda ótica). Revisión médica del EP01.
- **V6.2** — Biblioteca celular: orgánulos (RE, Golgi, lisosomas, vesículas), membrana con bicapa en LOD alto, canales/transportadores; comportamientos endocitosis/exocitosis, difusión/ósmosis, transporte activo.
- **V6.3** — Meiosis y gametogénesis (EP02–EP04), cromosomas animados; invaginación/evaginación (gastrulación, neurulación) como deformación de láminas.
- **V6.4** — Fisiología: potencial de acción, contracción muscular (sarcómero), flujo sanguíneo pulsátil, ventilación e intercambio gaseoso; corazón, pulmón, riñón a varias escalas con transiciones órgano→tejido→célula.
- **V6.5** — Cola de lotes en la PWA, guardado en Drive, plantillas BioScene por asignatura, generador de BioScene a partir de guion con revisión obligatoria.
- **V7** — Modo interactivo (navegador/WebGL o canvas) reutilizando el mismo BioScene: simulaciones explorables y versiones para pacientes.
