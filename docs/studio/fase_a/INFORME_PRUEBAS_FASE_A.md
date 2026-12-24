# Informe de pruebas y regresión · Fase A (2026-12-11)

Rama: `ccr-2fb3f87a-pvsg8a-fase-a`. **No se ha fusionado.**
Las pruebas de código no aprueban la calidad anatómica ni la cinematográfica. Esa validación corresponde al director médico y al director artístico.

## Regresión
- Antes de los cambios: 95 superadas.
- Después: **103 superadas** (95 anteriores + 8 nuevas en `tests/test_fase_a.py`), en 146,9 s.
- Las imágenes doradas (`tests/golden`) siguen idénticas: los materiales nuevos se añadieron al final de `BASE`.

## Nuevas pruebas

| Prueba | Qué comprueba |
|---|---|
| `test_material_indices_unchanged` | Los 29 materiales anteriores conservan su índice; el material verde azulado `pgc` no cambia; `myocardium` no emite luz |
| `test_cell_population_material` | El material por defecto se mantiene; durazno opcional; la lista blanca rechaza otros materiales |
| `test_evidence_rules` | Los registros 2 y 3 exigen especie y sistema; los registros 1A a 4 exigen referencias; se rechaza la sobrecerteza; la cámara lenta exige rótulo |
| `test_all_mechanisms_declare_evidence` | Todos los mecanismos declaran su evidencia |
| `test_cs16_entity` | El modelo tiene ≤ 600 nodos; longitud máxima = 10 mm; anclas presentes; es distinto de CS13 |
| `test_beat_op` | La frecuencia de 150 lpm se traduce a 2,5 Hz; rechaza valores fuera de rango |
| `test_latido_sync` | Período de 0,4 s; el flujo avanza más en sístole que en diástole |
| `test_plan_validation_and_compat` | El plan de validación es válido; se rechaza 1A sobre un mecanismo 1B; un plan antiguo sigue siendo válido |

## Benchmark preliminar
- Script reproducible: `scripts/fase_a_benchmark.py`.
- Condiciones: 540×960, 24 fps, embrión CS16 completo con latido, 6 fotogramas, 4 CPU, llvmpipe.

| Calidad | Calentamiento | s/fotograma (media) | Máximo |
|---|---|---|---|
| Vista previa (ss=1) | 0,93 s | 0,45 | 0,49 |
| Cinematográfica (ss=2) | 2,41 s | 1,74 | 1,80 |

- La cifra documentada antes (5,3-5,9 s/fotograma) correspondía a escenas más complejas. No es comparable con esta y no se extrapola.
- Un plano de 10 s a 24 fps y ss=2 equivaldría a ≈7 min **solo para esta escena**.
- No fue necesario elevar ningún límite del motor.

## Observaciones para la revisión visual (problemas conocidos)
1. La cabeza es globular y poco articulada. Los montículos auriculares y la fosita nasal apenas se leen.
2. **V02 (lateral derecha)** se ve plana y oscura: falta revisar la iluminación de esa cara o la cámara.
3. El ojo es un disco oscuro. Es correcto que el pigmento retiniano sea oscuro, pero sin modelado.
4. En el corte (V06), los rótulos de la cresta gonadal y del mesenterio se superponen.
5. **A escala del embrión completo, las CGP (~20 µm) son subpíxel.** Si P03 las resalta, es una convención de lectura que debe rotularse como tal.
6. El latido se percibe sobre todo como un cambio de silueta del ventrículo. La amplitud (12 %) está por validar.
7. El título de la hoja de contacto queda cortado por el ancho de la hoja (defecto menor del script).
