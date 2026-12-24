# Changelog · 2026-12-11

## Rama `ccr-2fb3f87a-pvsg8a` (documentos, commit 6ae28db)

**Guion y duraciones**
- Guion V4.1.1: incorpora Nonaka 2009 y Fichtner 2025/2026; aclara especie y tipo de evidencia en EP09, EP10 y EP14. Detalle en `CAMBIOS_V4_1_V4_1_1.md`.
- `DURACIONES_CAP01_V4_1_1.md`: incluye la cortinilla final; nota sobre la discrepancia de 30 y 24 fps.

**Dirección artística**
- Biblia Visual v1.1 y storyboard EP00 v1.1.
- Ficha del embrión maestro CS16.
- Dirección sonora v1.1, con las alternativas A, B y C.
- La matriz de continuidad ya no describe como aprobado lo que está pendiente.

**Producción:** plan técnico de la Fase A.

Las versiones 1.0 se conservan.

## Rama `ccr-2fb3f87a-pvsg8a-fase-a` (código)
- `looks.py`: nuevos materiales `pgc_peach`, `pgc_peach_nucleus` y `myocardium`, añadidos al final.
- `library.py`: `cell_population` acepta `material` y `material2`; nueva entidad `embryo_cs16`.
- `sdf.py`: nueva operación `beat` (latido).
- `mechanisms.py`: nuevo mecanismo `latido` y función `beat_wave`; todos los mecanismos declaran evidencia.
- `studio/evidence.py`: módulo nuevo y transversal de registros de evidencia.
- `director.py`:
  - validación de evidencia y de cámara lenta;
  - `scale_bar_mm` calibrada;
  - distintivo de evidencia en pantalla.
- Pruebas: `tests/test_fase_a.py`.
- Scripts: `fase_a_stills.py` y `fase_a_benchmark.py`.
- Plan de validación: `plans/cine3d_fase_a/`.

**Sin cambios:** `storage.py`, los límites del motor y los fps oficiales.
