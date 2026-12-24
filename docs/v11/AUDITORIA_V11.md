# Auditoría de partida (V11)

Estado del repositorio al empezar V11 (rama base en 9d004b6, «EP05: margen final…»), y lo que V11 hace con cada pieza.

## Lo que había
| Pieza | Tamaño (líneas .py) | Estado | Decisión V11 |
|---|---|---|---|
| Motor píxel V5–V7 (`studio/engine`, BioScene 0.1/2.0, voz Kokoro, QA) | ≈ 2 700 + ≈ 4 000 (`studio/*.py`) | En producción (EP01–EP05) | LEGACY: se conserva intacto |
| Motor `cine` V8 (sombreado diferido en paleta) | ≈ 1 800 | Estable | LEGACY |
| Motor `cine3d` V8.1 (SDF en GLSL, biblioteca anatómica, director) | ≈ 4 400 | Estable; look «Cinematic Atlas» | Base del perfil CINEMATIC: V11 lo extiende (`scenegen.GenV11`) sin modificarlo |
| Conocimiento (`studio/knowledge`) | ≈ 540 | Grafo + compilador de fichas | Se mantiene; la ingesta de libros pasa a `studio/biblio` |
| MCP (`studio/mcp.py`), servidor web, Drive (`studio/storage.py`) | — | Verificado en V8.1.1 | Se renombra la identidad, con alias |
| Pruebas | 18 archivos | — | Se añaden `test_v11_*` |

## Carencias detectadas frente al encargo V11
1. Todo el pipeline se dirigía con un JSON por episodio, sin caché por plano, sin cola persistente ni reintentos:
   un fallo obligaba a re-renderizar, y no había forma de medir el rendimiento por lotes.
2. Rótulos dentro del máster: cambiar un texto o el idioma re-renderizaba el plano.
3. Materiales = índices de paleta: sin parámetros PBR ni declaración de qué color es dato y cuál convención.
4. Sin biblioteca molecular con procedencia (PDB/UniProt), sin perfil de microscopía y sin backend de path tracing.
5. Libros consultados ad hoc: sin índice con procedencia (página, sección) ni recuperación selectiva para ahorrar tokens.
6. Identidad «8bitsMedicine» repartida por config, Drive, MCP, web y cuaderno.

## Respuesta V11 (resumen)
- IR biológico (mundos) separado del render; manifiestos `bysp.shot/1`, `bysp.episode/1` y `bysp.series/1` con JSON Schema;
  compilador → plan de trabajos; cola SQLite (WAL, arrendamientos, reintentos); CAS por hash de contenido (por mundo).
- Máster sin texto + capa de rótulos por idioma (`labels_<lang>_<hash>`).
- `bio_pbr.json` con un `basis` por material (dato, aproximación o convención).
- `studio/molecular` (PDB 4HNA, UniProt, licencia y procedencia); perfil MICROSCOPY (TIRF, crio-ME); adaptador Cycles (MASTER).
- `studio/biblio`: ingesta de PDF con procedencia, FTS5, recuperación con límite de caracteres, compilador de temario.
- Detalle de decisiones y mediciones: `docs/v11/INFORME_V11.md`; estado vivo: `docs/v11/ESTADO.md`.
