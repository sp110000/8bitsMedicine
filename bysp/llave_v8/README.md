# BySP Studios · La llave V8

Cortometraje de 410 segundos en 16:9. El reproductor final usa H.264 y AAC, 1280 × 720 a 24 fps. El proyecto privado se entrega por separado. No subir a Git los retratos, láminas, máscaras, diálogos ni datos del reparto.

## Renderizar el montaje existente

En una carpeta de trabajo privada, descomprimir el proyecto. Definir SRC como la ruta absoluta del directorio que contiene estos programas. Usar Python 3.12 con numpy, scipy, soundfile, opencv-python-headless, moderngl, EGL, FFmpeg con libass y la fuente Nimbus Sans Narrow. Las órdenes escriben los resultados en la carpeta actual y reemplazan la versión anterior si existe.

    python "$SRC/check.py"
    OPENBLAS_NUM_THREADS=1 LP_NUM_THREADS=4 python "$SRC/render.py"
    python "$SRC/check.py" La-Llave-V8.mp4

El archivo scene8/montaje.json tiene un registro por plano. El campo shot identifica una de 36 composiciones en nueve láminas de cuatro vistas. El intervalo start a end y el inicio voice se expresan en segundos. Los eventos fonéticos tienen tiempo relativo al comienzo de la voz. Las máscaras, puntos de control y WAV ya se incluyen en la entrega. No hace falta volver a sintetizar las voces para renderizar.

## Modificar las tomas

La carpeta scene8/voices guarda parejas WAV y JSON numeradas desde cero. En guion.txt cada línea tiene un número de composición, una letra de reparto y las palabras. Si se modifica el diálogo, apartar los dos archivos asociados antes de regenerar la toma. Si cambia el orden, mantener los índices alineados. El mezclador incluye indicaciones musicales y efectos escritos para 117 planos. Al añadir o retirar líneas hay que ajustar esas posiciones.

Para generar voces se usaron piper-tts 1.9.2, onnx y onnxruntime con los modelos locales es_ES-sharvard-medium, es_ES-davefx-medium y es_AR-daniela-high y sus configuraciones .onnx.json. Revisar términos de uso de cada voz antes de su distribución. Los grafos deben exponer un único nodo Ceil de duración. El lanzador offline.py usa libseccomp en Linux y deniega la apertura de sockets al proceso hijo. El programa falla si no puede activar la restricción. Usar las bibliotecas y los modelos solo en un entorno de confianza.

    python "$SRC/offline.py" "$SRC/voice.py"
    python "$SRC/mix.py"
    python "$SRC/check.py"

Para cambiar las láminas se necesitan también yunet.onnx de OpenCV Zoo y u2netp.onnx locales en el directorio de trabajo. Recalibrar las posiciones de articulación y contacto en perform.py si se cambia la composición.

    python "$SRC/offline.py" "$SRC/prepare.py"

## Alcance del motor

El sombreador usa geometría de profundidad aproximada a partir de vistas únicas. Aplica pesos para separar el movimiento del torso, cuello, ojos, cejas, labios y objetos. La sincronía bucal aproxima las formas visibles a partir de fonemas. Los planos de inserto y los personajes de espaldas no requieren labios animados. La técnica no recupera superficies ocultas ni reproduce el movimiento libre de un actor entre todas las cámaras. El vestuario y la iluminación están integrados en las láminas. Para comparar versiones se recomienda mirar las zonas de contacto y los cambios de eje a velocidad normal.
