# Aclaraciones del benchmark híbrido (Fase A.2) — medidas en la Fase A.3

**Fuentes de las cifras:**
- `scripts/fase_a3_aclaraciones.py` → `aclaraciones.json`;
- los JSON de la Fase A.2.

**Hardware:** **no hay GPU física.** OpenGL lo ejecuta `llvmpipe` (Mesa 25.2.8, LLVM 20, rasterizador por software en CPU, 4 núcleos).

| Pregunta | Respuesta |
|---|---|
| Resolución exacta | 128³ muestras en la caja `HEAD_BOX` ±1 u = [−22,5, −4,5, −10] … [4,5, 22,5, 10] u |
| Tamaño de vóxel | 0,2126 u = **53,7 µm** (lado mayor de la caja / 127) |
| Formato | Disco: `.npy` float16 (4 194 304 B) + JSON de procedencia (licencia, fuente, SHA-256). Render: textura 3D float32 de un canal |
| Interpolación | Trilineal por hardware (`GL_LINEAR`). Fuera de la caja: valor del borde + distancia a la caja (cota conservadora) |
| Error geométrico | Superficie B0 frente a la referencia 256³: media 13,2 µm, p95 18,8 µm, Hausdorff 58,1 µm (≈ 1 vóxel) |
| **Error de normales** (nuevo) | Ángulo entre los gradientes del volumen y de la referencia, 40 000 puntos: B0 media 1,58°, p95 3,98°, **máx. 24,8°**; B2 media 2,01°, p95 5,13°, máx. 50,2° (en los surcos esculpidos, donde se espera). Los máximos se concentran en pliegues finos, donde un vóxel de 54 µm no resuelve la curvatura: causa probable de la textura fina en primer plano |
| **Costura** (nuevo) | En los 3 325 puntos de superficie a menos de 1 vóxel de una cara de la caja: salto de distancia medio 4,7 µm (máx. 13,9 µm); salto de normal medio 1,47° (**máx. 11,6°**). El salto geométrico es pequeño |
| Origen de las estrías | **Hipótesis principal (sin confirmar):** se combinan (1) el pliegue de normal de hasta 11,6° en la arista dura de la caja (unión/intersección sin mezcla suave), que la cuantización a pocos niveles convierte en bandas, y (2) el cambio brusco de material en la cara de la caja (ver la fila siguiente). Para confirmarla: renderizar con mezcla suave en la costura y con material uniforme, y comparar |
| Pérdida de materiales regionales | El volumen solo codifica distancia, no material. Dentro de la caja todo es «piel»; fuera se conservan las regiones de v1.1. Solución propuesta: una segunda textura de etiquetas de material (enteros, filtro nearest), +2 MB a 128³ (e) |
| Memoria: ¿medida o teórica? | **8,4 MB = tamaño teórico de la textura** (128³ × 4 B), calculado por el renderer (`vol_bytes`) a partir de las dimensiones asignadas. **No se midió en hardware gráfico.** Con llvmpipe esa memoria es RAM del sistema |
| Resolución → memoria y rendimiento (medido, 270×480, ss1, media de 3) | A 0,161 s · n64 0,162 s (1 MB) · n128 0,162 s (8,4 MB) · **n192 0,169 s (28,3 MB, +5 %)**. La memoria crece con n³; el tiempo apenas cambia en esta escena |
| Preparación por volumen frente a proceso total | Por volumen: rejilla GPU 0,09-0,14 s + marching cubes 0,05 s + **malla → SDF 89-97 s** (domina, CPU). Proceso completo del prototipo (3 volúmenes + OBJ + fidelidad): unos 6-7 min. El render de las 30 láminas de comparación es aparte (unos 2,7 s × 30 ≈ 1,4 min) |
| Reproducibilidad | Re-horneado completo en un directorio limpio: **los 3 `.npy` y el OBJ son idénticos bit a bit** (mismo SHA-256) |

## Límites de interpretación
- Estos tiempos son de la **cabeza CS16** en una escena; **no se extrapolan** a escenas anatómicas o moleculares complejas. En escenas con muchos volúmenes, el coste de muestreo y la memoria crecerán, y no se ha medido.
- **La fidelidad se mide frente a la SDF v1.1, no frente a un embrión humano.** No es validación anatómica.
- La pequeña diferencia de tiempo entre A y B está dentro del ruido de un rasterizador por software. En una GPU real podría ser distinta; no se ha medido.
