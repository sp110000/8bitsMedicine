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

## Integración experimental (2026-12-12)

**Geometría.** La malla NIH 3D 3DPX-016953 se usa sin modificar como referencia (CC BY 4.0, Carnegie Collection; espécimen y unidades de origen sin documentar). STL SHA-256 `88a3a5b0…8a5cf`; OBJ alineado `nih_cs16.obj` SHA-256 `1e27f0ca…99e2`. Atribución en `brand.json → third_party.nih_cs16`. No es el modelo maestro definitivo.

**Variantes** (`BYSP_VARIANTE`):
- `referencia`: material base.
- `bysp`: material propio con roughness 0,62, especular 0,3, coat 0,06 (menos aspecto de resina), SSS de radio (1, 0,42, 0,26), ruido multiescala, bump con Voronoi y tinte vascular ilustrativo. El material es IP de BySP.

**Pigmento ocular.** Ficha UNSW16 (Hill MA, Carnegie 16): «pigmento retiniano visible». Máscara esférica centrada en el ancla `ojo` (coordenadas de objeto, rango 0,6–0,9 unidades ≈ 0,15–0,23 mm). El tamaño es ilustrativo y está pendiente de validación científica.

**Calibración.** Con la escala heredada del motor, la LC de la malla NIH medía 9,45 mm. La medición directa sobre la malla da 39,58 unidades, y fijando LC = 10 mm (decisión de producción dentro del rango 8–11 mm de CS16) resulta `mm_per_unit` 0,25264 (`anclas_nih.json`).

**Anclas** (vesícula óptica, esbozos de miembro superior e inferior): reubicadas sobre la malla NIH. El render proyecta cada ancla a `<png>.anclas.json` y la barra de 1 mm se calcula en el mismo plano. Verificación visual: las tres anclas caen sobre sus estructuras. Siguen pendientes de validación científica.

**Textos.** Las anotaciones se dibujan después del render (`anotaciones.draw`). El máster queda limpio.

**CPU local, 540×960:**

| Configuración | Tiempo | RAM pico |
|---|---|---|
| Referencia, 64 spp, OIDN | 51 s | 105 MB |
| BySP, 64 spp, OIDN | 66 s | 105 MB |

A 270×480, OIDN añade unos 0,4–1 s, y con 16 spp + OIDN ya resulta limpio. Eevee no funciona en CPU (sin GPU).

**Colab.** `notebooks/blender_cs16_benchmark_colab.ipynb` se usa con `bysp_blender_cs16_recursos.zip`. Hace lo siguiente:
- instala Blender 4.2.3;
- ejecuta la matriz Cycles OPTIX/CUDA × spp 32–256 × OIDN/OPTIX/NONE × 2 variantes, más Eevee 16/64;
- mide tiempo, RAM y VRAM pico;
- comprueba la estabilidad repitiendo 3 veces la misma configuración (MAE);
- calcula el PSNR frente a 256 spp con OIDN;
- genera un CSV y una hoja de contactos.
