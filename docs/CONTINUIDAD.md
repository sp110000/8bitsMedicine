# Continuidad de 8bitsMedicine Studios (entre IAs)

Actualizado: 2026-12-10 · Rama activa: `ccr-2fb3f87a-pvsg8a` (base `2f894a5`, V8.1.3)
Prompt maestro vigente: [`docs/PROMPT_MAESTRO.md`](PROMPT_MAESTRO_V8.2.md) (resumen; el texto íntegro lo conserva Santiago Polo, MD)

## Estado
- Serie oficial: **Embriología** (60 episodios, 13 unidades). Producción actual: **EP01 — Células germinales primordiales** (Modo G).
- Proyecto EP01: `projects/embriologia/ep01/` (proyecto.json, guion_medico.md, matriz_evidencia.json, referencias.json).
- Estado EP01: **Renderizado · entregado · pendiente de aprobación médica** (2026-12-11).
  - Render cine3d atlas, 2271 fotogramas, 30 fps, 75,7 s (cierre desde 73,9 s; voz termina 73,37 s), 6,73 s/fotograma en CPU, 3,9 h.
  - `video.mp4` (marca 8BM) SHA-256 550cac518c0b977d21958aa3ca190c12b515bf1af89329f154e24a87cdd72359 (40 280 878 B).
  - Master con marca v1.0 conservado: SHA-256 0e9b60a6322852201a42c179300bbfa7390795758c73b199664777a52331bdf0.
  - Drive: `8bitsMedicine/Embriología/U1 · GAMETOGÉNESIS/EP01 - Células germinales primordiales/v002_20261211 - Modo G (oficial)`
    (carpeta id 1utLxSAYpN2IG_Tx27dPz2EV1Gzows5TE): guion, matriz, referencias, proyecto, SRT, MP3, hoja de contacto, informes, manifest.
  - **Los MP4 (40 MB) NO están en Drive**: el conector de Drive limita a ~7 MB. Entregados por la conversación; el usuario los sube a
    Drive a mano o vía Colab (`storage.persist`). v001 de esa carpeta = prototipo anterior, no oficial.

## Capacidades verificadas en esta sesión
- cine3d + Kokoro (em_alex) funcionan fuera de Colab (Claude Code en la nube): `pip install -r requirements.txt`, `apt-get install libegl1`, `python tools/download_models.py kokoro` y `voices`.
- 41 pruebas (test_v81, test_v812, test_brand) aprobadas aquí.
- Recurso nuevo: entidad `allantois` (embrionaria, esquemática) en `studio/cine3d/library.py`.

## Decisiones científicas EP01
- No se afirma origen en el saco vitelino; especificación ~2.ª semana en amnios naciente/epiblasto posterior (evidencia en primates, Sasaki 2016).
- SCF–KIT rotulado como evidencia principalmente murina. Tumores extragonadales: «se propone».
- DOI de Tang 2015 (Cell) pendiente de verificar.

## Reglas de la serie
- Duración: la que exija el contenido, máximo 3 min (Shorts). Entrega: MP4 original sin recomprimir por la conversación + Drive privado (conector autorizado por el usuario).

## Identidad corporativa
- v1.1 (2026-12-11): marca de agua animada 8BM por defecto (`docs/MARCA.md`). Aprobada por Santiago Polo, MD (2026-12-11) como identidad predeterminada de todas las asignaturas y de los 60 episodios de Embriología.
- EP01: la marca se compone en ffmpeg sobre los PNG máster limpios → se puede rehacer con la marca nueva sin re-renderizar el 3D.

## EP01 — persistencia y revisión (2026-12-11)
- Partes (≤ 6,5 MB) de ambos MP4 y de `EP01_frames_master_y_voz.tar` (PNG máster por plano + voz WAV, 257 MB) subidas a
  `…/v002_20261211 - Modo G (oficial)/partes` con `manifiesto_partes.json`. Reensamblar en Colab: celda 1 (rama
  `ccr-2fb3f87a-pvsg8a`) → celda 1b (`carpeta` = EP01 · v002). Sin re-render.
- Defecto confirmado: el subtítulo grabado del plano 9 se corta a 3 líneas («sacrococcígea» no aparece). Propuesta de
  corrección (sólo plano 9) en `projects/embriologia/ep01/propuesta_correccion_plano9.json`, pendiente de aprobación.
- **Caché y marca**: la zona reservada de la marca entra en la huella de cada plano. Con la marca animada por defecto,
  las huellas del EP01 cambian (re-render completo). Para reutilizar la caché de un plan renderizado con la marca v1.0,
  el plan debe llevar `"brand": {"watermark": {"mode": "static"}}`; la marca 8BM se compone después sobre los PNG máster.

## Pendiente
1. Auditar el MP4 de EP01; persistir en Drive (conector de Google Drive o Colab).
2. Aprobación médica de Santiago Polo, MD. Luego EP02 — Teoría de los cromosomas y la herencia.

## 2026-12-11 · Revisión académica del Capítulo 01
- Nuevo modelo: capítulo = tema; microclases ≤3 min. Propuesta en `docs/capitulo01/PROPUESTA_CAPITULO01.md` (MC00 mapa + MC01-MC08).
- Fuentes leídas: Mamsen 2012 y Roelen 2022 (completo); Tang, Irie, Kobayashi, De Felici, Zhang (parcial). Libros: no accesibles, fragmentos solicitados.
- Voces de muestra en output/voces_femeninas (A original ia_femenina, B dora es-419, C Piper es_MX-claude). Pendiente de elección.
- ESPERANDO APROBACIÓN: sin render, sin EP02, sin cambios de motor.

## 2026-12-11 · Protocolo de preproducción (obligatorio)
- Ver `docs/PREPRODUCCION.md`: 7 fases con puerta de aprobación entre cada una. Registro de aprobaciones allí.
- Voz: casting ampliado "8BM Voice V1" (referencia artística: IA científica elegante; sin clonar a nadie). Sin servicios de pago; licencia compatible con monetización.
- Prohibido: re-render EP01, corregir plano 9, iniciar capítulo 02, modificar motor.

## 2026-12-11 · Fase 1 V2 y casting 8BM Voice V1
- `docs/capitulo01/PROPUESTA_CAPITULO01_V2.md`: 13 microclases + mapa (~36:36), prerrequisitos, justificación, delimitación con capítulos posteriores. Pendiente de aprobación.
- `docs/VOZ_8BM.md`: investigación de licencias, viabilidad (Qwen3-TTS en CPU: 11,9 GB, RTF ~5), casting A-F + B2 + R, pronunciación, estabilidad y procedimiento reproducible. Pendiente de que el director seleccione 2 candidatas.
- Artefactos: `voz/8BM_Voice_V1/casting_v1/` (Git); audio en `output/casting_v1/`; pesos en /home/user/hf_cache (NO en Git); venvs aislados /home/user/venv_voz y /home/user/venv_cb (Studio intacto).
- Contenedor efímero: si se reinicia, los venvs y pesos se reinstalan con `voz/8BM_Voice_V1/casting_v1/tools/*` + pesos_sha256.txt.

## 2026-12-11 · Ronda final de casting y V3 académica
- Narraciones de unos 2 min con A, E (Qwen Base, referencia fija) y F (Chatterbox LatAm) + prueba «mesenterio». Resultados en `docs/VOZ_8BM.md` (sección «Ronda final»). Pendiente: elección por escucha del director.
- `docs/DICCIONARIO_FONETICO.md` (propuesta, no implementada). `docs/capitulo01/PROPUESTA_CAPITULO01_V3.md` (contenido completo, 15 MC + mapa; incluye la MC15 de síntesis y autoevaluación).
- Drive: carpeta «8bitsMedicine/Identidad sonora · 8BM Voice V1» (referencias, MP3, configuraciones, documentos). Recuperación de pesos: `voz/8BM_Voice_V1/RECUPERACION.md`.

## 2026-12-11 · 8BM Voice V1 OFICIAL (voz A)
- El director seleccionó la voz A como «8BM Voice V1 — Official Scientific AI Voice». Motor: Qwen3-TTS Base con la referencia fija de A. La selección es artística; la pronunciación se aprueba por término durante la revisión de guiones.
- `voz/8BM_Voice_V1/oficial/`: referencia WAV + texto, manifiesto (modelo, revisiones, hashes, parámetros, postproceso, controles, licencias) y verificación de Drive (7/7 SHA-256 OK).
- Integración en Studio: solo propuesta (`docs/VOZ_8BM_INTEGRACION_PROPUESTA.md`). Prohibido cambiar de voz o de motor automáticamente.
- Académico: arquitectura V3 aprobada provisionalmente (MC00 + MC01-MC15; ahora Episodios 00-15). En curso: auditoría adicional y guiones de la Fase 2.

## Fase 2 · Guiones V1 (2026-12-11)
Auditoría `docs/capitulo01/AUDITORIA_CIENTIFICA_V1.md`; guiones `docs/capitulo01/guiones/guiones_mundo0-4.md` generados por `guiones_v1.py`. Pendiente: aprobación del director, banco de ~30 preguntas MC15 (Fase 2b), validación de pronunciaciones ⚑, fragmentos de libros de texto para los ⚑ de MC06/MC12.

## Filosofía documental (vigente desde 2026-12-11) — aplica a todas las asignaturas
Cada capítulo es UNA obra documental continua dividida en episodios verticales consecutivos (00 = prólogo). Jerarquía: 8bitsMedicine Studios → Asignatura → Capítulo → Episodios. Prohibido «Mundos» o divisiones equivalentes. Título: `<Capítulo> (NN/TT) — <título académico>`. Doble formato (Shorts + documental completo) desde planos maestros renderizados una vez. Voz única 8BM Voice V1. Normativa completa: `docs/BIBLIA_DOCUMENTAL_8BM.md`.

## Capítulo 01 · Guion V2 (2026-12-11)
Maestro `docs/capitulo01/guiones_v2/CAP01_GUION_DOCUMENTAL_MAESTRO_V2.md` (4545 palabras ≈ 38:12), episodios `guiones_v2/episodios/EP00-15_V2.md`, generador `guiones_v2.py` (reutiliza datos de V1). Pendiente: revisión del director; ⚑ de libros de texto (MC00 gónada/extremidades, MC06 topografía, MC12 impronta/enfermedades); pronunciaciones; decisión sobre ambiente sonoro.

## 2026-12-11 · Auditoría bibliográfica del Capítulo 01 y guion V3
- Langman: OCR de los fragmentos aportados. Larsen: capa de texto.
- Entregados: auditoría, matriz de contraste, informe de cobertura, guion V3 (maestro y 16 episodios), matriz de continuidad V3, registro de cambios V2→V3 e incertidumbres.
- V3: 4704 palabras (~39:32).
- **V3 no aprobada.** No hay render, ni integración de voz, ni cambios de motor, ni capítulo 02.

## 2026-12-11 · Revisión científica focalizada → guion V4 (candidata)
- El director aprueba el procedimiento de auditoría y mantiene provisionalmente los 16 episodios.
- Se corrigen la formación somática de la gónada, el ácido retinoico y CYP26B1 (ratón frente a cultivo humano), la integrina β1 (Anderson 1999), las medianas de Tang 2015 y el razonamiento sobre las cadenas simpáticas.
- Se añaden introducciones mínimas de prerrequisitos.
- EP15 pasa a ser una síntesis documental; las preguntas van a `BANCO_PREGUNTAS_CAP01_V4.md`.
- Total: 4595 palabras, ≈43:12 con pausas y cierre.
- Muestra de pronunciación con 8BM Voice V1 en `output/pron_v4/` y en Drive.
- No hay render, ni integración del motor vocal, ni cambios en Studio, ni capítulo 02.

## 2026-12-11 · Dictamen V4 → revisión menor V4.1 e inicio de la planificación artística
- El director aprueba la estructura académica, narrativa, curricular y documental (16 episodios). La aprobación científica definitiva queda condicionada a la V4.1, entregada en `capitulo01/guiones_v4_1/`.
- Total V4.1: 4601 palabras, ≈43:18 estimados.
- Planificación artística, en `capitulo01/direccion_artistica/`: Biblia visual, inventario de modelos maestros, storyboard del EP00, viabilidad técnica, dirección sonora y matriz de continuidad visual. **No aprobada.**
- No hay render, ni narraciones definitivas, ni modelos nuevos, ni cambios de motor, ni capítulo 02.

## 2026-12-11 · V4.1.1 y Fase A
- **Guion vigente candidato:** V4.1.1 (`docs/capitulo01/guiones_v4_1_1/`). Las versiones previas no se modifican.
- **Embrión maestro:** CS16, 10 mm de longitud máxima. Ya no es CS15-16.
- **Latido:** contracción a ≈150 lpm en tiempo real. No es luz.
- **CGP:** durazno exclusivo (aprobado conceptualmente); C-1 representa un linaje.
- **Código:** rama `ccr-2fb3f87a-pvsg8a-fase-a`; `studio/evidence.py` es transversal.
