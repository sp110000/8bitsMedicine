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
