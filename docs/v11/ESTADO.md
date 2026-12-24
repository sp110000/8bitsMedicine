# ESTADO V11 — registro de continuación (compacto)

Última actualización: 2026-12-16. Rama: `claude/bysp-studios-v11-bht1rd`. Leer primero `CLAUDE.md`.

## VIGENTE — motor 3D primero; producción cancelada (orden del director, 2026-12-16, noche)
**Orden vigente:** se cancela el plan de producción anterior.
- Primero se consolida el motor de CGI médico 3D dinámico; después se producen los episodios.
- EP06 es solo banco de pruebas. **No producir EP07 ni siguientes** hasta que el director apruebe el estándar visual.
- Los episodios 2D/2.5D (EP06–EP13) se conservan como `experimental_2d`, no aprobados para publicación.
- Las cadenas de voz y de aperturas están detenidas.
- La puerta de `scripts/cap01_episodio.py` bloquea la producción.

**Documentos:**
- Diagnóstico: `docs/v11/AUDITORIA_2D.md`.
- Motor y capacidades por escala: `docs/v11/MOTOR_3D_MULTIESCALA.md`.
- Tejido y matriz extracelular: `docs/v11/MICROAMBIENTE_3D.md`.

**Hecho:**
- Tejido, espacio intercelular y matriz extracelular: `hindgut_tissue`, plano T3D-A más tres vistas.
- Proteínas: kinesina-1 (KIN-F).
- ADN y cromatina: mundo `chromatin_nucleus` (PDB 1KX5 + ADN B continuo, fibra de 10 nm sin choques, respiración
  del nucleosoma), plano M4 más tres vistas del mismo instante.
- Demostración de 9,5 s: `python3 scripts/motor3d_entrega.py` → `output/v11/motor3d/<fecha>/`.

**Iteración 2 (revisión del director, 16-12-2026: aprueba la arquitectura, NO el estándar visual):**
- Detalle completo: `docs/v11/ITERACION2_ORGANICA.md`. Estado por criterio: `ESTANDAR_VISUAL_BYSP.md` § 5.
- Célula orgánica: `organic_cell` (`studio/render/cell_glsl.py`). Lobulación, filopodios, ampollas, microvellosidades,
  interior volumétrico y translucidez declarada.
- Matriz en red horneada (`studio/render/ecm_bake.py`) y gel intersticial (`env.gel`). Mundo `hindgut_tissue_v2`.
- Perfiles moleculares: 4 perfiles más crio-ME simulada (`scripts/molecular_perfiles.py`). Verificación PDB frente a
  UniProt: `data/molecular/verificacion_estructuras.json`.
- Transición multiescala en 3 tramos: `scripts/transicion_specs.py` + `transicion_entrega.py`.
- Entregas: `scripts/organica_entrega.py` (A2 más antes/después con la misma cámara).
- Rótulos con control de oclusión del ancla.

**Siguiente (sin producir episodios):**
1. Revisión del director de la entrega de la iteración 2.
2. Bicapa lipídica molecular instanciada e integrina–fibronectina, enlazadas con la membrana de la CGP.
3. Mitocondria con crestas tubulolamelares geométricas, RE y Golgi dinámicos.
4. Un único mundo continuo con LOD anidado para la transición (hoy: 3 mundos unidos por fundidos).
5. Rendimiento: caché de distancia de la geometría estática (SDF del mesénquima en textura 3D), iluminación a
   media resolución. Medir siempre antes y después (`scripts/motor3d_bench.py`).
6. Superficie de las células mesenquimatosas (hoy celdas suavizadas, sin microestructura).

**Nota técnica:** el hash de un plano no incluye `sdf_pbr.py` ni `scenegen.py`. Un cambio del renderizador no
invalida las cachés: borra la carpeta del plano si debe re-renderizarse.

## Hecho (con commit)
| Commit | Contenido |
|---|---|
| 8da5816 | Mundo molecular kinesina-1 desde PDB 4HNA + perfil CINEMATIC PBR |
| ffb524c | Identidad BySP Studios con alias (`docs/v11/MIGRACION_IDENTIDAD.md`) |
| 2e5117b | Núcleo de producción (manifiestos, compilador, cola, CAS, presupuesto, QA), microscopía, capas de rótulos, mundos |
| 922efc7 | Bibliografía: ingesta con procedencia, recuperación, compilador de temario; serie de histología HIS04 |
| d425aa8 | EP06: planos A (embrión CS16), B (corte transversal), C (microentorno de la CGP) |
| c2256a1 | Estilo «paisaje molecular» (petición de dirección): `molfield`, `actin`, mundo `cell_landscape`, materiales mol_* |
| 43a15e5, 9d4837f | Documentación V11, CI manual, ejes del quimógrafo, mediciones del paisaje |
| b788812 | Cycles: cámara con el «up» del plano y fondo/ambiente como el SDF (la comparativa salía girada 90°) |
| bf42c5e | Prueba de materiales de EP00: índices estables (suite completa 192/192; el mensaje del commit dice 194 por error) |
| c438169 | Piloto 3: subtítulos a escala correcta; mediciones del lote |

## Entregables renderizados (fuera de git, `output/v11/`)
- `KIN-F_prueba_F_9x16.mp4` (+ `_limpio`): kinesina 13,2 s, 1080×1920.
- `EP06-A_embrion_cs16_9x16.mp4`, `EP06-B_corte_transversal_9x16.mp4`, `EP06-C_microentorno_cgp_9x16.mp4` (+ `_limpio`).
- `microscopia/E1_tirf_kinesina_9x16.mp4`, `E2_crioME_microtubulo_kinesina.png`, `E3_quimografo.png`.
- `estilo/EST-01_{general,primer_plano,membrana}.png` (+ `_limpio`).
- `comparativa/20261216-1316/lado_a_lado.png` + `informe.json` (SDF / Cycles 32-64-128 / EEVEE).
- `entregas/KIN-0{1,2,3}/0.1.0-es-*/publicacion_es.mp4` (piloto draft; usar la carpeta más reciente, montaje v2).

## Mediciones
Ver `INFORME_V11.md` § 3. Las nuevas se registran solas en `data/benchmarks/render_v11.jsonl` cuando renderiza
el trabajador de la cola (`python3 -m studio.production work`).

## Pendiente (en orden)
1. QA visual automática: hoja de contactos con subtítulos y rótulos (el QA técnico no vio el fallo de subtítulos).
2. Piloto 10 en *draft* (embriología EP06 cuando haya guion aprobado como manifiesto + histología HIS04).
3. EP06: contraste de rótulos en B; anillos de AO en la membrana basal y fibras que atraviesan la CGP en C.
4. Hash por materiales usados (hoy todo `bio_pbr.json` invalida todos los planos).
5. Paisaje molecular: especies de PDB, movimiento browniano, continuidad de escala célula → nm.
6. Renombrar el repositorio: ver resultado abajo.

## Decisiones que esperan al titular
- Límite de gasto de GitHub Actions en 0 $ antes de activar CI automático.
- Revisión científica de EP06-B/C y del paisaje molecular (composición y convención de color).
- Guion aprobado de EP06: no está en el repositorio; no se ha tocado ninguna narración.

## Renombrado del repositorio (intentado al final, 2026-12-16)
`gh api -X PATCH repos/sp110000/8bitsmedicine -f name=BySPStudios` → **denegado** (HTTP 403: la pasarela de esta sesión
no permite cambiar ajustes del repositorio). Acción mínima del titular: GitHub → repositorio → Settings → General →
Repository name → `BySPStudios` → Rename. GitHub redirige las URL antiguas; los clones locales siguen funcionando.

**Aviso de visibilidad:** el repositorio es **público** (ya lo era antes de V11; no se ha cambiado). Todo lo subido en
esta rama es visible. Si debe ser privado (regla «privado por defecto»), cámbialo en Settings → General → Danger Zone
→ Change visibility. No se cambia automáticamente porque es una alteración de permisos.

## Iteración 3 (17-12-2026) — en curso
Aprobados por el director: arquitectura multiescala, A2 como base, optimizaciones y resolución interna adaptativa.
- **A3** (`projects/bysp/tejido3d/A3_organica.shot.json`): paleta v3 neutra (overrides `albedo`/`sss_color` por
  material y plano), filopodios de punta roma, fibras más finas (`fiber.thickness` 0,6), microvellos cortos y escasos,
  sombras más suaves; `internal_scale` 0,5.
- **GPU**: `docs/v11/GPU_INFRA.md` — verificación de que GLSL corre en NVIDIA (no llvmpipe), telemetría nvidia-smi,
  banco sostenido, cola persistente reanudable (`scripts/gpu_cola.py`), escala por plano (`scripts/escala_adaptativa.py`),
  calidad temporal (`studio/render/calidad_temporal.py`; A2 0,5 vs nativo: tSSIM 0,952, parpadeo 0,999).
  Cuadernos Kaggle y Colab listos; falta la credencial de Kaggle (la guardará el director).
- **Membrana**: primitiva `bilayer` + mundo `bicapa_lipidica`; prueba `projects/bysp/molecular/B1_bicapa.shot.json`.
- **Orgánulos**: primitiva `mitochondrion` + mundo `organulos` — PROTOTIPO (crestas como láminas; en sección se leen
  como columnas: falta vista sin corte con membrana externa translúcida). RE, Golgi, vesículas, citoesqueleto y
  ribosomas: pendientes.
- **EP06**: `docs/v11/PROPUESTA_EP06_3D.md` (plano a plano, presupuesto, orden, evaluación del MacBookPro9,2).
- A3 renderizado: 192 fotogramas, mediana 7,02 s/fotograma a escala 0,5 (con contención) frente a 24,02 de A2 nativo.
  Defecto restante: una fibra en primer plano (f96) aún se lee como rama.
- B1 bicapa: 144 fotogramas, mediana 1,64 s/fotograma (escala 0,5).
- Kaggle: credencial guardada por el director (17-12); la API responde 429 desde la salida del contenedor. Banco GPU
  NO ejecutado todavía.
- **GPU NVIDIA medida (Kaggle T4)**: A2 Full HD sostenido 4,14 s/f (CPU 24,02), a 0,5 1,60 s/f; sombreador solo
  1,0–1,3 s (≈ 18× CPU). Cuello de botella ahora en el post en CPU (GPU ≈ 33 % ocupada). Ver docs/v11/GPU_INFRA.md.

## Optimización industrial v5 (17-12-2026)
- Rótulos en GPU (sprites cacheados), continuidad entre GPU corregida (bit a bit), perfiles `produccion` 0,75 / `maxima` 1,0,
  CoC máx. 1/56, escala adaptativa por detalle fino (umbral 0,90). Detalle: `docs/v11/OPTIMIZACION_INDUSTRIAL.md`.
- Kaggle v5, A3, 240 f, 2 T4: 0,452 s/f a 0,75; 0,725 s/f a 1,0. Cuota T4×2: no documentada; verificar en la cuenta.
- Propuesta de producción EP06 piloto: `docs/v11/EP06_PRODUCCION_PILOTO.md` (pendiente de aprobación).
- Realismo biológico (membranas, ECM, orgánulos): sin avance en esta iteración; siguiente.
- Producción masiva y EP07+: **bloqueadas**.

## 2026-12-18 — Principio permanente de originalidad audiovisual (directriz 10)
- **Registro histórico de planos:** `data/registro/planos.jsonl`. Solo guarda huellas dHash a 2 fps más el mundo y la
  cámara de cada plano. Incluye EP06–EP15 (85 planos) y los pilotos documentales.
- **Control:** `python3 -m studio.production.originalidad verificar NN`.
  - Equivalencia visual independiente del orden y la velocidad; trabaja en gris, así que detecta los cambios solo de color.
  - Detecta la misma cámara sobre el mismo mundo.
  - Una repetición solo se admite si está declarada con `notes.reuso` o con `reuso` en el plan del Director.
- **Integración:**
  - `cap01_entrega.py` registra el episodio y lo bloquea (`NO_ENTREGAR.txt`, salida 2) si hay repeticiones no declaradas.
  - El Director exige `reuso.razon`.
  - `pilotos_doc.py montar` registra los planos y verifica.
- **Estado actual:** EP07–EP15 de V6 quedan BLOQUEADOS (23–36 repeticiones no declaradas cada uno; coincide con la
  auditoría). Pilotos: P08 y P13 aptos. P07 está bloqueado por su plano 01, que reutiliza la cámara de EP07 E3: hay que
  rediseñarlo.
- **Limitaciones:**
  - Los recortes fuertes o las simetrías sobre la misma animación pueden escapar a la huella.
  - EP00–EP05 no tienen manifiestos por plano y no están en el registro.
