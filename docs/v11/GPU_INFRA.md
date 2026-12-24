# Infraestructura GPU del motor 3D (gratuita hoy, RTX mañana)

Objetivo: el mismo motor (GLSL sobre OpenGL 4.x/EGL, sin CUDA ni dependencias propietarias) corre igual en el
contenedor CPU (Mesa llvmpipe), en GPU gratuitas en la nube (Kaggle, Colab; NVIDIA T4/P100) y en una futura estación
NVIDIA RTX propia. **El proyecto no depende de ninguna compra:** la RTX solo acortaría tiempos.

## Piezas
| Pieza | Archivo | Qué hace |
|---|---|---|
| Verificación de hardware | `studio/render/gpuinfo.py` | Lee GL_RENDERER/VENDOR del contexto EGL que usa el motor. `exigir_gpu()` aborta si es llvmpipe/softpipe/swrast o no es NVIDIA: nunca se mide software creyendo medir GPU. |
| Telemetría | `gpuinfo.Muestreador` | Hilo que lee `nvidia-smi` cada 1 s: utilización, VRAM usada/total, potencia, temperatura, reloj SM → media/p95/máx por medida. |
| Banco reproducible | `scripts/gpu_bench.py` | Mismas specs, resolución y parámetros científicos que en CPU (A2 f0/96/144/191, A v1 f96, TR-2 f40). Tiempo de contexto, de inicialización (compilación JIT) y por fotograma; prueba **sostenida** de 48 fotogramas consecutivos a escala 1,0 y 0,5; calidad temporal de 0,5 frente a 1,0. |
| Cola persistente | `scripts/gpu_cola.py` | Trabajos en `cola.json` (escritura atómica, cerrojo), arrendamientos de 15 min con latido por fotograma, presupuesto de tiempo que para entre fotogramas, reanudación automática (los fotogramas escritos se saltan). |
| Recuperación | `studio/render/shot.py` | Cada PNG se escribe en temporal + `os.replace` (nunca hay fotogramas a medias); al relanzar solo se renderizan los que faltan. |
| Escala por plano | `scripts/escala_adaptativa.py` | Para cada plano mide la escala interna más baja con SSIM ≥ umbral frente al nativo en sus fotogramas clave. Propone; no reescribe specs. |
| Calidad temporal | `studio/render/calidad_temporal.py` | SSIM por fotograma + tSSIM de la derivada temporal + índice de parpadeo + error temporal. |
| Cuadernos | `notebooks/motor3d_gpu_kaggle.ipynb`, `notebooks/motor3d_gpu_benchmark_colab.ipynb` | Clonan la rama, verifican GPU, ejecutan banco y cola; resultados en `/kaggle/working` (salida conservada) o descarga. |

## Cuotas y condiciones (respetadas por diseño)
- Una cuenta, una sesión; sin rotar cuentas ni eludir límites. Solo la cuota gratuita incluida; nada de planes de pago.
- Kaggle: sesiones con límite de horas y cuota semanal de GPU (consultar el panel de la cuenta: los valores cambian).
  `--budget-min` (600 por defecto) deja margen bajo el límite de sesión; lo hecho queda en `/kaggle/working`.
- Colab gratuito: duración y disponibilidad variables, desconexión por inactividad. La cola tolera cortes: se relanza
  la celda y continúa. Para persistir entre sesiones se puede usar `--root` en el Drive montado por el propio usuario.
- Cuadernos privados; el repositorio clonado es público (código), los entregables no se publican.

## Medidas en este contenedor (CPU, 4 núcleos, llvmpipe) — reales
| Prueba | Resultado | Condiciones |
|---|---|---|
| Verificación | `GL_RENDERER = llvmpipe (LLVM 20.1.2)` → `exigir_gpu` aborta como debe | — |
| Cola: interrupción + reanudación | presupuesto 5 s → 2/6 fotogramas, estado «pendiente»; relanzada → 6/6, «hecho» | MOL-P-orgánico |
| A2 secuencia f96–119, escala 0,5 frente a nativo 1,0 | SSIM/fotograma 0,954 (mín 0,9525); **tSSIM 0,952** (mín 0,946); **parpadeo 0,999**; error temporal 2,24/255 | 24 fotogramas consecutivos |
| A2 escala 0,5, s/fotograma | mediana 9,04 s | **contención**: render A3 y vista previa en paralelo (carga ≈ 4) |
| A2 nativo 1080×1920 (iteración 2) | mediana 24,02 s | contención T1 + un reinicio |

Conclusión de calidad temporal: la escala 0,5 no añade parpadeo (0,999 ≈ 1) y conserva la dinámica (tSSIM 0,95). El
nativo Full HD sigue disponible (`internal_scale` 1,0 o ausente) como opción de máxima calidad.

## Resolución adaptativa por plano (no por episodio)
`internal_scale` vive en cada spec de plano. Política propuesta (a validar con `escala_adaptativa.py`, umbral 0,95):
- planos generales con DOF fuerte o medio volumétrico → 0,5;
- planos medios con fibras finas o rótulos sobre detalle → 0,67–0,75;
- primeros planos del mecanismo clave y fotogramas fijos de póster → 1,0 nativo.

## Medidas reales en GPU NVIDIA (Kaggle, 17-12-2026, cuenta gratuita del director)
Entorno: 2× Tesla T4 (15 360 MiB, controlador 580.178.04), `GL_RENDERER = Tesla T4/PCIe/SSE2`, `GL_VENDOR = NVIDIA
Corporation` → **GLSL corre en la GPU real** (verificación superada tras `preparar_egl_nvidia`). Se usó 1 de las 2 T4.

| Prueba (mismas specs y parámetros que en CPU) | T4 | CPU contenedor (llvmpipe) | Aceleración |
|---|---|---|---|
| A2 f144, 1080×1920, solo sombreador | 1,31 s | 23,56 s | ≈ 18× |
| A2 f0 / f96 / f191 | 1,10 / 1,24 / 1,00 s | — | — |
| A v1 f96, 1080×1920 | 0,54 s | 13,2 s | ≈ 24× |
| TR-2 f40, 720×1280 | 0,77 s | 4,38 s (mediana del plano) | ≈ 6× |
| Sostenido A2, 48 fotogramas, escala 1,0 (plano completo: post, PNG, AOV) | **4,14 s/f** (últimos 10: 4,22) | 24,02 s/f | ≈ 5,8× |
| Sostenido A2, 48 fotogramas, escala 0,5 | **1,60 s/f** (últimos 10: 1,62) | 7,02 s/f (A3, con contención) | ≈ 4,4× |
| Calidad temporal 0,5 vs 1,0 (48 fotogramas) | SSIM 0,954 · tSSIM 0,953 · parpadeo 0,999 | igual que en CPU | — |

- Inicialización: el primer contexto + compilación del sombreador tardó 133,8 s (JIT del controlador, una vez por
  sesión); los siguientes planos 5–11 s.
- VRAM: máx. 1,8 GB de 15 GB → caben varios planos o procesos a la vez.
- Temperatura sostenida hasta 79 °C, reloj SM 1 590 MHz estable: sin estrangulamiento observado en 48 fotogramas.
- **Cuello de botella nuevo:** en el render sostenido la GPU está ocupada solo ≈ 33 % de media. El sombreador cuesta
  ≈ 1,2 s a escala 1,0, pero el fotograma completo 4,1 s: ≈ 3 s son CPU (lectura de AOV, DOF/post en numpy, Lanczos,
  PNG y auxiliares de oclusión). Siguiente optimización: post/DOF en GPU y escritura asíncrona de PNG; además, la
  segunda T4 está ociosa (2 procesos en paralelo con la cola).
- Proyección EP06 (≈ 3 840 fotogramas): a 1,0 nativo ≈ 4,4 h de T4; a 0,5 ≈ 1,7 h → cabe en una sesión gratuita.

## Siguiente en GPU
Ejecutar `motor3d_gpu_kaggle.ipynb` cuando el director guarde la credencial: devolverá `gpu_bench.json` con
GL_RENDERER NVIDIA, VRAM, utilización, compilación, s/fotograma por plano y sostenido. Ninguna cifra GPU se publica
en documentos hasta tener esa ejecución real.
