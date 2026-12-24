# Modelos: licencias y decisión

Revisado el 24-12-2026 en las fichas y textos de licencia publicados en Hugging Face. No es asesoría jurídica. El registro que usa el programa está en `studio/generation/registro.py`; cambiar de modelo es cambiar una entrada y su ejecutor.

**Decisión: Wan 2.2 (Apache-2.0) para vídeo, FLUX.2 klein 4B (Apache-2.0) para fotogramas clave, MuseTalk 1.5 (MIT) para labios, Kokoro (Apache-2.0) para voz.**

| Modelo | Licencia | Explotación comercial | Motivo |
|---|---|---|---|
| Wan 2.1 / 2.2 | Apache-2.0 | Sí | Sin límite de territorio ni ingresos |
| FLUX.2 klein 4B | Apache-2.0 | Sí | Mantiene identidad con imágenes de referencia; 9,7 GB de VRAM medidos en T4 |
| MuseTalk 1.5 | MIT | Sí | Sus detectores auxiliares tienen restricciones: aquí se sustituyen por MediaPipe |
| Kokoro 82M | Apache-2.0 | Sí | Expone la duración de cada fonema |
| Piper | GPL-3.0 (motor) | Con condiciones | El audio es utilizable; distribuir el motor obliga a cumplir la GPL. Cada voz tiene su licencia |
| LatentSync 1.6 | OpenRAIL++ | Con condiciones | Restricciones de uso |
| LivePortrait | MIT | Con condiciones | Su detector InsightFace por defecto es solo no comercial |
| LTX-Video 0.9.7+ y LTX-2.x | Propias de Lightricks | Con condiciones | LTX-Video exige licencia de pago desde 10 M USD de ingresos anuales; el texto de LTX-2.x está pendiente de revisar |
| **MiniMax H3** | Community | **No recomendable** | Excluye UE, Reino Unido, Corea del Sur y EE. UU.; prohíbe mostrar allí los resultados y obliga a exhibir su marca |
| **HunyuanVideo 1.5** | Tencent Community | **No recomendable** | Excluye UE, Reino Unido y Corea del Sur, también para los resultados |
| Wav2Lip | Investigación | No | Entrenado con LRS2, uso no comercial (no revisado de nuevo en esta sesión) |

Un canal de YouTube se ve en todo el mundo: una licencia que prohíbe mostrar los resultados en la UE no sirve para publicarlo.
