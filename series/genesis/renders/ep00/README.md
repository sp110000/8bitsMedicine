# EP00 «El experimento» — piloto v0

- Vídeo: 75,0 s · 1080×1920 · 24 fps · H.264 + AAC. El máster (CRF 18, 141 MB) está en `output/genesis/ep00/` y no se versiona. Aquí hay una vista previa en CRF 27.
- QA: se decodifica entero sin errores; el audio tiene un pico de −3,1 dB y una media de −21,5 dB.
- Voz: Kokoro-82M (Apache-2.0), mezcla `narrador_es`. Es una voz sintética que no clona a nadie. Algunas locuciones cruzan el corte al plano siguiente; está hecho a propósito para que encajen.
- Música: un acorde grave sintetizado y un pulso desde «Pero alguien está observando». Es original y no usa samples.
- Montaje: `studio/genesis/ep00_audio.py` y `studio/genesis/ep00_assemble.py`; el manifiesto es `manifests/ep00_pilot.json`.

## Sustituciones respecto al storyboard (declaradas)
| Plano | Previsto | v0 |
|---|---|---|
| P04 | Destellos de sensores sobre la hierba | Teleobjetivo sobre el río; sin sensores |
| P05 | Miles de cuerpos dormidos | Grúa sobre el valle, sin multitud (las multitudes necesitan el pipeline de Blender) |
| P06 | Manos en el agua | Silueta junto al fuego |
| P09 | Planeta de noche | Limbo atmosférico sobre el lado oscuro |
| P08B | — | El laboratorio sigue algo sobreexpuesto |
| P01 | Objeto lenticular con la escuadra | Ausente |
