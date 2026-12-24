# VideoScope Studio

Software de producción audiovisual con ejecución local, código abierto y sin API de pago. BySP Studios es solo una marca de agua personal, desactivada por defecto. El motor médico BySP sigue completo en `/`.

## Empezar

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
| Montaje | Vídeo, diálogo, efectos, música y títulos; arrastrar, recortar, dividir, deshacer; proyectos v1, v2 y ZIP V8 | Una pista de vídeo |
| Voces | 16 voces locales disponibles (catálogo de 18), tiempos de fonema reales, visemas, pausas, respiraciones, dirección prosódica | La emoción es ritmo, pausa e intensidad, no un modelo emocional |
| Generar | Puente ComfyUI (Wan 2.1), lanzador Kaggle por consola, catálogo de modelos con licencia | ComfyUI no se ha validado en hardware real |
| Color | Exposición, contraste, saturación, temperatura, matiz, sombras, luces, viñeta, grano | Sin LUT ni curvas |
| Ciencia | Producir BioScenes del repositorio y añadirlas al montaje | La edición profunda sigue en el motor médico |
| IA | Anticristo u otra IA local propone cambios; otras IA editan el montaje por MCP. Guía: `docs/CONECTAR_IA.md` | Solo modelos de este equipo; no maneja actores, generación ni exportación |
| Exportar | 720p, 1080p, 4K; 24, 25, 30, 60 fps; horizontal y vertical; MP4, WebM, PNG; SRT; por plano, escena o todo | 4K probado desde la interfaz en 3840×2160 y 2160×3840 a 60 fps (30 fotogramas); lento en CPU |

El gesto sobre imagen fija deforma una fotografía para previsualizar. No es actuación.

## Exportación exacta

El navegador dibuja el fotograma *n* en *n/fps* y lo envía al servidor local, que lo pasa a FFmpeg. Un equipo lento tarda más, pero no pierde cuadros. El archivo solo se entrega si FFprobe cuenta los fotogramas pedidos y la decodificación completa no da errores. Sin motor local (GitHub Pages) solo hay grabación en tiempo real a 720p.

## Generar escenas en Kaggle

    python -m studio.generation.kaggle_lanzar claves projects/videoscope/escena_piloto.json --usuario TU_USUARIO
    python -m studio.generation.kaggle_lanzar video  projects/videoscope/escena_piloto.json --usuario TU_USUARIO

Los cuadernos son privados y usan la cuota gratuita. No envíes retratos ni voces privadas sin decidirlo expresamente. Licencias y elección de modelos: `docs/MODELOS.md`.

## Material privado

Actores en `~/.videoscope` (o `BYSP_PRIVATE`). El programa rechaza una carpeta dentro de un repositorio Git. Las salidas van a `output/`, que Git ignora.

## Pruebas

    python -m pytest tests -q -n 4 --dist loadfile
    pip install playwright; PYTHONPATH=. python tests/videoscope_e2e.py

La segunda exporta por la interfaz y mide el archivo: 240 fotogramas, cortes exactos y desfase de audio.

## Publicación

GitHub Pages: rama `Main`, carpeta `/docs`, dominio `studio.historiasclinicas.net`, Enforce HTTPS. Pages sirve toda la carpeta `docs`, incluida la documentación. Lo activa el propietario.
