# MKR 1.0 — Medical Knowledge Representation

Formato JSON (no ejecutable) que describe **qué** se enseña; el compilador decide **cómo** se ve.
Ejemplo completo: `projects/mkr/embriologia_ep02_teoria_cromosomica.mkr.json`.

| Bloque | Contenido |
|---|---|
| `mkr` | versión del formato (`"1.0"`) |
| `episode` | asignatura, unidad, número, título, duración objetivo, audiencia, objetivos |
| `entities` / `relations` | IDs persistentes del grafo `data/kg` (`8bm:…`), con `xrefs` opcionales a Uberon/CL/GO marcados `verify: true` |
| `claims` | afirmaciones: `id`, texto, `refs`, `evidence` (consenso · revisión · primaria · experimental · incierto), `species` (humano/animal/experimental), `uncertainty`, `simplification` |
| `references` | fuente, identificador, fecha, `verify: true` si no ha sido comprobada por una persona. **Nunca se inventan citas.** |
| `simplifications` | qué se simplifica y si requiere aprobación médica (p. ej. EP02 `s3`: se omite el entrecruzamiento) |
| `narration` | guion por beat |
| `mechanism` | beats: `id`, `setting` (escenario de `data/scenarios.json`), `scale`, `focus`, `events` (biblioteca `studio/knowledge/events.py`, con `during`/`until` anclados a palabras), `labels`, `readouts`, `claims` |
| `review` | estado: `pendiente` → `aprobado` **sólo por el médico responsable (Santiago Polo)** |

Flujo: `mkr.validate` (esquema + grafo + escenarios) → `compile_mkr` (director cinematográfico con reglas en
`data/director_rules.json`, menciones → etiqueta + foco visual en la palabra exacta) → BioScene 2.0 → render.
`mkr.science_report` lista afirmaciones sin referencia, referencias por verificar y simplificaciones.
Las pruebas automáticas **no** son aprobación científica.

Eventos biológicos disponibles (sin parámetros cuantitativos inventados): migración, división, replicación,
recombinación, segregación, diferenciación, plegamiento, contracción, difusión, transporte, unión,
activación de receptor, señalización, fusión, fragmentación, remodelado, crecimiento. Un evento se traduce a
animación sólo si el componente del escenario tiene programa (`COMPONENT_PROGRAMS`); si no, la compilación
falla con un error legible (no se improvisa).
