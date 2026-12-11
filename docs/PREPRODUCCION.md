# Protocolo obligatorio de preproducción y aprobación — 8bitsMedicine Studios
Vigente desde 2026-12-11. Obligatorio para todas las asignaturas, cualquier IA o entorno.
Ninguna producción completa sin aprobación explícita del director. Avanzar de fase solo con aprobación escrita.

| Fase | Entregables | Puerta |
|---|---|---|
| 1 Investigación y plan académico | Investigación, bibliografía realmente consultada (texto completo / resumen / identificada / no consultada), matriz de evidencia, controversias, temario, objetivos, prerrequisitos, división en microclases (≤3 min) con justificación, duraciones individual y acumulada | Aprobación académica |
| 2 Guiones completos | Por microclase: id y título, objetivo, narración palabra por palabra, terminología, rótulos, referencias por afirmación, duración, conexión con anterior/siguiente | Aprobación de guiones |
| 3 Identidad sonora | Investigación de motores, licencias, muestras; voz aprobada = identidad permanente (8BM Voice V1) | Aprobación sonora |
| 4 Preproducción cinematográfica | Storyboard plano a plano (duración, narración exacta, escenario, estructuras, escala, movimientos, cámara, luz, materiales, rótulos, transiciones, justificación, recursos reutilizados/nuevos) + renders de prueba de bajo coste | Aprobación visual |
| 5 Animatic | Baja resolución con narración definitiva: ritmo, sincronía, subtítulos, rótulos, marca, duración real | Aprobación del animatic |
| 6 Producción definitiva | Render de máxima calidad; sin cambios unilaterales. Cambio sustancial = detener y consultar | — |
| 7 Control de calidad y entrega | Auditoría científica, anatómica, histológica, molecular, pedagógica, cinematográfica, sonora, técnica y bibliográfica; revisión de truncamientos; conservación de másteres, recursos y cachés; SHA-256; persistencia en Drive | Autorización final de publicación |

## Registro de aprobaciones
| Fecha | Capítulo/Microclase | Fase | Versión | Estado |
|---|---|---|---|---|
| 2026-12-11 | Cap. 01 (CGP) | 1 | PROPUESTA_CAPITULO01.md (2744690) | Entregada, pendiente |
| 2026-12-11 | Voz | 3 | Muestras A/B/C kokoro-piper | Rechazado el marco; se reabre casting ampliado |
| 2026-12-11 | Cap. 01 V2 | 1 | PROPUESTA_CAPITULO01_V2.md | Entregada, pendiente |
| 2026-12-11 | 8BM Voice V1 | 3 | casting_v1 (A-F, B2, R) | Entregado, pendiente de selección |
| 2026-12-11 | 8BM Voice V1 | 3 | Ronda final A/E/F (2 min) | Entregada, pendiente de escucha |
| 2026-12-11 | Cap. 01 V3 | 1 | PROPUESTA_CAPITULO01_V3.md | Aceptada provisionalmente como base; pendiente |
| — | EP01 v002 | — | Producción previa al protocolo | Pendiente de aprobación médica y audiovisual; reutilizable como MC00 |

### 2026-12-11 · Fase 2 (guiones) — entregado para revisión
- Auditoría científica adicional: `docs/capitulo01/AUDITORIA_CIENTIFICA_V1.md` (9 puntos; corrige TFAP2C, clasificación tipo I/II/GCNIS, cronología posfecundación, origen humano abierto, CXCR4 H-iv, expresión ≠ pluripotencia).
- Guiones V1 MC00–MC15 (agrupados en 4 bloques; denominación retirada el 2026-12-11): `docs/capitulo01/guiones/` (fuente única `guiones_v1.py`). 4442 palabras ≈ 37:20 con voz A.
- Estado: BORRADOR. Pronunciaciones no aprobadas. Sin render, sin integración Studio. **Espera aprobación del director.**

### 2026-12-11 · Revisión editorial del director → Guion documental continuo V2
- Nueva filosofía: documental continuo en episodios verticales; se elimina el concepto «Mundos»; títulos `Células germinales primordiales (NN/15) — …`. Norma general en `docs/BIBLIA_DOCUMENTAL_8BM.md`.
- Entregados para revisión: `docs/capitulo01/guiones_v2/` (maestro + 16 episodios), `MATRIZ_CONTINUIDAD_CAP01.md`, `PROPUESTA_IDENTIDAD_CAP01.md`, `PROPUESTA_ENSAMBLAJE_DOCUMENTAL.md`, `BANCO_PREGUNTAS_CAP01.md`, `CAMBIOS_V1_V2.md`. V1 intacta.
- Estado: BORRADOR, no aprobado. Sin render, sin integración de Qwen3-TTS, sin cambios de motor, sin capítulo 02.

## Fase · Auditoría bibliográfica y curricular del Capítulo 01 (2026-12-11)
Estado: **entregada, pendiente de aprobación del director médico y científico.** Guion V3 en `docs/capitulo01/guiones_v3/`.

## Fase · Revisión científica focalizada del Capítulo 01 → V4 (2026-12-11)
Estado: **V4 entregada como candidata a aprobación definitiva**, en `docs/capitulo01/guiones_v4/`. Siguiente fase tras la aprobación: dirección artística, diseño anatómico, storyboard y planificación cinematográfica.

## Fase · Dirección artística y cinematográfica del Capítulo 01 (iniciada 2026-12-11)
Estado: **planificación entregada para revisión; no aprobada**. Requisito previo cumplido: V4.1 entregada. Pendiente de la escucha del director: la muestra de pronunciación V4.

## 2026-12-11 · Dictamen V4.1 y autorización limitada de desarrollo (Fase A)

**Aprobado conceptualmente por el director:**
- identidad «Un atlas que respira»;
- estructura de 16 episodios;
- paleta;
- inventario;
- continuidad narrativa.

**Pendiente de validación:** modelos anatómicos, storyboard y dirección sonora.

**Entregado (documentos):**
- guion V4.1.1 (cierre científico IHC: Nonaka 2009 y Fichtner 2025/2026; consistencia de EP09/EP10/EP14);
- duraciones con la cortinilla incluida, más la nota de fps;
- Biblia v1.1;
- storyboard EP00 v1.1;
- ficha CS16;
- dirección sonora v1.1 con las alternativas A/B/C;
- plan técnico de la Fase A.

**En curso:** Fase A en la rama aislada `ccr-2fb3f87a-pvsg8a-fase-a`, sin fusión.
