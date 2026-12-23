# BySP Studios · La llave V4

Prototipo privado de producción con herramientas abiertas. El código puede ejecutarse sin servicios de inferencia. Mantener los materiales fuera del repositorio, en un directorio privado de trabajo. Los archivos en out/ contienen datos faciales y se sobrescriben.

## Preparación

Probado con Python 3.12, FFmpeg, EGL, Liberation Serif de Debian y Blender 4.3.2. Instalar numpy scipy pillow soundfile moderngl mediapipe==1.5.0 opencv-contrib-python==5.1.0.95 piper-tts==1.9.2. Descomprimir el paquete V3 en el directorio privado. Se necesitan human.obj (MakeHuman CC0), canonical.obj (MediaPipe, conservar la licencia), key.png, key2.png y key.json. Añadir face.task de MediaPipe Face Landmarker float16 v1 y los dos archivos es_ES-sharvard-medium.onnx y .onnx.json del catálogo rhasspy/piper-voices (es/es_ES/sharvard/medium). Revisar la licencia de los modelos antes de distribuir. La fotografía y los derivados están reservados al titular del proyecto.

Desde ese directorio, definir SRC con la ruta absoluta de esta carpeta y ejecutar en orden

    python "$SRC/voices.py"
    python "$SRC/capture.py" /ruta/privada/retrato.webp
    python "$SRC/score.py"
    blender -b -t 4 --python-exit-code 1 -P "$SRC/doubles.py"
    python "$SRC/cinema.py"
    ffmpeg -v error -i La-Llave-V4.mp4 -f null -

El guion y el montaje están ajustados a las siete intervenciones de V3. Los tiempos del SRT dependen del audio generado. El MP4 tiene 744 cuadros a 24 fps. El render EGL utiliza mallas de profundidad sobre las láminas originales. El archivo Blender es un estudio independiente de rig corporal, con máscaras faciales proyectadas, pesos por distancia y apertura mandibular según amplitud. Falta integrar los rostros con el cráneo, corregir pesos a mano, modelar vestuario y pelo y dirigir la actuación corporal y los visemas. El archivo Blender empaqueta la foto privada completa.
