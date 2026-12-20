# GÉNESIS — Plan de producción y arquitectura técnica

## 1. Estado por fase

| Fase | Estado | Entregables |
|---|---|---|
| 0 — Auditoría | ✅ | `AUDIT.md` |
| 1 — Preproducción | ✅ v1.0 (pendiente aprobación) | `SERIES_BIBLE.md`, `WORLD_BIBLE.md`, `TIMELINE.json`, `SCIENTIFIC_FOUNDATIONS.md`, `scripts/SEASON1_SCRIPTS.md` (30 guiones), `storyboards/EP00_SHOTLIST.json` |
| 2 — Motor mínimo | ✅ para las pruebas | `studio/genesis/` (5 escenas GLSL, post, pipeline, QA), `tests/test_genesis.py` |
| 3 — Pruebas cinematográficas | ✅ renderizadas, **pendiente de aprobación visual** | `renders/phase3_tests/` (5 MP4 + hojas de contactos + QA + benchmark) |
| 4 — Piloto EP00 | ⏸ bloqueado hasta aprobación de Fase 3 | — |
| 5–6 | ⏸ | — |

## 2. Arquitectura

```
manifiesto JSON ──► clips.py ──► SceneRenderer (GLSL, RGBA32F: radiancia lineal + profundidad)
                         │                │ supermuestreo con jitter subpíxel (ss)
                         │                ▼
                         │           post.py: DOF lente delgada → exposición → ACES → gradación
                         │                    → viñeta → Lanczos 1080×1920 → grano → despeckle
                         ▼
               PNG por fotograma (escritura atómica, reanudable) ──► ffmpeg libx264 CRF 17 yuv420p
                         ▼
                       qa.py: ffprobe + decodificación completa + negros + saltos
                              + firmas perceptuales (originalidad) + hoja de contactos
```

**Reproducibilidad**: ruido por hash determinista (sin texturas), semilla del grano = f(id del plano, fotograma)
con CRC32 (no `hash()` de Python, que es aleatorio por proceso), parámetros sólo desde el manifiesto. La prueba
`test_render_is_deterministic` exige igualdad bit a bit del P01 con el mismo driver.

### Decisiones (ADR)
- **ADR-001** Ampliar, no reconstruir: módulo `studio/genesis`, reutiliza sólo el contexto GL de `cine3d`.
- **ADR-002** Rama: se publica en `ccr-5e7e9c03-w46xc3` (restricción del entorno), no en `feature/genesis-series`.
- **ADR-003** Humanos en silueta/contraluz hasta tener pipeline de personajes (Blender + recursos CC0) aprobado.
- **ADR-004** Resolución interna 540×960 (planeta, mecanismo, laboratorio) o 432×768 (terreno, asentamiento) +
  Lanczos ×2/×2,5 en CPU. En GPU (Kaggle/Colab) se subirá a 1080×1920 nativo con `ss=2`.
- **ADR-005** Sin marca 8bitsMedicine en GÉNESIS; la marca BySP Studios está pendiente de diseño.
- **ADR-006** Originalidad: firma perceptual (dHash, histograma HSV, estructura de bordes) + escena/recurso;
  «mismo recurso» ≠ «mismo plano». Excepción declarada para P01↔EP29.

## 3. Módulos pendientes para EP00 (por orden de dependencia)

1. Transición multiescala órbita → atmósfera → valle (P02): mezclar `planet` y `landscape` en un solo shader con
   escala logarítmica de cámara.
2. Multitud instanciada (P05): repetición de dominio SDF + variación por hash, LOD a impostores.
3. Macro de manos/agua (P06): requiere pipeline de personajes (Blender) — **decisión del director**.
4. Montaje: concatenación de planos con transiciones, título, subtítulos quemados y versión limpia.
5. Narración (Kokoro local) + diseño sonoro + música (fuente con licencia verificada).
6. Paquete de entrega (`GENESIS_EP00_*`) con metadatos.

## 4. Costes y rendimiento

Cifras **medidas** de la Fase 3 en `renders/phase3_tests/benchmark.json` (CPU 4 núcleos, Mesa llvmpipe, sin GPU).
No se extrapola a GPU sin benchmark. Coste monetario: 0 (sin APIs de pago, sin CI remota).
Estimación *para planificar, no medida*: un episodio de 75 s = 1 800 fotogramas; a los ritmos medidos en CPU
(≈ 0,3–1,0 s/fotograma a resolución interna) son ≈ 10–30 min de render puro por episodio a la calidad de las
pruebas. Subir a resolución nativa ×4 píxeles y ss=2 multiplicaría ≈ ×8 → necesitará GPU (Kaggle).

## 5. Cómo reproducir

```bash
apt-get install -y libegl1 libgl1-mesa-dri    # Colab/servidor sin GPU: Mesa llvmpipe
pip install moderngl opencv-python-headless numpy
PYTHONPATH=. python3 -m studio.genesis all series/genesis/manifests/phase3_tests.json      # render + QA
PYTHONPATH=. python3 -m studio.genesis render series/genesis/manifests/phase3_tests.json --only B_VALLE --preview
python3 -m pytest -q tests/test_genesis.py
```
