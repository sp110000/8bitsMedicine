# GÉNESIS EP00 V1 — Prueba de aceptación: 11 fotogramas de referencia

Fotogramas renderizados en Blender 4.2.3 (Cycles, OptiX) en una GPU Tesla T4 de Kaggle (cuota gratuita), a 1080×1920.
Muestreo: 384–512 spp con denoise OIDN. Nada procede del storyboard: todo es geometría, materiales y luces 3D.
El storyboard se usa solo en `comparacion_storyboard_v1.jpg` para revisión interna.

## Tiempos y VRAM (`render_report.json`)
| Plano | spp | Render (s) | Pared total (s) | VRAM pico (MiB) |
|---|---|---|---|---|
| P01 | 512 | 78 | 82 | 1007 |
| P02 | 384 | 69 | 71 | 979 |
| P03 | 384 | 76 | 86 | 2687 |
| P04 | 512 | 97 | 103 | 1225 |
| P05 | 384 | 91 | 1205* | 4015 |
| P06 | 512 | 63 | 69 | 1327 |
| P07 | 512 | 161 | 183 | 3335 |
| P08A | 512 | 50 | 70 | 1011 |
| P08B | 384 | 39 | 48 | 891 |
| P09 | 512 | 115 | 118 | 1013 |
| P10 | 384 | 69 | 79 | 2697 |

\* En P05 la pared incluye construir y simular en tela 10 durmientes (una vez por escena, no por fotograma).
La VRAM pico es como mucho de 4 GB sobre 15 GB, así que hay margen.

## Estimación para los 75 s (1800 fotogramas)
Media de ~80 s/fotograma a 384–512 spp ≈ 40 h de GPU. La cuota gratuita de Kaggle es de ~30 h/semana.
Con 128–192 spp más denoise (~25–30 s/fotograma) quedaría en ≈ 13–15 h, factibles en 1–2 semanas de cuota gratuita, con checkpoints por plano.

## Diferencias frente al storyboard (honesto)
| Plano | Estado | Diferencias principales |
|---|---|---|
| P01 | Parcial | La estructura sale casi negra y el cuadrado roto apenas se lee; el planeta es correcto pero más plano (le falta el borde atmosférico fino) |
| P02 | Insuficiente | Las nubes volumétricas existen, pero están lavadas y sin contraste ni cúmulos definidos; no se ve la curvatura |
| P03 | Parcial | El río meándrico y el valle en U funcionan; la textura de roca muestra repetición visible y la vegetación es escasa; sin nubes bajas |
| P04 | Insuficiente | El encuadre a resolución completa corta el sensor: se ve la varilla y no el cuerpo; no hay gotas visibles en primer plano |
| P05 | Insuficiente | La multitud es geométricamente real, pero de lejos se lee como un amasijo; no hay héroes legibles en primer plano; parece un páramo, no un prado |
| P06 | Parcial | Las manos tienen 5 dedos, SSS y agua con refracción; el color de piel es saturado y falta el chorro de agua y las gotas en la piel |
| P07 | Parcial | El refugio, las 3 acciones y el fuego están presentes; la llama es pequeña, el humo no se ve y la ropa es oscura o poco rústica |
| P08A | Bueno | Mecanismo coherente de engranajes y registro; menos denso que el panel |
| P08B | Parcial | Sin sobreexposición, pero vacío: le faltan microscopio en cuadro, instrumentos y profundidad |
| P09 | Bueno | Lado nocturno, luces de ciudades, terminador y estructura; el cuadrado no es visible |
| P10 | Parcial | Amanecer con continuidad de P03 y bruma; repetición de textura en laderas; falta el sol en cuadro y la transición al título |

## Pendientes antes del render completo
1. P04: reencuadrar el cuerpo del sensor y añadir gotas en primer plano.
2. P05: héroes en primer plano y prado más denso y verde.
3. P02: cúmulos con más contraste y curvatura visible.
4. P01/P09: iluminar la estructura y agrandar el cuadrado roto.
5. P03/P10: romper la repetición de textura.
6. P07: llama y humo.
7. P06: tono de piel y gotas.
8. Animación (respiración, agua, fuego) y la transición final al título.
