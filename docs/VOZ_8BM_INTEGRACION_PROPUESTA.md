# Propuesta técnica: integración de 8BM Voice V1 en Studio (NO implementada)
Estado: **PROPUESTA**. No se ha modificado ningún archivo de Studio. Para implementarla hace falta la autorización expresa del director.

## 1. Situación actual (verificada en el código)
- `studio/tts.py` define `VOICES` y `_ENGINES` (kokoro, piper) y `synthesize(text, voice) -> (audio, frases)`. Sintetiza frase por frase y devuelve marcas de tiempo que alimentan los subtítulos.
- `DEFAULT_VOICE = "kokoro:em_alex"`.
- Studio corre en el entorno principal. Qwen exige `transformers==4.57.3` y torch, y ocupa **≈12 GB de RAM**, así que no debe importarse en el proceso de Studio.

## 2. Diseño propuesto: motor `qwen8bm` como proceso aislado
```
studio/tts.py ──(subprocess / JSON)──> voz/runtime/qwen8bm_worker.py  (venv propio)
                                        ├─ carga Qwen3-TTS Base una vez
                                        ├─ voice_clone_prompt desde la referencia oficial (cacheado en disco)
                                        └─ devuelve WAV por frase + métricas
```
1. **Entrada nueva en `VOICES`:** `"8bm_voice_v1": {"engine": "qwen8bm", "manifest": "voz/8BM_Voice_V1/oficial/manifiesto_8BM_Voice_V1.json", "license": "Apache-2.0"}`.
2. **Motor `_synth_qwen8bm`:** invoca el worker con el intérprete del venv indicado en una variable de entorno o en la configuración (`VOZ8BM_PYTHON`). Le envía las frases en **texto para síntesis** y recibe el audio. **Los subtítulos siguen saliendo del texto científico.**
3. **Verificación al arrancar:** el worker comprueba el SHA-256 de la referencia, del texto y de los pesos frente al manifiesto. Si algo no coincide, **aborta con error** y no cambia de voz.
4. **Diccionario fonético:** se aplica antes de llamar al worker, como una capa separada (`voz/diccionario/*.json`), según `docs/DICCIONARIO_FONETICO.md`.
5. **Control de calidad por frase:** la similitud con la referencia (≥0,90 por frase y ≥0,93 de media), la velocidad en s/palabra y, de forma opcional, la ASR. Si una frase falla, se **reintenta con otra semilla un máximo de 2 veces** (la semilla queda registrada). Si sigue fallando, **se detiene y se informa. No hay fallback a Kokoro ni a Chatterbox.**
6. **Caché:** el audio por frase se guarda en caché con hash `(texto_síntesis, semilla, sha_pesos, sha_ref)`, de modo que una narración ya aprobada no vuelve a generarse. Es el mismo principio que la caché de planos de cine3d.
7. **Postproceso:** `loudnorm` a −16 LUFS en el ensamblado final. Se eliminan las cadenas FX actuales para esta voz.
8. **`DEFAULT_VOICE`** solo cambiará con una orden explícita del director. Las producciones anteriores conservan su voz registrada en `meta.json`.

## 3. Rendimiento esperado
- **CPU (este entorno):** ≈5,4 s de cómputo por segundo de audio. Una microclase de 2:30 tarda ≈14 min, frente a las 4-9 h del render 3D.
- **GPU:** no medido. Se verificará antes de declararlo.
- **Memoria:** 12 GB. El worker no debe correr a la vez que el render cine3d en este entorno de 15 GB, así que el orquestador los secuenciará.

## 4. Pruebas de aceptación propuestas (antes de usarla en producción)
1. Regenerar la narración de referencia de 2 min y confirmar una similitud media ≥0,93 respecto a la referencia.
2. Comprobar que los subtítulos conservan la nomenclatura científica cuando el diccionario está activo.
3. Fallo simulado (hash incorrecto): Studio debe detenerse sin cambiar de voz.
4. Revisar que los cambios no afectan a la caché de planos 3D ni a `storage.py`.

## 5. Archivos que se tocarían, cuando se autorice
- Se modificarían `studio/tts.py` (una entrada de voz y un motor) y `studio/voice.py`, solo si es necesario para pasar el texto de síntesis.
- Archivos nuevos: `voz/runtime/qwen8bm_worker.py` y `voz/diccionario/comun.json`.
- No se tocarían el motor cinematográfico ni `storage.py`.
