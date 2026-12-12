# Blender como renderizador complementario: prueba de concepto con el CS16 (2026-12-12)

Blender se usa como herramienta complementaria, no como sustituto. El motor propio sigue siendo la fuente de las escenas, las cámaras, los rótulos y las capas.

## Flujo

1. `python3 scripts/blender/preparar_cs16.py output/blender_poc` (motor propio) exporta:
   - `motor_cs16.obj`: el SDF del motor convertido en malla (marching cubes; 193 000 vértices, materiales por nombre);
   - `nih_cs16.obj`: el modelo NIH 3D 3DPX-016953 v3.02 (CC BY 4.0, Carnegie Collection, NMHM), alineado en la fase A.4;
   - `camara.json`: la cámara exacta del plano P02;
   - `anclas.json`: las anclas de los rótulos y la escala en mm.
2. `blender -b -P scripts/blender/render_cs16.py -- <dir> <malla> <png> CYCLES <muestras> <escala>` monta la escena en Blender:
   - material Principled con dispersión subsuperficial, relieve procedural y capa húmeda;
   - tres luces de área y mundo azul marino;
   - la misma cámara del motor, convertida de eje Y arriba a eje Z arriba, con profundidad de campo;
   - mapeo tonal AgX.
3. Las anotaciones aprobadas se componen después, como capa independiente, con `studio/cine3d/anotaciones.py` y la misma proyección. El render de Blender sale limpio.

## Resultados (1080×1920, Cycles en CPU con 4 núcleos, 128 muestras, eliminación de ruido OIDN)

| Prueba | Tiempo | Memoria pico | Calidad |
|---|---|---|---|
| Motor propio, look naturalista (720×1280 → 1080) | ≈ 60 s | < 1 GB | iluminación aceptable; geometría esquemática |
| Cycles · malla del motor | 447 s | 392 MB | la dispersión subsuperficial y las sombras físicas mejoran; los defectos de la geometría del motor se ven más |
| Cycles · modelo NIH | 394 s | 336 MB | anatomía claramente más fiel (curvatura, esbozos de miembros, cola); el modelo no incluye ojo |
| Eevee | — | — | no arranca: sin GPU (EGL_BAD_MATCH con OpenGL por software) |

## Conclusiones

- El factor limitante es la geometría. Con la malla NIH, Blender da el salto de realismo pedido; con la malla del motor, no.
- Hay que redefinir las anclas sobre la malla NIH. Las del motor (desviación media de 0,31 mm, p95 de 0,8 mm) desplazan el rótulo «miembro inferior».
- **Coste en esta sesión:** unos 7 min por fotograma. Un plano de 10 s a 24 fps tardaría unas 28 h. Sirve para fotogramas fijos, no para un episodio.
- **Pendiente:**
  - piel más translúcida y menos brillante;
  - ojo y pigmento retiniano añadidos sobre la malla NIH;
  - corte transversal y entorno celular, que no tienen modelo científico 3D abierto y se modelarían a partir de referencias histológicas documentadas.

## GPU externa: Google Colab (gratuito)

1. En Colab, ve a Entorno de ejecución → Cambiar tipo → GPU T4.
2. Instala Blender:
   `!wget -q https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz && tar xf blender-4.2.3-linux-x64.tar.xz`
3. Sube `scripts/blender/render_cs16.py` y la carpeta `output/blender_poc` (mallas `.obj`, `camara.json` y `anclas.json`; unos 30 MB).
4. Ejecuta:
   `!BYSP_GPU=OPTIX ./blender-4.2.3-linux-x64/blender -b -P render_cs16.py -- blender_poc nih_cs16.obj /content/nih.png CYCLES 128 1.0`
   (usa `BYSP_GPU=CUDA` si OPTIX falla).
5. Estimación sin medir: entre 15 y 40 s por fotograma en una T4.
6. Eevee también debería funcionar en una GPU con controlador NVIDIA.
