# 8BM Voice V1 — Official Scientific AI Voice of 8bitsMedicine Studios
Seleccionada por el director el 2026-12-11 (voz A del casting). La selección es artística; la pronunciación de cada término médico se aprueba durante la revisión de guiones.

| Elemento | Archivo o dato |
|---|---|
| Referencia fija (WAV original) | `8BM_Voice_V1_referencia.wav` (sha256 91c762f9…) |
| Texto exacto de la referencia | `8BM_Voice_V1_referencia.txt` (sha256 0ec8a365…) |
| Manifiesto: modelos, revisiones, hashes, parámetros, postproceso, controles, licencias | `manifiesto_8BM_Voice_V1.json` |
| Licencias | Qwen3-TTS: código y pesos Apache-2.0. Herramientas de evaluación: Whisper (faster-whisper, MIT), codificador de voz de Chatterbox (MIT) |
| Recuperación del entorno y los pesos | `../RECUPERACION.md` |
| Pruebas de estabilidad y pronunciación | `../casting_v1/` (similitud.jsonl, analisis_pron.jsonl, ronda_final/) |
| Narración de referencia de larga duración | Drive: `8BM_Voice_V1_narracion_referencia_2min.flac` (lossless) y `_norm.mp3`; métricas en `../casting_v1/ronda_final/A_qwen_clon/` |
| Propuesta de integración en Studio | `docs/VOZ_8BM_INTEGRACION_PROPUESTA.md` (no implementada) |

**Política:** no cambiar de voz ni de motor automáticamente. Si la generación falla, detenerse y consultar.
