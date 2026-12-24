# Producción desde la Huawei MatePad 11.5 (sólo navegador)

1. Abre `BySPStudios_Colab.ipynb` (antes `8bitsMedicine_Studio_Colab.ipynb`) en Colab (Chrome/Huawei Browser) → *Entorno de ejecución → Ejecutar todo*.
2. Celda 2 produce el EP01 y muestra video, audio, QA y hoja de contacto dentro de Colab.
3. Celda 3 imprime **👉 Abre en la tablet: https://…trycloudflare.com/?token=…**. Ábrelo: el token se guarda en el navegador y desaparece de la barra de direcciones. Puedes *Añadir a pantalla de inicio* (PWA).
4. Pestaña **BioScene**: elige el episodio, edita el JSON (el borrador se guarda en la tablet), **Validar**, mueve el deslizador para ver un fotograma (tiempos estimados, sin voz), **⚡ Video rápido** (540×960·15 fps) o **🎬 Calidad máxima** (1080×1920·30 fps + QA). Enlaces de descarga: MP4, MP3, WAV, SRT, timeline, BioScene, hoja de contacto.
5. Celda 4 descarga todo en ZIP (o guárdalo en Drive).

**Seguridad**: sin el token, `/api` y `/out` responden 401. No compartas el enlace con `?token=`. El túnel muere al cerrar Colab. Fija tu propio token con `os.environ['BITS_TOKEN']='…'` antes de la celda 3 para reutilizarlo.
**Límites de Colab gratuito**: sesiones que expiran por inactividad, ~12 GB RAM, sin GPU garantizada. El motor no usa GPU. Un render a la vez (cola con bloqueo). Recuperación: el borrador queda en la tablet; la narración se cachea por contenido en la carpeta de salida mientras la sesión viva.
