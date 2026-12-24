# VideoScope Studio

Editor web en docs/index.html, docs/estudio.js y docs/studio.png. El servidor anterior conserva su portada. BySP Studios es una marca de agua personal opcional, desactivada al iniciar y al abrir un proyecto.

## Publicación por el propietario

En Settings → Pages selecciona Deploy from a branch, rama ccr-1b54ca19-wp4dvd, carpeta /docs y Save. En Custom domain guarda studio.historiasclinicas.net y activa Enforce HTTPS cuando GitHub emita el certificado. El CNAME DNS de studio apunta a sp110000.github.io. Este método sirve todo docs, incluida la documentación pública. No añadas material privado. El dominio no debe quedar asignado a otro sitio de Pages.

## Modo local

Con las dependencias del motor preparadas ejecuta desde la raíz:

    python -m studio serve --host 127.0.0.1 --port 8000

Abre http://127.0.0.1:8000/videoscope/ y copia solo el valor del token que imprime el servidor en Voces del motor local. Consulta las voces, selecciona un plano con texto y genera el diálogo. Se reemplaza su audio. La síntesis requiere los modelos y FFmpeg. La respuesta WAV usa sincronía por volumen. El importador V8 admite tiempos de fonemas. No publiques tokens ni el directorio de salidas.

Pages permite montar, guardar JSON e importar medios. No ejecuta Python. ComfyUI es opcional y requiere un servicio local con modelos compatibles y permisos de origen específicos. El navegador puede restringir el acceso desde HTTPS a localhost. Para trabajar con material privado usa el modo local. Las referencias enviadas a ComfyUI pueden quedar en su carpeta de entradas.

## Prueba

Instalar Playwright para Python y Chromium en el entorno de desarrollo. Desde la raíz ejecutar:

    node --check docs/estudio.js
    PYTHONPATH=. python tests/videoscope_smoke.py

La prueba comprueba el catálogo y la autenticación, no sintetiza audio ni ejecuta Wan. La grabación en tiempo real puede perder fotogramas. Las dos primeras prioridades de desarrollo son la exportación determinista y la validación del motor en hardware real.
