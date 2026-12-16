# ESTADO V11 — registro de continuación (compacto)

Última actualización: 2026-12-16. Rama: `claude/bysp-studios-v11-bht1rd`. Leer primero `CLAUDE.md`.

## VIGENTE — Capítulo 01 y arquitectura 3D (2026-12-16, tarde)
**Cambio de arquitectura (orden del director):**
- Los mecanismos biológicos se representan en mundos 3D reales, con cámara dentro del tejido.
- Las capas 2D quedan solo para rótulos, subtítulos y gráficos.
- `scripts/ep06…ep13_escenas.py` (planos fijos + capas 2D animadas) se conservan por compatibilidad. NO son el método
  principal y no se deben renderizar como episodio final.
- Diseño, garantías, escalas, referencias y rendimiento: `docs/v11/MICROAMBIENTE_3D.md`.

**Hecho:**
- Narraciones V5 literales EP06–EP15 en `plans/epNN/`.
- Biblioteca de tejido (`studio/render/tissue_glsl.py`) y mundo `hindgut_tissue`.
- Prepaso «cone marching».
- Planos de validación en `projects/bysp/tejido3d/` (generados con `python3 scripts/tejido3d_specs.py`).

**En curso (procesos autónomos):**
- Voz A EP06–EP15: `output/voz_a/cap01_gen.log`, caché en `output/voz_a/cache/`.
- Render de validación 3D: `output/v11/state/tejido3d_render.log`.
- Apertura EP06: en pausa (SIGSTOP) para liberar CPU. Se reanuda con `kill -CONT <pid de apertura_cine_render.py>`.

**Siguiente:**
1. Revisión del director de la prueba 3D.
2. Rediseñar EP06 como planos 3D dinámicos:
   - trayecto de cámara por `trunk_cross_section`;
   - migración en `hindgut_tissue`;
   - ampliar la biblioteca al mesenterio dorsal y la cresta gonadal (`epi_field` bajo = epitelio celómico).
3. Producción EP06 con `scripts/cap01_episodio.py` adaptado a planos 3D.
4. EP14–EP15: escenas sin escribir.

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
