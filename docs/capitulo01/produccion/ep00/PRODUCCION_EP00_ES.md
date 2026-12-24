# EP00 · Producción en español (Cycles complementario)

**Decisión de dirección (2026-12-12):**
- Se conservan el motor propio y la apertura clásica.
- Blender 4.2.3 Cycles se usa como renderizador complementario, sólo en los planos de embrión externo (T00, P01, P02, P06a; 768 fotogramas).
- Se descarta Eevee y también el denoiser OptiX.
- Se usan 32–64 muestras con OIDN dentro de un único proceso de Blender persistente: no se reinicia por fotograma y la semilla es fija.

## Flujo (Colab, desde el navegador)
Notebook: `notebooks/EP00_produccion_colab.ipynb`. Paquete: `scripts/ep00_paquete.py` → `BySP_EP00_produccion.zip`. El paquete se sube a *Mi unidad/BySP_EP00*. El notebook sigue estos pasos:
1. Prueba temporal de 2 s (P01 192–239, P02 0–47). Se mide con `scripts/blender/ep00_control_temporal.py` (parpadeo < 0,5 %, ruido < 2 niveles) y se revisa el vídeo.
2. Casilla de aprobación de dirección. Sin ella no se inicia el render definitivo.
3. Render Cycles por planos, guardado directamente en Drive. Es reanudable: se salta lo ya hecho.
4. `scripts/ep00_render.py plans/ep00/ep00_produccion.json` produce el episodio completo:
   - motor para el resto de planos, con fotogramas cacheados en Drive y reanudables;
   - voz A desde la caché;
   - stems y manifiesto.

Espacio en Drive estimado: unos 12–13 GB, porque los másteres son PNG sin pérdida.

## Plan de producción (`scripts/ep00_produccion.py`)
- `naturalista`, 1080×1920 nativo (`upscale` 1, `ss` 1), 24 fps.
- `rotulado: bysp`: formato aprobado. Minúsculas, una familia, líneas finas, sin cajas ni distintivos de evidencia en pantalla; la evidencia queda en metadatos.
- Subtítulos no quemados (SRT aparte).
- `blender.planos`: si falta un fotograma, ese plano lo hace el motor y la huella del plano cambia.

## Correcciones anatómicas
`scripts/blender/ep00_exportar.py` registra en `secuencia_ep00.json` cada ancla con su desplazamiento respecto al motor:
- Ojo y miembros: anclas NIH verificadas en imagen.
- Corazón: vértice NIH más cercano. Pendiente de validación.
- Latido de 150 lpm: misma onda que el motor. Desplazamiento de la prominencia: 0,35 u ≈ 0,09 mm (ilustrativo).
- Encuadre adaptado a la malla NIH: blanco +5,5 u en x, −1 u en y; distancia ×1,3.
- Escala: 0,25264 mm/u.

## Licencias
- NIH 3D 3DPX-016953: CC BY 4.0 (Carnegie Collection). La atribución va en créditos y descripción.
- Blender: GPL, no se distribuye; se descarga en Colab.
- Código, materiales y voz: BySP.
- Másteres sin texto: las capas de texto son independientes del idioma.
