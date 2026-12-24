# Propuesta concreta para terminar EP06 en 3D (Capítulo 01 · Embriología)

Estado: **propuesta**. El estándar de publicación no está aprobado; EP07+ siguen bloqueados. La narración canónica
V4.1.1 (`plans/ep06/ep06_narracion.json`, 293 palabras, ≈ 2:40) **no se modifica**: los planos se ajustan a ella.

## Plano a plano (guion V5 → mundo 3D → capacidad disponible)
| Escena | Visual del guion | Mundo / capacidad | Estado | Escala interna propuesta |
|---|---|---|---|---|
| E1 | Embrión 3D de 3 a 6 semanas, órbita | `cine3d_compose` (embrión CS16, banco EP06-A) | existe; falta pase de paleta v3 | 0,5 (órbita, DOF) |
| E2 | Saco vitelino, CGP cerca del alantoides | `cine3d_compose` + células como instancias | por construir (geometría del alantoides) | 0,5 |
| E3 | Plegamiento craneocaudal y lateral; intestino primitivo | morfing SDF entre estados del embrión | por construir (el más costoso en ingeniería) | 0,5 |
| E4 | Corte transversal ~T10: intestino, mesenterio dorsal, aorta, mesonefros, crestas | `trunk_cross_section` (EP06-B; S_corte_45/55) | existe; contraste de rótulos pendiente | 0,67 (rótulos sobre detalle) |
| E5 | Distribución observada a 4,5 y 5,5 semanas | `trunk_cross_section` con dos estados | existe (S_corte_45, S_corte_55) | 0,67 |
| E6 | Ruta completa como línea de luz | `trunk_cross_section` + S_corte_ruta | existe | 0,5 |
| E7 | Línea media resaltada | igual que E6, otro encuadre | existe | 0,5 |
| E8 | Acercamiento a una célula en el epitelio intestinal | `hindgut_tissue_v2` (escena orgánica A3) + transición multiescala | A3 en render; transición TR-1/TR-2 existe | 0,5; póster 1,0 |

Material conservado: los planos 2D de `scripts/ep06_escenas.py` quedan como `experimental_2d` (no se borran).

## Presupuesto de render (estimación a partir de medidas reales, CPU de este contenedor)
- Duración ≈ 160 s × 24 fps ≈ 3 840 fotogramas.
- A escala 0,5: escena tisular A3 ≈ 5,9 s/fotograma (medido con contención) → si todos los planos costaran lo mismo,
  ≈ 6,3 h de CPU. Los planos de embrión y corte son más baratos (v1 T3D-A: 11,4 s a resolución NATIVA).
- Nativo Full HD en todo: ≈ 24 s/fotograma (A2) → ≈ 25 h de CPU; reservado para pósteres y planos clave.
- Con GPU gratuita (Kaggle/Colab) las cifras se medirán con `gpu_bench.py`; ninguna se da por supuesta.
- Sin coste: contenedor actual + cuota gratuita de GPU; la cola (`gpu_cola.py`) reanuda entre sesiones.

## Orden de trabajo propuesto (≈ 4 iteraciones)
1. Aprobación del director de A3 (paleta v3, fibras, microvellos) como **referencia de look** del capítulo.
2. E4–E7 (corte transversal) con paleta v3 y rótulos legibles: reutiliza lo existente, alto valor pedagógico.
3. E1 y E8 (embrión y acercamiento a la CGP) con la transición multiescala.
4. E2–E3 (saco vitelino, alantoides, plegamiento): ingeniería nueva; si se retrasa, el resto del episodio no espera.
5. Montaje con voz A en caché, rótulos por idioma (capa 2D solo para texto) y QA científica; entrega privada.

## Riesgos
- E3 (plegamiento) necesita animación de forma con fundamento (Carnegie CS10–CS13): mayor riesgo de plazo.
- Contraste de rótulos en E4 (defecto conocido de EP06-B).
- Tiempo de CPU si no hay GPU: aceptable a escala 0,5 (≈ 1 día de máquina repartido en sesiones).

# Evaluación del MacBookPro9,2 como nodo futuro (sin integración todavía)
Equipo: MacBook Pro 13" (mediados de 2012), Intel Core i5 de 2 núcleos/4 hilos (Ivy Bridge), Intel HD Graphics 4000,
16 GB de RAM, disco duro de 500 GB.
- **Render del motor: no recomendado.** El sombreador es GLSL 3.30 (compatible en principio con el OpenGL 4.1 de macOS),
  pero la HD 4000 es varias veces más lenta que la CPU de este contenedor en sombreadores SDF largos, macOS usa CGL en
  lugar de EGL (hay que adaptar la creación del contexto) y su macOS oficial más reciente está sin soporte.
- **Sí útil como nodo auxiliar:** almacenamiento local de entregables (no en el repositorio), edición y revisión de
  montajes, grabación/escucha de audio, cola ligera (SQLite) y copias de seguridad. Mejora barata pero no necesaria:
  cambiar el disco duro por SSD; no se propone ningún gasto.
- Restricción vigente: el director no quiere ejecutar programas en su ordenador personal; esto es solo evaluación.

# Estación NVIDIA RTX futura
El motor no usa CUDA ni nada propietario: GLSL 3.30 por EGL. Una RTX (p. ej. 5090) ejecutaría lo mismo que la T4
de Kaggle/Colab, con la misma verificación (`exigir_gpu`) y la misma cola. El proyecto no depende de esa compra.
