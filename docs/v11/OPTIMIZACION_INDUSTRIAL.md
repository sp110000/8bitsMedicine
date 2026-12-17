# Optimización industrial del motor (T4 de Kaggle)

Medidas reales: kernel privado `bysp-banco-industrial`, versión 4 (2× Tesla T4, 4 vCPU), escena A3 orgánica,
240 fotogramas por configuración, Full HD de salida, de extremo a extremo (preparación → MP4 final con rótulos).
Sin contención ajena conocida; la CPU del contenedor es compartida por los procesos de rótulos.

## Cambios de motor
- Post-proceso completo en GPU (`post_gpu.py`): DOF de 4 niveles, bloom, gradación ACES, grano, Lanczos, compuesto de rótulos,
  RGB→YUV 4:2:0. Solo se descargan ~3 MB/fotograma (YUV) en vez de AOV flotantes.
- Codificación directa por tubería a ffmpeg (h264_nvenc si existe, si no libx264); segmentos de 48 fotogramas con
  bloqueo/latido para reanudar; ensamblado por `-c copy` (0,3–0,4 s).
- Multi-GPU: un proceso por T4 (`BYSP_EGL_DEVICE`), segmentos repartidos; rótulos en procesos CPU paralelos.
- Caché de shaders NVIDIA en disco: la compilación inicial (~139 s) se paga una vez por sesión, no por plano (2,8 s después).
- Corregido el interbloqueo de la v3 (rótulo ↔ profundidad) y compuesto con un fotograma de retardo.

## Resultados v4 (s/fotograma efectivo, extremo a extremo)
| Config | s/f | Proceso mediana | Util. GPU media | VRAM máx | T máx | Espera rótulos |
|---|---|---|---|---|---|---|
| G1-1.0 | 1,892 (≈1,32 sin JIT inicial) | 1,29 | 68 % | 822 MB | 78 °C | 1,4 s |
| G1-0.75 | 0,832 | 0,80 | 92 % | 717 MB | 80 °C | 1,4 s |
| G1-0.5 | 0,456 | 0,43 | 81 % | 637 MB | 80 °C | 5,7 s |
| G2-1.0 | 1,215 | 1,20 | 61 % | 1115 MB | 81 °C | ~105 s/GPU |
| G2-0.75 | 0,739 | 0,72 | 58 % | 1010 MB | 79 °C | ~65 s/GPU |
| G2-0.5 | **0,416** | 0,40 | 52 % | 900 MB | 80 °C | ~39 s/GPU |

Referencia v1 (ruta clásica CPU-post): 5,90 s/f. Mejora a 1.0: ×3,1 (×4,5 sin JIT).

Calidad frente a G1-1.0 (SSIM / tSSIM medias; mínimo tSSIM): 0.75 → 0,971 / 0,942 (0,83 en 1 GPU, 0,55 en 2);
0.5 → 0,962 / 0,899 (0,68 / 0,51). La ruta GPU equivale a la clásica (v1: SSIM 0,955, tSSIM 0,973).

## Lectura honesta
- Con 2 T4 el cuello de botella ya no es la GPU sino los **4 vCPU** que rasterizan rótulos (utilización GPU 52–61 %).
  Dos T4 ganan solo ×1,1–1,5. Siguiente paso: rasterizar rótulos una vez por rótulo (son casi estáticos) y
  componerlos con transformación en GPU, o pre-renderizarlos antes del plano.
- El mínimo de tSSIM más bajo en G2 aparece en los cortes de segmento entre GPUs (pendiente: solapar 1 fotograma).
- 0.5 degrada las fibras finas de A3 (tSSIM mín. 0,51–0,68): **no apto como estándar** para tejido fino; 0.75 es el
  compromiso aceptable; 1.0 sigue siendo el perfil Full HD nativo.
- El objetivo 0,40 s/f solo se roza a 0.5 (0,416); no se alcanza sin sacrificar calidad, así que no se declara alcanzado.

## Proyección de capacidad (30 GPU-h/semana; cuotas según fuentes no oficiales, sin verificar si T4×2 cuenta doble)
432 000 fotogramas (300 × 60 s × 24 fps), 80 % eficiencia:
- 0.75, 2 T4 (0,739 s/f): ≈ 111 h de sesión → ~3,7 semanas de cuota (si la sesión T4×2 cuenta como 1×).
- 1.0, 2 T4 (1,215 s/f): ≈ 182 h → ~6 semanas.
- Escena A3 es de las más caras; planos moleculares/orgánulos cuestan distinto: medir por plano antes de planificar.
Producción masiva sigue **bloqueada** hasta la aprobación del estándar visual definitivo.

---

# v5 (kernel privado, versión 5; 2× T4; A3; 240 fotogramas; extremo a extremo)

## Cambios
1. **Rótulos en GPU** (`studio/render/rotulos_gpu.py`): cada texto se rasteriza una vez como sprite (texto + halo +
   placa) y se cachea en la GPU; por fotograma solo se calcula la geometría y la oclusión (ventana 5×5 de profundidad
   leída de la GPU). Sin procesos CPU de rótulos ni ficheros de profundidad. Ruta v4 conservada con `BYSP_ROTULOS_CPU=1`.
2. **Continuidad entre GPU**: causa encontrada: el pre-paso del ray-march (`prepass`) heredaba el viewport del estado
   GL previo, así que el primer fotograma de cada proceso salía distinto (diferencia media 10,4 niveles en el fotograma 48
   de la v4, el primero renderizado por la segunda T4). Corregido fijando el viewport. Resultado v5: G1-0.75 y G2-0.75
   son **idénticos bit a bit** en los 240 fotogramas (antes tSSIM mín. 0,55 en G2).
3. **Perfiles** (`studio/render/perfiles.py`, `--perfil`): `produccion` = 0,75 (provisional), `maxima` = 1,0.
4. **Desenfoque**: radio máximo de CoC 1/56 del ancho (antes 1/40), configurable por plano con `lens.coc_max`.
5. **Legibilidad**: cuerpo 2,8 % del ancho (antes 2,4 %), placa oscura translúcida, halo, línea guía ≥ 2 px con contorno.
6. **Escala adaptativa por detalle fino** (`scripts/escala_adaptativa.py`): además del SSIM, correlación de la banda de
   2–6 px (sin grano) frente al nativo. Calibrada con A3 (fotograma 40, CPU de este contenedor): 0,5 → 0,81 (pérdida de
   fibras que el director observó), 0,75 → 0,93, 0,85 → 0,95. Umbral 0,90; piso = perfil de producción 0,75.
   B1 (bicapa) 0,75 → 0,99; O1 (mitocondria) 0,75 → 0,98. Los tres planos quedan en 0,75; un plano que no pase sube a 0,85/1,0.

## Resultados v5
| Config | s/f efectivo | Proceso mediana | Util. GPU | VRAM máx | T máx | Espera rótulos |
|---|---|---|---|---|---|---|
| G1-1.0 | 1,749 (incluye 134 s de compilación inicial) | 1,21 | 68 % | 826 MB | 81 °C | 0 |
| G1-0.75 | 0,752 | 0,75 | 94 % | 721 MB | 81 °C | 0 |
| G1-0.5 | 0,395 | 0,38 | 88 % | 641 MB | 81 °C | 0 |
| G2-1.0 | **0,725** | 1,17 | 96 % | 1119 MB | 81 °C | 0 |
| G2-0.75 | **0,452** | 0,72 | 93 % | 1014 MB | 80 °C | 0 |
| G2-0.5 | 0,242 | 0,37 | 86 % | 934 MB | 80 °C | 0 |

Escalado 1 → 2 T4: ×1,66 a 0,75, ×1,63 a 0,5 y ×2,4 a 1,0 (G1-1.0 absorbe la compilación inicial; sin ella ≈ ×1,7).
v4 → v5 a 0,75 con 2 T4: 0,739 → 0,452 s/f (−39 %).

Calidad frente a G1-1.0 (SSIM media/mín; tSSIM media/mín; parpadeo): 0,75 → 0,976/0,944; 0,960/0,926; 1,006.
0,5 → 0,970/0,929; 0,941/0,894; 1,023. (La referencia y las candidatas usan ya el nuevo límite de desenfoque.)

## Cuota de Kaggle (comprobado en la documentación oficial, 17-12-2026)
- kaggle.com/docs/efficient-gpu-usage: «The quota resets weekly and is 30 hours or sometimes higher depending on demand
  and resources». kaggle.com/docs/notebooks: «12 hours execution time for CPU and GPU notebook sessions».
- La documentación **no dice** si «GPU T4 x2» consume a doble ritmo; no hay fuente oficial. Comprobación empírica
  propuesta: anotar el contador de «Quotas» de la cuenta antes y después de una ejecución T4×2 de duración conocida.
- Hasta confirmarlo, la proyección se da en los dos supuestos.

## Proyección (432 000 fotogramas = 300 × 60 s × 24 fps; A3, de los planos más caros; eficiencia 80 %)
| Perfil | s/f (2 T4) | Horas de sesión | Si T4×2 = 1 h/h (30 h/sem) | Si T4×2 = 2 h/h |
|---|---|---|---|---|
| Producción 0,75 | 0,452 | 67,8 h | ≈ 2,3 semanas | ≈ 4,5 semanas |
| Máxima 1,0 | 0,725 | 108,8 h | ≈ 3,6 semanas | ≈ 7,3 semanas |
El objetivo de 0,40 s/f se alcanza solo a 0,5 (0,242), que la métrica de detalle rechaza para A3: **no se declara
alcanzado con calidad**. A 0,75 faltan ~12 %. Los planos menos densos fueron 6× (B1) y 50× (O1) más baratos que A3 en una medida de CPU de un fotograma (orientativa), así que
un episodio real costará menos que esta cota; hay que medir por plano.
