# 8BM Voice V1 — Investigación, casting y reproducibilidad
Estado: **CASTING (Fase 3)**. Ninguna voz está aprobada. Ningún motor nuevo está integrado en Studio.
Fecha: 2026-12-11. Entorno: Claude Code, 4 núcleos de CPU, 15 GB de RAM, sin GPU.
Artefactos: `voz/8BM_Voice_V1/casting_v1/` (en Git: configuraciones, scripts, métricas, hashes y el WAV semilla) y `output/casting_v1/` (fuera de Git: WAV originales, WAV normalizados y MP3). Los pesos se guardan en `/home/user/hf_cache`, **nunca en GitHub**.

Referencia artística: una IA científica elegante y serena. **No se ha clonado ninguna actriz ni ningún audio de terceros.** La identidad se crea desde texto (VoiceDesign) y las réplicas usan como referencia nuestra propia muestra A.

---

## 1. Investigación comparativa de motores (licencias verificadas en la fuente)
"Verificada" significa que leí el archivo LICENSE o la ficha del modelo en el repositorio oficial el 2026-12-11.

| Motor | Licencia del código | Licencia de los pesos | ¿Uso comercial? | Español latino | Diseño de voz por texto | Estado |
|---|---|---|---|---|---|---|
| **Qwen3-TTS 1.7B VoiceDesign / Base** (Alibaba Qwen) | Apache-2.0 (LICENSE en GitHub QwenLM/Qwen3-TTS) | Apache-2.0 (ficha en HF; el repo de pesos no incluye archivo LICENSE) | **Sí** | Español sí; el acento se pide en la instrucción | **Sí** | **Probado** |
| **Chatterbox Multilingual es-mx-latam** (Resemble AI) | MIT (LICENSE en GitHub) | MIT (ficha en HF); ajuste dedicado a es-419/es-MX | **Sí** | **Sí, ajuste oficial** | No; necesita una voz de referencia | **Probado** |
| Kokoro-82M | Apache-2.0 | Apache-2.0 | Sí | Solo voces de España (`ef_dora`) | No | En uso (referencia R) |
| Piper `es_MX-claude-high` | MIT | Dataset declarado Apache-2.0 | Sí | Sí | No | Probado en la ronda anterior; menos natural |
| CosyVoice2/3 0.5B (FunAudioLLM) | Apache-2.0 | Apache-2.0 | Sí | Español sí | Instrucciones parciales | **No probado**; candidato para la ronda 2 si hace falta |
| F5-TTS | MIT | **CC-BY-NC-4.0** | **No** | — | — | Descartado por licencia |
| XTTS-v2 (Coqui) | MPL | **Coqui Public Model License (no comercial)** | **No** | — | — | Descartado |
| Spark-TTS 0.5B | — | **CC-BY-NC-SA-4.0** | **No** | No | — | Descartado |
| Llasa-1B multilingüe | — | **CC-BY-NC-4.0** | **No** | — | — | Descartado |
| IndexTTS-2 (bilibili) | — | Licencia propia de bilibili (acuerdo de uso) | Con condiciones | Solo inglés/chino | — | Descartado |
| Orpheus 3B es/it (Canopy) | — | Apache-2.0, pero el modelo tiene acceso restringido ("research release") | Dudoso | Sí | No | No probado: requiere cuenta |
| VibeVoice 1.5B, Dia 1.6B | MIT / Apache-2.0 | igual | Sí | **No** (inglés/chino) | — | Descartados por idioma |

**Advertencias legales:**
- Chatterbox inserta en todo audio generado una **marca de agua imperceptible (Perth)**. No afecta a la escucha, pero conviene conocerla.
- La voz de referencia de la demo oficial de Chatterbox (`es_mx_f1.wav`) **no se usó**, porque su licencia no está declarada.
- Las licencias de pesos pueden cambiar entre versiones: conviene volver a verificarlas al integrar el motor.

## 2. Viabilidad técnica (mediciones reales)
| Motor | Carga | RAM máx. (RSS) | Tiempo por muestra de unos 20 s | Factor de tiempo real | Resultado |
|---|---|---|---|---|---|
| Qwen3-TTS 1.7B VoiceDesign (CPU, fp32) | 3-5 s | **11,9 GB** | 83-121 s | 4,5-6,2× | **Viable** en este entorno, con poco margen (15 GB) |
| Qwen3-TTS 1.7B Base (clonación) | 4 s | 11,8 GB | 67-173 s | 4,9-5,3× | Viable |
| Chatterbox es-mx-latam (CPU) | 8-16 s | **7,1 GB** | 45-141 s | 3,3-4,2× | Viable |
| Kokoro (referencia) | <1 s | <1 GB | 9 s | ~0,6× | Viable |

- **Narración de 2 minutos en CPU:** unos 10-12 min con Qwen y unos 8 min con Chatterbox. Es aceptable, porque la voz no es el cuello de botella; el render 3D tarda horas.
- **Colab T4 y equipo con GPU:** se espera un factor de tiempo real inferior a 1 con bf16. **No está verificado**; habrá que medirlo cuando se use. En una GPU de 16 GB cabe sin problema.
- **Aislamiento:** cada motor tiene su propio entorno virtual (`/home/user/venv_voz` para Qwen, con transformers 4.57.3; `/home/user/venv_cb` para Chatterbox, con transformers 4.46.3). **El entorno de Studio no se tocó.**

## 3. Casting — el mismo texto en todas las muestras
Texto: «Las células germinales primordiales constituyen los precursores del linaje germinal. Durante el desarrollo embrionario, experimentan procesos de especificación, migración y reprogramación epigenética que permiten establecer las bases celulares de la reproducción humana».

**Columnas de métricas:**
- **F0:** tono medio de la voz en hercios.
- **Error ASR:** porcentaje de palabras que un reconocedor automático (Whisper small) transcribe distinto del texto. Es una aproximación de inteligibilidad, **no sustituye su oído**.
- **Similitud con A:** similitud de timbre medida con el codificador de voz de Chatterbox, en una escala hasta 1.

| Id | Motor / método | Instrucción o referencia | Semilla | Duración | F0 mediana (p10-p90) | Error ASR | Similitud con A |
|---|---|---|---|---|---|---|---|
| **A** · IA científica | Qwen VoiceDesign | Su descripción literal | 8 | 19,8 s | 183 Hz (151-222) | 3 % ("inaje") | 1,000 |
| B · Narradora cinematográfica | Qwen VoiceDesign | "cinematic narrator… Deep" | 8 | 19,7 s | **98 Hz** (79-137) | 0 % | 0,659 |
| **B2** · Narradora cinematográfica femenina | Qwen VoiceDesign | Instrucción corregida con "adult woman, female voice" | 8 | 19,8 s | 217 Hz | 3 % | 0,879 |
| C · Docente universitaria | Qwen VoiceDesign | "university medical professor" | 8 | 20,0 s | 218 Hz (140-310) | 6 % ("embryónomo") | 0,830 |
| D · Futurista elegante | Qwen VoiceDesign | "elegant futuristic onboard AI… fully human-sounding" | 8 | 17,8 s | 187 Hz | 6 % ("terminales") | 0,897 |
| E · Científica cálida | Qwen VoiceDesign | "warm, empathetic female scientist" | 8 | 18,2 s | 190 Hz | 3 % | 0,923 |
| **F** · Mejor alternativa | **Chatterbox es-mx-latam** (otra tecnología) | Referencia: **A** (voz propia), exaggeration 0.4, temperature 0.7, cfg 0.5 | 8 | 17,1 s | 187 Hz | 9 % ("la programación") | 0,959 |
| R · `ia_femenina` original | Kokoro `ef_dora`, speed 0.97, FX "ia" | Recuperada de `studio/tts.py` (commits 632cd8c, 7f7b316) | — | 16,5 s | 169 Hz | 0 % | 0,707 |

**Observaciones:**
- **B no cumple el perfil** (98 Hz es un registro masculino o muy grave): el modelo priorizó "Deep" sobre "female". Lo conservo como evidencia de ese riesgo; B2 es la corrección.
- **Ninguna muestra se aceleró ni se recortó.** Las duraciones son las naturales.
- **Postproceso único, igual para todas:** normalización de volumen en dos pasadas (ffmpeg loudnorm) a −16 LUFS, pico real ≤ −1,5 dBFS y 48 kHz; después MP3 a 192 kbps. Sin ecualización, reverberación ni efectos. La única excepción es R, que conserva su FX "ia" original. Resultado medido: −16,0 ± 0,1 LUFS en todas (R −16,4).
- **Diversidad tecnológica:** 5 muestras de Qwen (cada una con una identidad distinta, creada por instrucción), 1 de Chatterbox y 1 de Kokoro. No incluí Piper porque en la ronda anterior quedó por debajo en naturalidad.

## 4. Evaluación de pronunciación médica
**Texto científico** (el que irá en los subtítulos): «… cruzan el mesenterio dorsal … región sacrococcígea … reprogramación epigenética con pérdida de la metilación del ADN. SOX17 y PRDM1 especifican el linaje, junto con TFAP2C, tras la señal BMP. KIT y KITLG sostienen su supervivencia, y CXCL12 y CXCR4 guían la migración.»

**Texto adaptado para síntesis** (solo para el motor; nunca se muestra en pantalla): «… del A De Ene. Sox diecisiete y pe erre de eme uno … te efe a pe dos ce … be eme pe. Kit y kit ele ge … ce equis ce ele doce y ce equis ce erre cuatro …»

Ambos están en `textos.json`. **Regla:** los subtítulos usan siempre el texto científico; el motor recibe el texto adaptado.

Transcripción de Whisper, que es aproximada y no sustituye su escucha:

| Prueba | Mesenterio | Sacrococcígea | SOX17 / PRDM1 / TFAP2C | BMP | KIT / KITLG | CXCL12 / CXCR4 |
|---|---|---|---|---|---|---|
| Qwen diseño, texto científico | "mesentero" ⚠ | "sacrocoxigia" ✓ aprox. | Sox-17 ✓ / PRDM-1 ✓ / "TAFAP-2C" ⚠ | "BAMP" ✗ | "GET-IKI / CAT-LAE" ✗ | "CX-6L-L12" ⚠ |
| Qwen diseño, texto adaptado | "mesentero" ⚠ | ✓ aprox. | ✓ / "PR de M1" ✓ / "TfAP-12" ⚠ | ✓ | ✓ / "Kit-LG" ✓ | ✓ |
| Qwen clon de A, texto científico | "mesentero" ⚠ | "sacrocoxilla" ⚠ | ✓ / ✓ / "TFAP-12" ⚠ | ✓ | ✓ / ⚠ | ✓ |
| Qwen clon de A, texto adaptado | "mes entero" ⚠ | ⚠ | ✓ / ✓ / "TFAP2CE" ✓ | ✓ | ⚠ | ✓ |
| Chatterbox, texto científico | "mesentero" ⚠ | ✓ aprox. | ✓ / ✓ / ⚠ | ✓ | ✓ | **✗ bucle de letras (falla grave)** |
| Chatterbox, texto adaptado | "mesentero" ⚠ | ✓ aprox. | ✓ / ✓ / ⚠ | ✓ | ✓ | **✗ repite "CXCL12" tres veces (alucinación)** |

**Conclusiones provisionales:**
1. **El texto adaptado es necesario** para siglas (BMP, KITLG, CXCL12) en los dos motores. Para producción se propone un **diccionario fonético versionado** (`sigla → pronunciación`) que se aplique automáticamente, de modo que los subtítulos no cambien.
2. "Mesenterio" se transcribe como "mesentero" en todos los casos. Puede ser un error del reconocedor (la sílaba "-rio" átona) o de la voz. **Hace falta su oído.** Si es de la voz, se resuelve en el diccionario ("mesentério").
3. **Chatterbox se vuelve inestable con cadenas de siglas** (bucles y repeticiones). Es un riesgo de producción: cada narración necesitaría control automático.

## 5. Estabilidad de la identidad
Similitud de timbre frente a la muestra A (1,0 = idéntica; entre voces femeninas distintas suele quedar por debajo de 0,85):

| Método | Texto distinto (estabilidad) | Pronunciación (científico / adaptado) | Mismo texto que el casting |
|---|---|---|---|
| Qwen VoiceDesign, misma instrucción y semilla | 0,948 | 0,916 / 0,939 | — |
| **Qwen Base clonando A** | **0,953** | **0,973 / 0,962** | **0,976** |
| Chatterbox con referencia A | 0,950 | 0,943 / 0,937 | 0,959 |

**Hallazgos:**
- Repetir la instrucción con la misma semilla **no garantiza la misma voz**: la identidad deriva con el texto (0,92-0,95).
- Fijar la identidad como **audio de referencia** y clonarla con Qwen Base es lo más estable (0,95-0,98).
- Aun así, la semilla no garantiza resultados idénticos entre versiones de librerías, CPU frente a GPU o fp32 frente a bf16.

## 6. Procedimiento reproducible propuesto para 8BM Voice V1
1. **Ancla de identidad:** la voz aprobada se congela como **WAV semilla** (para A: `voz/8BM_Voice_V1/casting_v1/referencias/A_semilla_identidad.wav`, en Git) con su transcripción exacta, su SHA-256 y la instrucción que la creó.
2. **Generación de narraciones:** siempre con **Qwen3-TTS Base** en modo clonación (`ref_audio` = WAV semilla, `ref_text` = su transcripción). Ya no se usa VoiceDesign después del casting.
3. **Versiones congeladas:**
   - qwen-tts 0.1.1, transformers 4.57.3, torch 2.15.0.
   - Pesos con el SHA-256 de `pesos_sha256.txt` (Base `38fc7fc5…`, tokenizer `836b7b35…`).
   - Revisión de Hugging Face fijada (Base `fd4b2543…`, VoiceDesign `5ecdb673…`).
4. **Control automático por narración:** similitud con la semilla ≥ 0,93, error ASR sobre el texto científico ≤ 5 % (excluyendo siglas), F0 mediana entre 165 y 215 Hz, y −16 LUFS. Si un segmento no cumple, se regenera con otra semilla y queda registrado.
5. **Diccionario fonético** versionado, aplicado antes de sintetizar; los subtítulos salen del texto científico.
6. **Cambio de dispositivo (Colab o GPU):** antes de producir, se regenera la frase de estabilidad y se compara con la semilla; tiene que alcanzar ≥ 0,93.
7. **Copia de seguridad:** el WAV semilla y este documento se subirán también a Drive cuando se apruebe la voz.

## 7. Recomendación técnica y artística
- **Motor principal: Qwen3-TTS.**
  - Es el único que **diseña** una identidad original desde texto. Así se cumple "sin clonar a ninguna actriz".
  - Licencia Apache-2.0, apta para monetizar.
  - Pronuncia la terminología médica mejor que Chatterbox y no muestra bucles.
  - Con el flujo VoiceDesign → semilla → Base, la estabilidad es la más alta medida (0,95-0,98).
  - Su costo es alto: 12 GB de RAM y unas 5 veces el tiempo real en CPU.
- **Chatterbox es-mx-latam** queda como **segunda tecnología**. Su acento latino viene ajustado de fábrica, pero muestra inestabilidad con siglas e inserta marca de agua.
- **Candidatas para la ronda de 2 minutos, según las métricas** (la decisión artística es suya):
  1. **A · IA científica:** responde a la descripción original, con tono medio (183 Hz) y registro amplio pero controlado. Es la que mejor encarna "IA científica elegante" sobre el papel.
  2. **E · Científica cálida**, o **F** si prefiere el acento latino que aporta Chatterbox sobre la identidad A.
  - D y C tienen más errores de transcripción. B queda descartada (registro masculino) y B2 tiene un tono más agudo (217 Hz) que el "medio-grave" pedido.
- **Lo que no puedo evaluar:** calidez, textura aterciopelada, credibilidad de "IA futurista" y acento latinoamericano real. Las métricas solo filtran; **la elección es exclusivamente suya, por escucha.**

## 8. Próximo paso (pendiente de su selección)
Usted elige 2 candidatas → genero con cada una la misma narración médica de unos 2 minutos, con el flujo del §6 y el diccionario fonético → usted escucha → aprueba 8BM Voice V1 → solo entonces se integra en Studio.

---

# Ronda final de casting — narración de unos 2 minutos (2026-12-11)
Candidatas autorizadas por el director: **A** (IA científica), **E** (científica cálida) y **F** (Chatterbox, español latinoamericano).

**Guion:** `output/casting_v1/final/guion_2min.json`, 300 palabras en 6 párrafos y 18 frases. Recorre especificación (BMP, SOX17, PRDM1/BLIMP1, TFAP2C), ruta migratoria, KIT/KITLG, CXCL12/CXCR4, apoptosis, metilación del ADN con cifras, impronta y correlación tumoral presentada como hipótesis. Es idéntico para las tres voces.

**Procedimiento:**
- **A y E:** Qwen3-TTS **Base**, clonación con referencia fija (el WAV del casting y su transcripción exacta). Se genera **frase a frase**, con semilla = 100 + número de frase.
- **F:** Chatterbox es-mx-latam con referencia A, exaggeration 0.4, temperature 0.7, cfg 0.5, la misma semilla.
- **Montaje:** pausas de 0,38 s entre frases y 0,85 s entre párrafos; sin aceleración.
- **Siglas:** el sintetizador recibe el texto adaptado (sustituciones en `sintesis_reemplazos`); el texto científico se conserva aparte.
- **Postproceso:** solo normalización a −16 LUFS y pico real de −1,5 dBFS.

| Métrica | A · Qwen Base (ref. A) | E · Qwen Base (ref. E) | F · Chatterbox LatAm (ref. A) |
|---|---|---|---|
| Duración | 2:31 | 2:27 | 2:15 |
| Ritmo | 119 palabras/min | 122 palabras/min | 133 palabras/min |
| Tiempo de generación en CPU | 13,7 min | 12,8 min | 7,9 min |
| RAM máxima | 11,8 GB | 11,8 GB | 6,8 GB |
| Similitud de timbre con la referencia: mínima / media | 0,909 / 0,947 | **0,931 / 0,966** | 0,865 / 0,930 |
| F0 (mediana por frase, rango) | 167-194 Hz | 180-201 Hz | 175-187 Hz |
| Concordancia ASR (Whisper medium) con el guion por frase: mínima / media | 0,99 / 0,999 | 0,98 / 0,998 | 0,99 / 0,999 |
| Repeticiones, omisiones, bucles | **No detectados** | **No detectados** | **No detectados** (con texto adaptado; con siglas literales hubo bucles en la ronda anterior) |
| Incidencias puntuales | — | — | El ASR oyó «crestas **conadales**» en las dos pruebas: posible /g/ débil, **verificar por escucha**. Tres frases con similitud < 0,90 (deriva de timbre) |

**Interpretación:**
- **E** es la más estable en timbre a lo largo de 2 minutos.
- **A** muestra una variación algo mayor, aunque dentro de lo aceptable.
- **F** es la más rápida de generar y la de ritmo más ágil, pero también la menos estable en timbre: es la única que baja de 0,90.
- Ninguna métrica mide naturalidad, autoridad, elegancia, acento, personalidad futurista ni fatiga auditiva. **Esos criterios se deciden por escucha del director.**

## Prueba específica: «mesenterio»
Seis enunciados: la palabra aislada; «mesenterio dorsal»; tres frases médicas; y «Mesentério dorsal» con tilde forzada como variante de control. Las voces son A, E y F.

Para separar errores del ASR de errores del sintetizador se compararon tres transcriptores:
- Whisper small;
- Whisper medium;
- Whisper medium con un sesgo de vocabulario ("prompt" que contiene la palabra).

| Voz | Whisper small | Whisper medium (sin sesgo) | Whisper medium con sesgo |
|---|---|---|---|
| A | «mesentero» 3 de 6, «Me senterio», «Mesa Enterio» | **mesenterio 6/6** | 6/6 |
| E | «mesentero»/«mes entero»/«Mecenterio» | mesenterio 5/6 («mes entero» en 1) | 6/6 |
| F | «mesentero», «mes anterior», «mesenteria» | mesenterio 4/6 («mesentereo» en 2) | 6/6 |

**Conclusión:**
- El «mesentero» de la ronda anterior se debía **principalmente al ASR pequeño**: el modelo medium, sin ayuda, transcribe «mesenterio» en 15 de 18 casos.
- Los restos («mes entero» en E; «mesentereo» en F) sugieren, como mucho, una **i átona breve**. No son una sustitución de fonema.
- El sesgo de vocabulario corrige todos los casos. Eso indica que el audio es compatible con la palabra correcta, pero **no prueba** que la pronunciación sea perfecta.
- **Dictamen final: su escucha.** Si percibe «mesentero», la entrada del diccionario sería «me·sen·TÉ·rio» con la grafía de síntesis «mesentério»; la sexta frase de la prueba ya permite comparar.

Archivos: `output/casting_v1/final/` (WAV por frase, narración completa, `config_narracion.json` y `evaluacion.json`), MP3 normalizados en `final/mp3/`.
