# CHANGELOG · Fase A.2 (rama experimental, sin fusionar)

## Añadido
- `studio/cine3d/volumes.py`: canal malla ↔ SDF, pinceles, registro con licencia y procedencia.
- `sdf.py`: primitiva `volume`, `compile_scene_ex`, `MAX_VOLUMES`.
- `renderer.py`: texturas 3D por volumen; `vol_bytes`.
- `embryo_cs16.py`: parámetro `head_volume`, `HEAD_BOX`, ancla `outer_node`. Por defecto no cambia nada.
- `studio/evidence.py` v1.1: `KINDS`, `component`, `with_components`.
- Mecanismo `latido` reclasificado por componentes:
  - frecuencia 1A clínica;
  - contracción 1B;
  - amplitud 4 convención;
  - desfases 4 convención.
- Scripts `fase_a2_hornear_cabeza.py`, `fase_a2_esculpir_cabeza.py`, `fase_a2_fidelidad.py`.
- Plan `fase_a2_hibrido_cabeza.json`: 30 planos.
- `tests/test_fase_a2.py`: 7 pruebas. Total 115 pasadas.
- Documentos de arquitectura en `docs/studio/arquitectura/` (7).

## Sin cambios
- Producción, guion, storage.py, v1.0 y v1.1, el look Atlas original.
- Los volúmenes `.npy` no están en git (se regeneran con los scripts); están en la copia de Drive.
