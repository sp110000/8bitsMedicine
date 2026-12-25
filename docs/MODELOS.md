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

## Estado del arte revisado (24 y 25-12-2026)

Criterio: licencia que permita publicar en todo el mundo y que quepa en las 2 × T4 gratuitas de Kaggle.

| Necesidad | En uso | Candidatos | Qué se sabe |
|---|---|---|---|
| Actuación en vídeo | Kandinsky 6.0 Lite y Wan 2.2 5B | [FastWan 2.2 5B](https://huggingface.co/FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers), [Kandinsky 6.0 Lite](https://github.com/kandinskylab/kandinsky-6) | Wan: 76 min por plano a 1280×704 (medido). Kandinsky: 15 min a 864×480 (medido); conserva la cara en primeros planos, pero inventó una persona y duplicó un objeto en los de acción. FastWan ya cabe en la T4 (26 min por plano), pero saturó el color y cambió el decorado: descartado. **Decisión: Kandinsky para diálogos y reacciones, Wan para la acción** |
| Labios | MuseTalk 1.5 sobre el vídeo ya hecho | Kandinsky 6.0 Lite recibiendo la voz | Integrado: la boca se abre de 2 a 3 veces más mientras hay voz, pero la medición no demuestra que siga cada sílaba (con voces ajenas da correlaciones parecidas). Repaso con MuseTalk medido contra los fonemas en 3 diálogos: en 2 la boca encaja con su voz mejor que con cualquier otra (0,64 frente a 0,43 como máximo; 0,42 frente a 0,23); en el tercero no (0,20 frente a 0,35) |
| Voz con emoción | Kokoro | [Qwen3-TTS](https://arxiv.org/abs/2601.15621), [VoxCPM2](https://huggingface.co/openbmb/VoxCPM2) | Qwen3-TTS probado en CPU: tarda unas 8 veces la duración del audio. El mismo personaje pasó de 261 a 134 Hz entre dos frases; al clonar una voz fija quedó en 105–121 Hz, pero la entonación se aplanó de 11–13 a unos 6 semitonos. No mejora todavía a Kokoro. VoxCPM2, sin probar |
| Superresolución | Ninguna | [Kandinsky VSR 2.0](https://huggingface.co/kandinskylab/Kandinsky-6.0-VSR-2.0-distilled2steps-Diffusers), SeedVR2 | Sin probar |
| Control de cuerpo | Ninguno | [SCAIL-2](https://huggingface.co/zai-org/SCAIL-2), Wan 2.2 Animate, [LongCat Avatar 1.6](https://huggingface.co/meituan-longcat/LongCat-Video-Avatar-1.6) | Demasiado grandes para una T4 |

[LTX-2.5](https://ltx.io/model/license) es gratuito por debajo de cierto umbral de ingresos, pero prohíbe productos que compitan con su autor: riesgo para un editor de vídeo.

## Control de calidad automático

`studio/generation/control.py` usa YuNet (MIT) y SFace (Apache-2.0) en CPU. Cuenta caras, compara cada una con el retrato del personaje y mide nitidez, movimiento y cambios de cara. Elige la mejor toma y avisa en Producción. Necesita OpenCV y descarga 39 MB la primera vez.

No detecta manos deformes, lágrimas mal puestas ni errores de acción. En la primera novela señaló el plano con cuatro personas, pero no las lágrimas en la frente: hay que mirar cada imagen.
