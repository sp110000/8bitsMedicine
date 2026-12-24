# Informe de la Fase A.1: limitaciones anatómicas y técnicas, pruebas y rendimiento

Fecha: 2026-12-11.
- Rama: `ccr-2fb3f87a-pvsg8a-fase-a`, **sin fusión**. La v1.0 se conserva (etiqueta git `fase-a-v1.0` y entidad `embryo_cs16_v1_0`).
- **Ninguna validación anatómica ni cinematográfica se da por hecha.** Corresponden al director médico y al director artístico.

## 1. Pruebas de regresión
- **108 superadas** (95 originales con imágenes doradas idénticas, 8 de la Fase A y 5 nuevas de la Fase A.1), en 134 s.
- Pruebas nuevas (`tests/test_fase_a1.py`):
  - la v1.0 se conserva;
  - la v1.1 es la entidad por defecto, está calibrada a 10 mm, tiene todas sus anclas y ≤ 600 nodos;
  - el corazón no queda expuesto: está fuera de `nest` y la ventana solo existe si se pide;
  - el look `atlas` no cambia;
  - los rótulos v2 no se solapan, quedan dentro del encuadre y su línea nace en el ancla;
  - la C-1 compila;
  - la evidencia por estado rechaza «1A» para la migración.

## 2. Benchmark (540×960, 24 fps, 6 fotogramas, 4 CPU, llvmpipe)

| Toma | Vista previa (ss=1) | Cinematográfica (ss=2) |
|---|---|---|
| CS16 v1.0, lateral (referencia) | 0,31 s/fot. | 1,25 s/fot. |
| CS16 v1.1, lateral, neutro | 0,46 | 1,90 |
| CS16 v1.1, lateral, Atlas v2 | 0,48 | 1,98 |
| CS16 v1.1, ventana cardíaca (2 pasadas translúcidas) | 0,93 | 3,70 |

- La v1.1 cuesta ≈1,5 veces la v1.0 por la mayor complejidad geométrica.
- La ventana cuesta ≈2 veces más que la vista exterior.
- Para 10 s a 24 fps y ss=2: ≈7,6 min la vista exterior y ≈15 min la ventana. No se han elevado límites del motor.

## 3. Limitaciones anatómicas (abiertas)

**Cabeza**
1. Las prominencias encefálicas y las flexuras siguen la morfología clásica, pero **no se verificaron en texto literal** en esta fase (ver REFERENCIAS §3). Requieren validación con atlas.
2. El surco nasolagrimal no está modelado. Los rebordes nasales medial y lateral son aproximados.
3. Montículos auriculares: hay 6, en disposición 3 + 3. El número y la disposición proceden solo de un resumen ⚑. A la resolución de la hoja se leen como pequeñas cuentas.
4. Ojo:
   - la copa pigmentada es un disco con cristalino oscuro;
   - la fisura coroidea es una muesca ventral ⚑;
   - no hay párpados (correcto para el CS16).

**Cuerpo y miembros**

5. Las prominencias cardíaca y hepática están bien separadas de la cara, pero la hepática es moderada ⚑.
6. Los miembros son esbozos aplanados con placa, sin segmentos (correcto para el CS16). La implantación y la orientación son aproximadas.
7. La vista dorsal es lisa (sin somitas en superficie), con un relieve medio del tubo neural muy tenue.
8. No hay hernia fisiológica (no verificada) ni detalle vascular superficial.

**Corte**

9. Topografía dorsoventral: tubo neural → notocorda → aorta dorsal (tramo fusionado) → mesenterio dorsal → intestino. Mesonefros laterales y crestas gonadales ventromediales a ellos; celoma lateral al intestino.
   - El nivel es coherente con el tronco medio del CS16, entre los esbozos de los miembros.
   - Las proporciones son esquemáticas ⚑ y la cresta gonadal es pequeña.
   - Cada línea de rótulo termina en un punto de anclaje situado en la estructura.

**C-1**

10. Diferencias entre estados:
    - **reposo**: esférica, con núcleo grande y redondo;
    - **migración**: polarizada, con el frente ancho y un pseudópodo, el urópodo en la cola, filopodios y el núcleo desplazado hacia atrás.
11. **Limitación técnica:** el motor tiene una sola capa translúcida. Se ve el citoplasma o el interior, nunca ambos mezclados. Por eso:
    - el núcleo se lee por luz y no por color;
    - los nucléolos están modelados pero **no se ven** a través del citoplasma;
    - el plano del tejido de fondo deja una línea recta visible a través de la célula.
    - Con 0,62 de translucidez la célula se convertía en un anillo (se probó y se descartó). Ver la evaluación del motor (§2, volúmenes y capas).

## 4. Limitaciones técnicas
- Las primitivas SDF analíticas imponen un techo de fidelidad en la cara y en los miembros: ver `EVALUACION_MOTOR.md`.
- Ventana cardíaca:
  - el borde de la pared translúcida muestra un recorte duro («media luna» pálida en el límite de la prominencia);
  - la pared no acompaña al latido.
- El look `atlas_v2` y la difusión ordenada son una **propuesta** de dirección artística. El look `atlas` aprobado conceptualmente no se ha modificado.
