# Transparencia multicapa: intervención mínima y prueba de concepto (propuesta, NO implementada)

## 1. Situación medida
- `renderer.py` admite **una** superficie translúcida por rayo (`SEE_THROUGH`). La decisión de material es binaria por umbral de alfa.
- En la Fase A.1, la C-1 translúcida a 0,62 se leía como un anillo. Hubo que volver a 0,5.
- Con una sola capa **no** se pueden ver a la vez la membrana, el citoplasma, la envoltura nuclear, el núcleo y el nucléolo.

## 2. Alternativas comparadas

| Alternativa | Qué resuelve | Coste de implementación (e) | Coste de render (e) | Riesgo |
|---|---|---|---|---|
| a) **Acumulación de K capas en el bucle del trazador** (front-to-back, alfa por material, continuar el rayo tras cada capa translúcida) | Las 5 capas, en orden exacto | 3-5 días | ×(1 + 0,3-0,5·K) solo en los píxeles con capas | Banda o ruido en la cuantización a píxel: requiere componer **antes** de `pixelize` |
| b) **Composición por pasadas** (renderizar cada compartimento por separado y componer en 2D) | Control artístico total | 2-3 días | ×N pasadas en toda la imagen | Sin oclusión correcta entre capas |
| c) **Cortes pedagógicos** (plano de corte por material o grupo; «ventana») | Lectura clara sin transparencia | 1-2 días (el corte global ya existe: `cut`) | ≈ ×1 | No muestra el volumen completo |
| d) OIT ponderada | — | — | — | No aplica: no rasterizamos |

## 3. Intervención mínima recomendada: (a) con K = 3 + (c) como recurso narrativo
- **Membrana plasmática:** capa 1, alfa bajo, con contorno de silueta (ya existe la detección de contornos).
- **Citoplasma:** no es una superficie. Se representa con un tinte por distancia recorrida dentro de la célula (absorción simple, ya calculable con la SDF negativa).
- **Envoltura nuclear:** capa 2, alfa medio.
- **Núcleo:** tinte interior. **Nucléolo:** opaco (capa terminal).
- **Cortes por material** para planos de detalle, cuando la transparencia confunda.

## 4. Prueba de concepto (pequeña)
- **Escena:** una C-1 aislada (`pgc_c1`), 540×960, 3 cámaras, looks neutro y Atlas v2.
- **Variantes:**
  1. actual (1 capa);
  2. K = 2;
  3. K = 3 + absorción;
  4. corte por material.
- **Presupuesto computacional:** C-1 aislada hoy < 1 s/fotograma (A.1). Límite aceptable ≤ 2× en los planos con capas. Las imágenes doradas con K = 1 deben quedar **idénticas a nivel de bits**.
- **Criterios de aceptación:**
  1. Las 5 estructuras se distinguen en una lámina sin rótulos (evalúa la dirección).
  2. Ninguna regresión en los tests ni en las imágenes doradas.
  3. Coste medido dentro del límite.
  4. Sin bandas nuevas tras `pixelize`.
- **Estimación:** 3-5 días de ingeniería. **No implementado** (requiere autorización).
