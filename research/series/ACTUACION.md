# La llave · Toma V2

Prototipo CPU en la rama de investigación V11. No cambia el sistema médico ni inicia trabajos de GPU.
La actuación se define por plano con cámara fija. La malla facial de referencia de MediaPipe aporta la profundidad.
Hay cuatro calibraciones de cara sobre texturas del piloto, dos planos de objetos, apertura de la mandíbula,
protrusión y estiramiento labial, boca interior procedural, cejas, párpados, cuello y gestos de la mano.
El motor interpola poses y proyecta triángulos con búfer de profundidad. Las superficies frontales tienen
relieve parcial. No admiten una vista nueva de perfil ni una vuelta completa. Los dientes se sombrean de forma
analítica y los ojos proceden de la textura. No hay esqueleto corporal completo ni captura de movimiento.

## Reproducción local

Usar Linux, Python 3 con NumPy y SciPy, GCC/G++ con OpenMP y FFmpeg con libass, drawtext y libx264.
Las fuentes son Liberation Serif y DejaVu Sans. Descomprimir el paquete de toma fuera del repositorio.
Usar una carpeta de trabajo vacía. El render reemplaza los intermedios y el MP4 de esa carpeta.

```bash
src=/ruta/al/repositorio/research/series
cd /ruta/privada/de/la/toma
bash "$src/render.sh"
python "$src/check_take.py"
```

La toma incluye las dos hojas de texturas, la referencia geométrica, un montaje de sonido, subtítulos,
key.json con entradas en segundos, pares WAV y eventos por frase y la pista calculada.
No subir esta carpeta a Git. El vídeo sale en take/La-Llave-V2.mp4. La pista se regenera desde los eventos.
La nueva versión reutiliza las voces sintéticas de prueba y la mezcla anterior.

## Intercambio de voces

Cada take/N.json es una lista de pares [segundo_local, código_fonético] cerrada con una pausa final.
Los WAV son las frases secas de la misma mezcla. La pista anticipa 27 ms, suaviza transiciones y conserva
cierres bilabiales. Para cambiar de motor de voz se necesitan marcadores alineados con el nuevo WAV, ajustar
entradas, montaje y subtítulos, y regenerar mix0.wav. Cambiar el WAV solo dejaría la mezcla desfasada.
La validación comprueba tiempos y controles. No mide realismo perceptual.

El adaptador opcional phonemes.cjs lee los eventos internos de meSpeak 1.9.7.1. Solo ejecutar con una copia
local de confianza. Se activa con REBUILD=1. Para repetir el piloto basta el paquete privado ya alineado.
Las dependencias del sintetizador se obtuvieron de itinerarium/phoneme-synthesis (mespeak.js y mespeak_config.json)
y ThirstyHead/mespeak-explorer (mespeak/voices/es-la.json). meSpeak indica GPL en la cabecera.
La malla de referencia es canonical_face_model.obj de google-ai-edge/mediapipe, conservada sin modificaciones
como canonical.obj con su licencia Apache 2.0. No hay servicios externos en tiempo de render.

## Controles

check_take.py comprueba la duración, los turnos, los cierres bilabiales en la pista y la decodificación.
Para inspeccionar cuadros concretos, pasar sus índices de base cero al binario actor y leer RGB24 de 470 por 836.
El vídeo final de 720 por 1280 está reescalado. El gesto de «mamá» se puede inspeccionar en los cuadros 108 a 119.
