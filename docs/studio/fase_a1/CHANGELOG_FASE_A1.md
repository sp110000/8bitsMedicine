# Changelog · Fase A.1 (2026-12-11), rama `ccr-2fb3f87a-pvsg8a-fase-a`

## Activo maestro
- **`studio/cine3d/masters/embryo_cs16.py` v1.1** (nuevo paquete `masters/`, versionado y con fuentes). Es ahora la entidad `embryo_cs16`.
  - Cabeza por regiones: mesencéfalo, rombencéfalo con techo del IV ventrículo, prosencéfalo con vesículas telencefálicas y flexura cervical.
  - Cara: frontonasal, fositas nasales con rebordes, maxilar y arcos 1-3 como bandas de ventral a dorsal; primer surco; seno cervical; 6 montículos auriculares.
  - Ojo: copa pigmentada, cristalino y muesca de la fisura.
  - Corazón interno bajo una prominencia de pared corporal, con ventana anatómica opcional (`heart_window`).
  - Miembros de base ancha en la pared ventrolateral (el superior, a nivel cervicotorácico), con placas.
  - Superficie lisa.
  - Anclas nuevas: `face`, `cut_gonadal_ridge_r`, etc.
- **`embryo_cs16_v1_0`**: la v1.0 se conserva sin cambios.

## Motor (todo opcional o compatible; el look `atlas` y las imágenes doradas no cambian)

**Materiales e iluminación**
- `looks.py`: materiales `embryo_skin`, `body_wall`, `retina_pigment`, `lens`, `pgc_peach_membrane` y `nucleolus_peach`, añadidos al final. Looks `neutro` y `atlas_v2`.
- `renderer.py`:
  - difusión ordenada 2×2 (si el look la pide);
  - `body_wall` y `pgc_peach` translúcidos;
  - **corrección**: escritura de uniformes cuando el compilador recorta los arrays (escenas de una sola instancia).

**Rótulos y luz**
- `director.py`:
  - `layout_labels()`, reutilizable, con `label_style: "v2"` (sin colisiones, separación mínima, zona segura, líneas que nacen en el ancla, tamaño para móvil);
  - clave ligada a la cámara si el look la pide;
  - evidencia por estado (`evidence_by`).

**Célula C-1**
- `sdf.py`: nuevo tipo de instancia `pgc_c1` (reposo ↔ migración; núcleo y nucléolos).
- `library.py`: `cell_population` admite `kind: pgc_c1`.
- `mechanisms.py`: mecanismo `celula_c1`: reposo = 1A, migración = 4.

## Validación
- Plan: `plans/cine3d_fase_a/fase_a1_validacion_cs16_v1_1.json` (30 tomas).
- Scripts:
  - `fase_a_stills.py`: título que se ajusta en vez de recortarse; `--plan`; filtro por prefijo;
  - `fase_a1_benchmark.py`.
- Pruebas: `tests/test_fase_a1.py`.

## Documentos (`docs/studio/fase_a1/`)
- AUDITORIA_CS16_V1_0
- REFERENCIAS_CS16_VERIFICADAS
- LATIDO_FUNDAMENTO
- EVALUACION_MOTOR
- LIMITACIONES_E_INFORME_FASE_A1
- benchmark_fase_a1.json
- HOJA_CONTACTO_CS16_V1_1.png

No se modificaron los guiones, la voz, la música ni la Fase B. No se ha hecho ninguna prueba animada.
