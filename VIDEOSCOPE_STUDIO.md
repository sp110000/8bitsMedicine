# VideoScope Studio

Software de producción audiovisual con ejecución local, código abierto y sin API de pago. BySP Studios es solo una marca de agua personal, desactivada por defecto. El motor médico BySP sigue completo en `/`.

## Sin instalar nada

`https://studio.historiasclinicas.net` ya monta, pone voces y exporta por sí sola. Todo ocurre en el navegador: ni vídeos, ni guion, ni voces se envían a ningún servidor.

| En la web | Cómo funciona | Límite |
|---|---|---|
| Voces | 11 voces Kokoro en español latino con tiempos de fonema. La primera vez descarga 92 MB de Hugging Face | Sin acento de España. En la máquina de pruebas, unos 6 s para 2 s de voz, contando la carga del modelo |
| Exportación exacta | Fotograma a fotograma con WebCodecs, MP4 (H.264) o WebM (VP9), 720p a 4K. El archivo se relee y se cuentan sus fotogramas | Hace falta un navegador con WebCodecs (Chrome, Edge). Si no incluye AAC, el MP4 lleva audio Opus y se avisa. La secuencia PNG pide el motor |
| Proyectos | Se guardan solos en el navegador y se recuperan al volver | Borrar los datos del navegador los borra: descarga una copia con «Guardar» |

El motor en tu equipo añade agentes, actores, ciencia, voces de España y exportación con FFmpeg.

## Con el motor

    python -m venv .venv && . .venv/bin/activate
    pip install -r requirements.txt
    python tools/download_models.py          # voces, 0,5 GB, con huella verificada
    python -m studio serve --host 127.0.0.1 --port 8000

Hace falta FFmpeg. Abre el enlace `http://127.0.0.1:8000/videoscope/#token=…` que imprime el servidor: el motor queda conectado. En un Mac Intel usa Python 3.10–3.12.

## Qué hace hoy cada módulo

| Módulo | Implementado y probado | Límite |
|---|---|---|
| Guion | Importar texto, desglosar en planos, reparto de voces, storyboard PNG | No escribe el guion |
| Actores | Ficha persistente, referencias sin metadatos, autorización por proyecto, historial, voz | Sin esqueleto ni biblioteca de movimientos |
| Montaje | Vídeo, imagen o vídeo superpuesto, diálogo, efectos, música y títulos con posición y tamaño; velocidad y sonido original del clip; recorte por los dos lados, imán, ondas, dividir, deshacer; arrastrar archivos, buscador de acciones (Ctrl+K), atajos, tema claro; proyectos v1, v2 y ZIP V8 | Una pista de vídeo principal y una superpuesta. El vídeo superpuesto no suena. Cambiar la velocidad cambia el tono |
| Novelas | De una historia a planos, voces, imágenes, actuación en vídeo, labios, música y montaje; episodio horizontal y corto vertical. Guía: `docs/NOVELAS.md` | Imágenes y vídeo necesitan tu cuenta gratuita de Kaggle. Estado de cada etapa en la guía |
| Voces | 16 voces locales disponibles (catálogo de 18), tiempos de fonema reales, visemas, pausas, respiraciones, dirección prosódica | La emoción es ritmo, pausa e intensidad, no un modelo emocional |
| Generar | Puente ComfyUI (Wan 2.1), lanzador Kaggle por consola, catálogo de modelos con licencia | ComfyUI no se ha validado en hardware real |
| Color | Siete estilos de partida; exposición, contraste, saturación, temperatura, matiz, sombras, luces, viñeta, grano | Sin LUT ni curvas |
| Ciencia | Producir BioScenes del repositorio y añadirlas al montaje | La edición profunda sigue en el motor médico |
| IA | Anticristo u otra IA local propone cambios; otras IA editan y exportan por MCP mientras las ves: autor, imagen de cada paso, permiso cambio a cambio, pausa y deshacer; progreso de los vídeos del motor. Guía: `docs/CONECTAR_IA.md` | Tu asistente local solo usa modelos de este equipo; los agentes no manejan actores ni ComfyUI |
| Exportar | 720p, 1080p, 4K; 24, 25, 30, 60 fps; horizontal y vertical; MP4, WebM, PNG; SRT; por plano, escena o todo | 4K probado desde la interfaz en 3840×2160 y 2160×3840 a 60 fps (30 fotogramas); lento en CPU |

El gesto sobre imagen fija deforma una fotografía para previsualizar. No es actuación.

## Exportación exacta

El navegador dibuja el fotograma *n* en *n/fps* y lo envía al servidor local, que lo pasa a FFmpeg. Un equipo lento tarda más, pero no pierde cuadros. El archivo solo se entrega si FFprobe cuenta los fotogramas pedidos y la decodificación completa no da errores. Los clips de vídeo se descodifican por marca de tiempo, porque el reproductor del navegador puede repetir fotogramas al saltar. Sin motor, el mismo dibujo va a WebCodecs. Mezcla, atenuación de música (9 dB) y −16 LUFS siguen el mismo criterio en ambos casos.

## Generar escenas en Kaggle

    python -m studio.generation.kaggle_lanzar claves projects/videoscope/escena_piloto.json --usuario TU_USUARIO
    python -m studio.generation.kaggle_lanzar video  projects/videoscope/escena_piloto.json --usuario TU_USUARIO

Los cuadernos son privados y usan la cuota gratuita. No envíes retratos ni voces privadas sin decidirlo expresamente. Licencias y elección de modelos: `docs/MODELOS.md`.

## Material privado

Actores en `~/.videoscope` (o `BYSP_PRIVATE`). El programa rechaza una carpeta dentro de un repositorio Git. Las salidas van a `output/`, que Git ignora.

## Pruebas

    python -m pytest tests -q -n 4 --dist loadfile
    pip install playwright; PYTHONPATH=. python tests/videoscope_e2e.py

    PYTHONPATH=. python tests/videoscope_web_e2e.py    # la web sola, sin motor

La segunda exporta por la interfaz y mide el archivo: 240 fotogramas, cortes exactos y desfase de audio.

## Componentes incluidos en la web

mediabunny (MPL-2.0), onnxruntime-web (MIT), iconos Lucide (ISC) y tipografía Archivo (OFL-1.1), con sus licencias en `docs/vendor` y `docs/fonts`. Kokoro-82M es Apache-2.0. La conversión de español a fonemas (`docs/lib/fonemas.js`) es propia: coincide con eSpeak NG en el 95 % de 3000 palabras del proyecto y evita incorporar código GPL.

## Publicación

GitHub Pages: rama `Main`, carpeta `/docs`, dominio `studio.historiasclinicas.net`, Enforce HTTPS. Pages sirve toda la carpeta `docs`, incluida la documentación. Lo activa el propietario.
