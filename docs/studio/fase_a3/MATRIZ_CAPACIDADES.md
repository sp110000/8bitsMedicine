# Matriz ejecutiva de capacidades — Fase A.3

**Estados:**
- **D** = demostrada (código, test y render);
- **P** = parcial;
- **N** = no implementada.

**Otras columnas:**
- **Cap.01** = necesaria para terminar el capítulo 01 (Embriología);
- **Coste comp.** = coste de render: medido (m) o estimado (e).

| # | Capacidad | Código existente | Estado | Depende de | Complejidad | Coste comp. | Prioridad | Episodios | Criterio de aceptación |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Embrión maestro CS16 | `masters/embryo_cs16.py` v1.1 | P (falta validación anatómica) | fuentes, vía A o C | media | 1,9 s/fotograma ss2 (m, A.1) | **Cap.01 · crítica** | EP00-EP0x | El director valida la lámina neutra y Atlas v2 |
| 2 | C-1 (CGP en reposo y en migración) | `sdf.KINDS pgc_c1`, `celula_c1` | P | — | baja | (m, A.1) | **Cap.01 · crítica** | EP00 | El director valida |
| 3 | Evidencia por componentes | `evidence.py` v1.1 | D (latido) | — | baja | 0 | **Cap.01 · alta** | todos | Todos los mecanismos del cap.01 declarados por componentes |
| 4 | Rótulos v2 sin colisiones | `director.layout_labels` | D | — | — | ~0 | Cap.01 | todos | — |
| 5 | Looks neutro y Atlas v2 | `looks.py` | D | — | — | (m) | Cap.01 | todos | Aprobación artística |
| 6 | Latido | `mechanisms.latido` | D | 3 | — | ventana 3,7 s (m) | Cap.01 | EP00 | — |
| 7 | Canal híbrido malla ↔ SDF | `volumes.py`, prim `volume` | D (prototipo) | — | media | +0 % render, 8 MB de textura (m) | Cap.01 **solo si** se adopta la malla de la vía A | EP00 | A/B validado por el director |
| 8 | Transparencia de 2-3 capas | `SEE_THROUGH` (1 capa) | N | — | media | ×1,3-1,6 (e) | **Cap.01 · alta** (C-1: núcleo y membrana) | EP00-02, Inmuno | Ver TRANSPARENCIA_POC |
| 9 | Animación 8-12 s y vídeo final | `director.render_plan` (ffmpeg) | D (con historia previa de producción) | 1, 2 | — | ~2-4 s/fotograma (m) → 300 fotogramas ≈ 10-20 min en CPU (e) | Cap.01 | prueba | Aprobación |
| 10 | Voz oficial | existe un pipeline de TTS previo; no integrado en esta rama | P | decisión del director | baja | — | Cap.01 (después de la prueba) | todos | — |
| 11 | Enlaces de escala con rótulo | `transition_in` (2D) | P | — | baja | ~0 | Cap.01 · media | EP00 (embrión → célula) | Rótulo obligatorio validado |
| 12 | Modelo de estados declarativo | dentro de cada mecanismo | N | 3 | media | 0 | Cap.01 · media (BMP/SMAD) | EP01+ | Los casos A y B expresables sin código nuevo por caso |
| 13 | Expresión por capas | — | N (diseño) | 3, 12 | baja-media | 0 | Cap.01 · media | EP01+ | Validador de coherencia |
| 14 | Gramática molecular (unión, fosforilación, translocación) | `union_scf_kit` | P | 12 | media | instancias ≤160 (m) | Cap.01 · media | EP01+ | Lámina legible sin color |
| 15 | Forma celular paramétrica única | `pgc`, `pgc_c1`, `mesen` (separadas) | P | 12 | media | — | Futuro | Inmuno | Reproduce las imágenes doradas |
| 16 | Más de 160 instancias | `MAXI=160` | N | — | baja-media | lineal en instancias (e) | Futuro | Inmuno | 1000 instancias a menos de 2× el coste |
| 17 | Estructuras PDB/AF | canal `volumes` | N | 7 | baja | 8 MB/volumen (m) | Futuro | — | Metadatos completos |
| 18 | Árboles vasculares procedurales | `chain` | P | — | media | nodos ≤600 | Futuro / cap.01 opcional | — | — |
| 19 | Glifos genómicos (metilación) | — | N | 14 | media | — | Cap.01 tardío (impronta) | EP0x | — |
| 20 | Inmunología (matriz) | — | N | 12-16 | alta | — | **No ahora** | Inmuno | — |

**Infraestructura mínima del capítulo 01 (orden):** 1 → 2 → 8 → 9 → 3 → 11 → 10. Las filas 12-14 entran cuando un episodio con BMP/SMAD o CXCL12 lo exija.

## Separación identidad / geometría / comportamiento (evaluación sobre el código actual)

| Concepto | Dónde vive hoy | Acoplamiento actual | Cómo separarlo sin migrar el motor |
|---|---|---|---|
| 1. Identidad biológica | Implícita en el nombre de la entidad o del tipo (`pgc_c1`) | Alto: la identidad es el sombreador | Un registro de identidades (id, especie, ontología), independiente de `KINDS` |
| 2. Geometría | `library` (constructores), `sdf.KINDS`, `masters/` | Medio | `representations: {glifo, dominios, estructura}` por identidad |
| 3. Materiales | `looks.BASE` (rampas) y la clave `mat` de los nodos | Bajo | Ya está separado (bien) |
| 4. Estado funcional | `uI2` (mot, div, apo, state) dentro del mecanismo | Alto | Estados declarados en datos; el mecanismo emite transiciones |
| 5. Localización | Anclas (`anchors`) y posiciones de instancia | Medio | Ancla y compartimento como estado |
| 6. Interacciones | Codificadas en cada mecanismo | Alto | Eventos de la gramática (unión, fosforilación…) reutilizables |
| 7. Representación cinematográfica | Plan JSON (`director`) | Bajo | Ya está separado (bien) |
| 8. Evidencia | `evidence.py` + declaración en el mecanismo | Bajo-medio | Por componente y por estado (ya posible con `component`) |

**Conclusión:** materiales, cinematografía y evidencia ya están bien separados. El acoplamiento real está en **identidad y estado dentro de cada `KIND` o mecanismo**.

**Intervención mínima recomendada (cuando se autorice):** una capa de *adaptador* que traduzca un estado declarado a los `uI*` actuales. Así la célula cambia de estado sin cambiar de modelo. No hace falta reescribir el renderer.
