# BySP Studios · La llave V5

Trabajar en un directorio privado fuera de Git con Dobles-V4.blend, key.json, el modelo local y las salidas de capture.py de V4 (out/p*.png y out/v*.npy). El archivo Blender contiene material facial privado. Mantener los derivados y la caché fuera del repositorio.

Se usa el entorno de V4 con onnx y onnxruntime. SRC apunta a este directorio de código. La ejecución sobrescribe archivos de producción locales. Reservar 2 GB para geometría temporal.

    python "$SRC/speech.py"
    python "$SRC/score.py"
    OPENBLAS_NUM_THREADS=1 blender -b Dobles-V4.blend --python-exit-code 1 -P "$SRC/act.py" -P "$SRC/export.py"
    blender -b La-Llave-V5.blend --python-exit-code 1 -P "$SRC/direct.py"
    python "$SRC/cut.py" test
    python "$SRC/cut.py"
    ffmpeg -v error -i La-Llave-V5.mp4 -f null -

SHARVARD genera audio estocástico. Se expone la duración de cada símbolo en memoria para la versión del grafo con un único Ceil. La suma de las muestras se verifica por fragmento. Los gestos de labios son una aproximación interpolada, con cinco controles de boca por actor. Conservar el audio y phonemes.json de cada toma juntos.

La escena contiene actuación, cámara, luces y sonido empaquetado. Los marcadores de detalle y créditos vuelven al plano general en Blender. El montaje final se hace en cut.py con proyección EGL de las mallas evaluadas, fondo desenfocado, lluvia, insertos de V3 y créditos. La ropa se aproxima con materiales, el pelo es geométrico y el mapa facial conserva luz de la fotografía. Revisar pesos en hombros, dedos, cierre de labios y bordes de pelo antes de considerar una entrega cinematográfica.
