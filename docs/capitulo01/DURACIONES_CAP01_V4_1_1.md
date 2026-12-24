# Duraciones · Capítulo 01 · V4.1.1 (estimación; pendiente de medir con la narración real)

Habla: 119 palabras/min, ritmo medido de 8BM Voice V1 en el casting, **sin aceleración**. Pausas del manifiesto: 0,38 s entre frases y 0,85 s entre párrafos.

## A. Shorts (límite: 3:00 con todo incluido)
Fórmula: título 3.0 s + habla + pausas + imagen viva final 1.5 s + cierre corporativo 8BM 1.8 s. En EP15, el final en silencio es de 6.0 s en lugar de 1.5 s. La marca de agua animada se superpone y no añade tiempo. Las transiciones internas entre planos se solapan y no añaden tiempo.

| EP | Palabras | Habla (s) | Pausas (s) | **Total Short** | Margen hasta 3:00 |
|---|---|---|---|---|---|
| 00 | 210 | 105.9 | 9.7 | **2:02** | 58.1 s |
| 01 | 214 | 107.9 | 10.3 | **2:04** | 55.5 s |
| 02 | 320 | 161.3 | 13.3 | **3:01** | ⚠ -0.9 s |
| 03 | 325 | 163.9 | 11.3 | **3:02** | ⚠ -1.5 s |
| 04 | 306 | 154.3 | 11.6 | **2:52** | 7.8 s |
| 05 | 312 | 157.3 | 13.2 | **2:57** | 3.2 s |
| 06 | 293 | 147.7 | 11.7 | **2:46** | 14.3 s |
| 07 | 265 | 133.6 | 9.2 | **2:29** | 30.9 s |
| 08 | 284 | 143.2 | 10.4 | **2:40** | 20.1 s |
| 09 | 266 | 134.1 | 9.3 | **2:30** | 30.3 s |
| 10 | 322 | 162.4 | 10.4 | **2:59** | 0.9 s |
| 11 | 322 | 162.4 | 11.2 | **3:00** | 0.1 s |
| 12 | 307 | 154.8 | 10.3 | **2:51** | 8.6 s |
| 13 | 324 | 163.4 | 11.5 | **3:01** | ⚠ -1.2 s |
| 14 | 300 | 151.3 | 10.7 | **2:48** | 11.7 s |
| 15 | 247 | 124.5 | 9.8 | **2:25** | 34.9 s |

**Suma de los 16 Shorts: 43:27** (incluye 16 títulos y 16 cierres corporativos).

## B. Documental continuo
Fórmula: título del capítulo 3.0 s, una sola vez + habla y pausas de los 16 episodios + 1.5 s de puente visual en cada una de las 15 transiciones + final de EP15 6.0 s + créditos ≈20.0 s. Sin títulos por episodio ni cierres corporativos intermedios.

**Documental continuo: ≈ 42:33**

## C. Lectura
- Las cifras de la tabla A superan la estimación de la V4.1, que no incluía el cierre corporativo de 1,8 s ni la imagen viva final. Los episodios con margen negativo deberán ajustarse **en el texto**, después de medir la narración real, con aprobación del director. La voz no se acelerará.
- El ritmo de 119 palabras/min procede de una sola narración de referencia de unos 2,5 min. La medición real puede variar ±5-10 %. ⚑ Por eso no se recorta todavía: se medirá antes.
- La duración del documental no es la suma de los Shorts.

## D. Frecuencia de fotogramas (discrepancia detectada)
- **30 fps:** especificación de V6-V8 (motor 2.5D `cine`; QA del EP01 V6/V8: «30 fps»; `docs/REFERENCIA_VISUAL_Y_HOJA_DE_RUTA.md`).
- **24 fps:** valor por defecto del motor 3D `cine3d` (V8.1; `DIRECCION_3D.md`: «`fps`, `size`: 24 y [540, 960]»; benchmarks de estabilidad 3D a 24 fps). El validador admite entre 6 y 60.
- **No hay una decisión documentada del director** que establezca 24 fps como frecuencia oficial.
- **Propuesta (pendiente de aprobación):** mantener 24 fps en cine3d por coste (−20 % de fotogramas) y por cadencia cinematográfica, que es lo medido en V8.1. La alternativa es 30 fps, si se exige coherencia con las producciones anteriores y con las plataformas. El latido real (≈2,5 Hz) se muestrea con unos 9,6 fotogramas por ciclo a 24 fps y 12 a 30 fps: ambos lo resuelven.
- Las pruebas de la Fase A se renderizan a 24 fps, el valor por defecto del motor, sin cambiar ninguna especificación oficial.