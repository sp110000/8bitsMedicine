# BySP Studios V11 — informe de la primera entrega

Fecha: 2026-12-16 · rama `claude/bysp-studios-v11-bht1rd` · estado vivo: [`ESTADO.md`](ESTADO.md).
Todas las cifras de este informe salen de ejecuciones reales en esta máquina: 4 CPU x86-64, 15 GB de RAM, **sin GPU**
(OpenGL por software, Mesa llvmpipe), Python 3.13. Si hubo contención (otros renders a la vez), se indica.

## 1. Decisión de arquitectura
- **Separar biología y render.** Cada *mundo* (`studio/worlds/`) es el IR biológico: geometría en unidades físicas,
  estado en función del tiempo, anclas con nombre y una tarjeta `CLASSIFICATION` que dice qué es dato, qué es
  aproximación y qué es convención. Los backends (SDF PBR, Cycles, microscopía) solo consumen ese IR.
- **Manifiestos declarativos, nunca código.** `bysp.shot/1`, `bysp.episode/1` y `bysp.series/1` se validan con JSON
  Schema (`data/schemas/v11/`); los tipos de mundo y los manejadores salen de listas cerradas. Un LLM puede
  *escribir* manifiestos, pero ningún backend ejecuta lo que escriba (pruebas: `test_shot_schema_accepts_reference_and_rejects_code`,
  `test_manifest_paths_are_confined`).
- **Producción por contenido.** El hash de un plano es SHA-256 del manifiesto (sin rótulos ni notas) más el código
  de *su* mundo y del renderizador: si nada cambió, el plano no se vuelve a renderizar. Los rótulos son una capa
  aparte por idioma, así que cambiar un texto no toca el máster.
- **Cola persistente local** (SQLite en modo WAL): dependencias, arrendamientos con latido, reintentos con espera
  creciente, cancelación y detección de atascos. Funciona igual en un portátil, en Colab o en un servidor, sin
  servicios de pago.
- **Perfiles de render:** LEGACY (motores V5–V8.1 intactos) · CINEMATIC (SDF PBR en GLSL, CPU o GPU) · MASTER
  (Blender Cycles, adaptador `studio/render/cycles.py`) · MICROSCOPY (modelos ópticos: TIRF, crio-ME) ·
  ADAPTIVE (el compilador escala resolución y supermuestreo por calidad: preview 0,25, draft 0,5, final).

## 2. Qué se implementó
| Área | Módulos | Pruebas |
|---|---|---|
| Identidad BySP Studios con alias | `config`, `storage`, `mcp`, web, cuaderno | `test_brand`, `test_integration` (25/25) |
| Producción (manifiestos, compilador, cola, CAS, presupuesto, QA, montaje, música procedural) | `studio/production/` | `test_v11_production` |
| Render CINEMATIC V11 (`nest` tolerante, `bound`, `molfield`, `actin`, transparencia por plano) | `studio/render/scenegen.py`, `sdf_pbr.py`, `shot.py`, `layers.py` | `test_v11_worlds` |
| Mundos: `kinesin_transport`, `kinesin_motility_assay`, `trunk_cross_section`, `pgc_microenvironment`, `cell_landscape`, `cine3d_compose` | `studio/worlds/` | `test_v11_worlds` |
| Biblioteca molecular con procedencia (PDB 4HNA, PubChem 5957) | `studio/molecular/`, `data/molecular/` | — |
| Microscopía simulada (TIRF con PSF de Airy y ruido de Poisson; crio-ME con CTF) | `studio/render/microscopy.py` | `test_microscopia_fisica` |
| Bibliografía: ingesta con procedencia, FTS5, recuperación limitada, temario | `studio/biblio/` | `test_v11_biblio` |
| Paisaje molecular (petición de dirección) | `studio/worlds/cell_landscape.py` | `test_campo_molecular_y_actina`, `test_jaula_de_clatrina` |

Pruebas V11: 35/35 en 4,7 s (`python3 -m pytest tests/test_v11_*.py`).

## 3. Bancos de prueba y mediciones
Render CINEMATIC a 1080×1920 con supermuestreo 2 (2160×3840 internos), CPU.

| Plano | Mundo | Fotogramas | s/fotograma (media) | RAM pico | Total | Notas |
|---|---|---|---|---|---|---|
| KIN-F kinesina 9:16 | kinesin_transport | 317 | 5,96 | 1,71 GB | 1 916 s | contención (ingesta + pruebas) |
| EP06-B corte transversal | trunk_cross_section | 192 | 3,62 | 1,76 GB | 696 s | compilación del shader 0,69 s |
| EP06-A embrión CS16 | cine3d_compose | 192 | 10,5 | 2,14 GB | 2 028 s | contención (fotogramas del paisaje) |
| EP06-C microentorno CGP | pgc_microenvironment | 192 | ver ESTADO | | | en curso al escribir |
| KIN-E TIRF (microscopía) | kinesin_motility_assay | 120 | 0,36 | — | 44 s | + quimógrafo 39 s |
| EST-01 paisaje (fotograma) | cell_landscape | 1 | 39–132 | — | — | según encuadre; primer fotograma incluye compilación JIT |

- **Optimización medida:** el operador `bound` (envolvente con margen) redujo el plano C de 2,03 a 0,378 s/fotograma
  en vista previa 360×640 (×5,4).
- **Capacidad.** Con estas cifras, un Short de 60 s a 24 fps (1 440 fotogramas) en CINEMATIC final cuesta, solo en
  render, 1,5–4 h de CPU en esta máquina según el mundo. 300 Shorts en 14 días **no** caben en una sola máquina de
  4 CPU sin GPU. Opciones sin gasto: calidad *draft* para la mayoría de planos, reutilizar planos por hash entre
  episodios, y GPU gratuita en Colab (con sus límites de uso). La cifra real saldrá de los pilotos
  3 → 10 → 30 → 100; no se adelanta ninguna.

## 4. Comparativa de motores (mismo sujeto, cámara y resolución)
`tools/compare_v11_engines.py`: SDF PBR (ss1, ss2) frente a Cycles 32/64/128 spp y EEVEE, con parpadeo entre semillas.
Resultados: ver `ESTADO.md` § Comparativa. **No** se declara «hiperrealismo» sin la prueba visual lado a lado.

## 5. Licencias y recursos gratuitos
| Recurso | Licencia | Uso | Riesgo |
|---|---|---|---|
| Kokoro-82M (voz) | Apache-2.0 | narración | ninguno |
| ModernGL, NumPy, SciPy, Pillow, jsonschema | MIT/BSD | render y validación | ninguno |
| Blender / `bpy` | GPL-3.0 | backend MASTER opcional, no se distribuye | GPL solo si se redistribuye `bpy` |
| FFmpeg (compilación de la distribución, `--enable-gpl`) | GPL/LGPL | codificación | igual que arriba |
| PyMuPDF | **AGPL-3.0** | ingesta de PDF, opcional | uso interno: sin problema; como servicio de red o redistribuido: sustituir por `pypdf` (BSD) |
| RCSB PDB (4HNA) | CC0 | geometría de tubulina y kinesina | ninguno; se registra el SHA-256 del archivo |
| PubChem (CID 5957) | dominio público (NCBI) | ATP | ninguno |
| AlphaFold DB, UniProt | CC BY 4.0 | previstos | atribución en créditos |
| OpenStax Anatomy & Physiology 2e | CC BY 4.0 | prueba de ingesta (índice local, no en git) | atribución si se cita |
| Instrument Sans | OFL-1.1 | rótulos | ninguno |
| GitHub Actions | minutos incluidos | CI solo manual hasta confirmar límite de gasto 0 $ | ver § 8 |

Nada de lo anterior requiere suscripción ni pago.

## 6. Producción por lotes, tokens y persistencia
- **Lote:** `enqueue` → trabajos `render_shot` / `labels` / `tts` / `music` → `compose` → `qa`, con dependencias.
  Varios trabajadores pueden compartir la base SQLite (arrendamientos); un trabajo caído se reanuda desde el
  último fotograma escrito (los fotogramas se escriben de forma atómica).
- **Tokens:** los agentes no leen libros enteros. `studio.biblio.retrieve.search` devuelve fragmentos con tope de
  caracteres y procedencia (documento, página, sección); `outline` y `section_text` permiten bajar solo a lo que
  hace falta. El compilador de temario extrae objetivos de aprendizaje por capítulo sin LLM.
- **Persistencia:** el estado (cola, CAS, fotogramas) vive en `output/v11/` (fuera de git) y se puede apuntar a
  Drive con `BYSP_STATE_DIR` y `BYSP_CAS_DIR`. Los manifiestos, el código y los esquemas viven en git.

## 7. Limitaciones conocidas
1. Sin GPU: el perfil CINEMATIC final es lento (3,6–10,5 s/fotograma a 1080×1920 ss2) y el paisaje molecular mucho más.
2. El paisaje molecular usa arquetipos genéricos de proteína (solo la tubulina es de PDB) y está quieto.
3. EP06-B corta el tronco en su mitad dorsal (`ventral_cut`, declarado): el hígado y la cavidad ventral no se modelan.
4. Las hipótesis sobre la migración de las CGP humanas se rotulan como tales; el guion aprobado de EP06 no está en el
   repositorio y no se ha tocado.
5. El hash conservador incluye todo `bio_pbr.json`: añadir un material invalida la caché de todos los planos.
   Mejora prevista: hashear solo los materiales que usa cada plano.
6. EEVEE necesita un contexto GPU/EGL de Blender que esta máquina puede no ofrecer (ver comparativa).

## 8. Acciones que necesitan al titular
- **Renombrar el repositorio** a `BySPStudios`: ver el resultado en `ESTADO.md`.
- **GitHub Actions:** confirmar que el límite de gasto está en 0 $ antes de activar disparadores automáticos.
- **Revisión científica** del paisaje molecular (composición, convención de color) y de EP06-B y C.

## 9. Plan de evolución
1. Pilotos 3 → 10 → 30 → 100 con mediciones registradas por el presupuesto (`data/benchmarks/render_v11.jsonl`).
2. Embriología: guion EP06 aprobado → episodio `bysp.episode/1` con los planos A, B y C.
3. Histología desde la serie compilada (`projects/bysp/series/histologia_tejidos.series.json`).
4. Paisaje molecular con especies de PDB, movimiento browniano y continuidad de escala célula → molécula.
5. MASTER con Cycles para los planos de mayor calidad, cuando haya GPU gratuita disponible.
6. Extensión clínica: solo el contrato (esquemas), según la prioridad 8.
