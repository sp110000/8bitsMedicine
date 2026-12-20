# GÉNESIS — El experimento humano

**BySP Studios** · Ciencia ficción científica · Vertical 9:16 · 30 episodios (T1) · v1.0 (2026-12-20)

> *La evolución creó la inteligencia. La inteligencia creó la tecnología. ¿Qué creará la tecnología?*

Esta carpeta contiene todo lo necesario para reconstruir la serie sin depender de conversaciones anteriores.
El código de producción vive en `studio/genesis/` (aislado del motor médico 8bitsMedicine, que no se modifica).

| Documento | Contenido |
|---|---|
| [`AUDIT.md`](AUDIT.md) | Fase 0: auditoría del repositorio, capacidades, riesgos, arquitectura |
| [`CHARACTERS_AND_SOCIETY.md`](CHARACTERS_AND_SOCIETY.md) | Protagonistas, secundarios, terciarios, evolución política y social, la Orden de la Escuadra Rota |
| [`dossier/`](dossier/) | Dossier visual interactivo (HTML) |
| [`SERIES_BIBLE.md`](SERIES_BIBLE.md) | Tesis, estructura circular, biblia visual, cámara, formato, sonido |
| [`WORLD_BIBLE.md`](WORLD_BIBLE.md) | Planeta Thalassa, mapa, recursos, población, culturas, la entidad, gramática de líneas narrativas |
| [`TIMELINE.json`](TIMELINE.json) | Cronología civilizatoria con nivel de evidencia por hito |
| [`SCIENTIFIC_FOUNDATIONS.md`](SCIENTIFIC_FOUNDATIONS.md) | Fichas científicas, clasificación DEM/EXP/PLA/ESP/NAR, bibliografía (por verificar) |
| [`scripts/SEASON1_SCRIPTS.md`](scripts/SEASON1_SCRIPTS.md) | Guiones v1.1 de EP00–EP29 con protagonistas, diálogos y la Orden |
| [`storyboards/CHARACTER_SHEETS.md`](storyboards/CHARACTER_SHEETS.md) | Hojas visuales de personaje y objetos recurrentes |
| [`storyboards/EP00_SHOTLIST.json`](storyboards/EP00_SHOTLIST.json) | Lista de planos del piloto P01–P10 |
| [`PRODUCTION_PLAN.md`](PRODUCTION_PLAN.md) | Estado por fase, arquitectura, ADR, costes, cómo reproducir |
| [`manifests/phase3_tests.json`](manifests/phase3_tests.json) | Manifiesto reproducible de las 5 pruebas |
| [`renders/phase3_tests/`](renders/phase3_tests/) | MP4 de prueba, hojas de contactos, QA, benchmark |
| [`quality_reports/`](quality_reports/) | Informes de originalidad y calibración |

```bash
PYTHONPATH=. python3 -m studio.genesis all series/genesis/manifests/phase3_tests.json
python3 -m pytest -q tests/test_genesis.py
```

**Estado**: Fases 0–3 entregadas. **Fase 4 (piloto EP00) bloqueada hasta la aprobación visual y de guiones del
director.**
