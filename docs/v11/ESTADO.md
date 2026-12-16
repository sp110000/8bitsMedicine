# ESTADO V11 — registro de continuación (compacto)

Última actualización: 2026-12-16. Rama: `claude/bysp-studios-v11-bht1rd`. Leer primero `CLAUDE.md`.

## Hecho (con commit)
| Commit | Contenido |
|---|---|
| 8da5816 | Mundo molecular kinesina-1 desde PDB 4HNA + perfil CINEMATIC PBR |
| ffb524c | Identidad BySP Studios con alias (`docs/v11/MIGRACION_IDENTIDAD.md`) |
| 2e5117b | Núcleo de producción (manifiestos, compilador, cola, CAS, presupuesto, QA), microscopía, capas de rótulos, mundos |
| 922efc7 | Bibliografía: ingesta con procedencia, recuperación, compilador de temario; serie de histología HIS04 |
| d425aa8 | EP06: planos A (embrión CS16), B (corte transversal), C (microentorno de la CGP) |
| c2256a1 | Estilo «paisaje molecular» (petición de dirección): `molfield`, `actin`, mundo `cell_landscape`, materiales mol_* |
| (siguiente) | Documentación V11, CI manual, ejes del quimógrafo |

## Entregables renderizados (fuera de git, `output/v11/`)
- `KIN-F_prueba_F_9x16.mp4` (+ `_limpio`): kinesina 13,2 s, 1080×1920.
- `EP06-A_embrion_cs16_9x16.mp4`, `EP06-B_corte_transversal_9x16.mp4`, `EP06-C_microentorno_cgp_9x16.mp4` (+ `_limpio`).
- `microscopia/E1_tirf_kinesina_9x16.mp4`, `E2_crioME_microtubulo_kinesina.png`, `E3_quimografo.png`.
- `estilo/EST-01_{general,primer_plano,membrana}.png` (+ `_limpio`).

## Mediciones
Ver `INFORME_V11.md` § 3. Las nuevas se registran solas en `data/benchmarks/render_v11.jsonl` cuando renderiza
el trabajador de la cola (`python3 -m studio.production work`).

## Pendiente (en orden)
1. Lote piloto KIN-01..03 en *draft* sin contención → medir y estimar la capacidad (lote anterior cancelado: hashes viejos).
2. Comparativa de motores `tools/compare_v11_engines.py --eevee` → registrar aquí.
3. Volver a renderizar EP06-B (descomposición actualizada: glomérulos, CGP más visibles) y EP06-A (ojo mate).
4. Paisaje molecular: especies de PDB, movimiento browniano, continuidad de escala célula → nm.
5. Renombrar el repositorio a `BySPStudios` (último paso).

## Decisiones que esperan al titular
- Límite de gasto de GitHub Actions en 0 $ antes de activar CI automático.
- Revisión científica de EP06-B/C y del paisaje molecular (composición y convención de color).
- Guion aprobado de EP06: no está en el repositorio; no se ha tocado ninguna narración.
