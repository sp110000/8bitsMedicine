# BySP Studios · La llave V3

Prototipo CPU de 30 s a 24 fps. Montaje con cámara fija, 96 fotogramas de plano general repartidos en tres cortes y 624 fotogramas de primeros planos, insertos y cierre. Los planos generales con Cycles se calculan a 360 × 640 y las vistas próximas a 470 × 836. El MP4 se reescala a 720 × 1280.

## Reproducir

Extraer la toma privada en una carpeta vacía fuera de Git. Se requieren Linux, Blender 4.3 con Cycles, Python 3 con NumPy y SciPy, GCC/G++ con OpenMP, FFmpeg con libx264, libass y drawtext, Liberation Serif y DejaVu Sans. Los scripts escriben y reemplazan intermedios en dicha carpeta.

```bash
src=/ruta/al/repositorio/research/series/v3
cd /ruta/privada/de/la/toma
bash "$src/render.sh"
OPENBLAS_NUM_THREADS=1 python "$src/verify.py"
```

Usar WIDE=0 solo si ya existen los PNG de Cycles. Para modificar el montaje sin recalcular geometría ejecutar bash "$src/finish.sh". La entrega queda en v3/La-Llave-V3.mp4. El archivo key.json aporta el texto y el reparto heredados, mix.py controla los nuevos puntos de entrada y dialogue.py la partitura fonética específica de cada frase.

## Qué se anima

- body.py calcula pesos sobre 13 380 vértices de la malla de MakeHuman. Jerarquía de 82 huesos por actor, con pelvis, columna, cuello, cabeza, mandíbula, clavículas, brazos, manos, dedos, piernas, pies y dedos de los pies. Los extremos de brazos y piernas se resuelven por cinemática inversa. Los dedos de los pies heredan el movimiento del pie. Los gestos están programados.
- stage.py construye la ropa y el cabello simplificados, el contraluz, los reflejos y la llave suspendida del punto de referencia del índice. Se trata de una aproximación al contacto. No hay simulación de tejido ni presión de los dedos. Las siluetas usan anatomía genérica y no son dobles 3D escaneados.
- Los primeros planos usan el renderizador de profundidad parcial de V2 con BYSP_V3 y expression.hpp. Hay controles asimétricos de cejas, mirada, labios, mejillas y boca interior. No existe aún una cabeza volumétrica común a los planos generales y próximos. Las expresiones y el agarre requieren revisión humana.
- Los eventos acústicos y labiales se derivan de la misma partitura. Los controles de cierre de los labios no miden el realismo perceptual. Los WAV son voces sintéticas por difonos. La mezcla de 48 kHz añade ambiente, respiración, pasos, metal y golpes en la puerta.

## Procedencia y límites de distribución

- [Base HM08 de MakeHuman](https://github.com/makehumancommunity/makehuman/blob/master/makehuman/data/3dobjs/base.obj), CC0 según la cabecera. human.obj conserva los créditos de la fuente.
- [Malla facial MediaPipe](https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/modules/face_geometry/data/canonical_face_model.obj), Apache 2.0. Conservar la licencia del paquete privado.
- [Motor MBROLA](https://github.com/numediart/MBROLA), compilado desde C. Para sintetizar de nuevo se necesita SPEAK=1 y los archivos locales mbrola, es3 y mx1. Las [bases de voces](https://github.com/numediart/MBROLA-voices/blob/master/LICENSE.md) tienen condiciones propias. No se incluyen las bases en el paquete. La reproducción normal usa las siete intervenciones ya sintetizadas y sus marcas.
- Mantener las imágenes del reparto y las tomas fuera del repositorio público. Este módulo es experimental, sin integración en la cola médica.
