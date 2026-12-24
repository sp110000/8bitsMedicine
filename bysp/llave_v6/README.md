# BySP Studios · La llave V6

Versión experimental de la escena de Leo e Inés, de 744 fotogramas a 24 fps. Blender anima los cuerpos, las caras, el pelo y el teléfono. El render de entrega usa las mallas evaluadas, un sombreador EGL y montaje externo. Los insertos de la llave, la fotografía y la puerta proceden de las láminas V3. La escena de Blender conserva la cámara general en esos intervalos y en los créditos.

## Uso privado

El archivo .blend contiene imágenes y sonido empaquetados. El retrato y todos los derivados del reparto se reservan al proyecto de su titular. Usar un directorio de trabajo fuera de Git. Mantener también cache6, out y take6 fuera de repositorios públicos. SRC apunta a la ruta absoluta de esta carpeta de código.

Para modificar la actuación existente, abrir La-Llave-V6.blend en Blender 4.3. Las armaduras se ocultan en la vista inicial. Usar Alt H en el visor para mostrarlas. La pista de sonido está en el secuenciador. Los cinco objetivos Grip actúan sobre las cadenas de dedos de Leo mientras sostiene el teléfono.

## Render desde el proyecto entregado

Usar Python 3.12, NumPy, ModernGL con EGL, OpenCV, Pillow, FFmpeg, Liberation Serif de Debian y Blender 4.3.2. Reservar 3 GB para la caché. El render sobrescribe el vídeo en el directorio de trabajo.

    blender -b La-Llave-V6.blend --python-exit-code 1 -P "$SRC/check.py"
    OPENBLAS_NUM_THREADS=1 blender -b La-Llave-V6.blend --python-exit-code 1 -P "$SRC/export.py"
    python "$SRC/cut.py" test
    python "$SRC/cut.py"
    ffmpeg -v error -i La-Llave-V6.mp4 -f null -

## Regeneración desde el rig V4

Para cambiar voces o reconstruir la animación se necesitan Dobles-V4.blend y la captura privada de V4. Usar piper-tts 1.9.2, onnx, onnxruntime, scipy y soundfile. Instalar los modelos de Piper es_ES-davefx-medium y es_ES-sharvard-medium con sus archivos .onnx y .onnx.json. Comprobar las condiciones de uso de cada voz antes de redistribuirla. Si se cambia el diálogo, ajustar las frases y las pausas de speech.py junto con key.json y los cortes.

    python "$SRC/speech.py"
    python "$SRC/score.py"
    OPENBLAS_NUM_THREADS=1 blender -b Dobles-V4.blend --python-exit-code 1 -P "$SRC/act.py" -P "$SRC/export.py" -P "$SRC/direct.py"
    python "$SRC/cut.py"

Los modelos locales generan tomas variables. Conservar juntos los fonemas, el audio y las curvas. El script exige que la suma de las duraciones fonéticas coincida con cada segmento. La prueba de agarre controla cinco poses y no sustituye la detección de colisiones de la piel. Los mechones son geometría guiada sin simulación física. La ropa sigue segmentos del esqueleto. La iluminación de la fotografía sigue visible en las caras.
