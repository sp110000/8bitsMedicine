# Identidad corporativa — 8bitsMedicine Studios

Es una capa de composición **independiente de los motores**: se aplica sobre el vídeo montado y a la resolución
final (1080×1920 o 2160×3840), no a la rejilla interna del píxel. Sirve igual para cine3d y para el motor 2.5D
(BioScene 2.0/2.1) y es común a todas las asignaturas. Código: `studio/brand/`. Parámetros: `studio/brand/brand.json`.

## Recursos (centralizados en `studio/brand/assets/`)

| Recurso | Origen | SHA-256 |
|---|---|---|
| `CormorantGaramond-SemiBold.ttf` | archivo original de [CatharsisFonts/Cormorant](https://github.com/CatharsisFonts/Cormorant) (`fonts/ttf/`), SIL OFL 1.1 | `de1b7923…7e1e7a6edd` |
| `InstrumentSans-SemiBold.ttf` | tipografía del ERP historiasclinicas.net (`assets/fonts/InstrumentSans_600SemiBold.ttf`), SIL OFL 1.1 | `cb223170…0348394f2` |
| `logo_historiasclinicas_net.png` | logotipo oficial del ERP (`assets/marca/logo.png`, repositorio historiasclinicas_net, commit `eaf81ec`), sin redibujar | `5188ee8a…339248e16` |

Colores: fondo corporativo `#071321`; texto blanco `#FFFFFF`; «.net» en el naranja original del ERP, `#FF6A13`
(`ColoresMarca.marca`). «historiasclinicas» usa el mismo peso que en el ERP (SemiBold, 600), en blanco en lugar de
tinta para que contraste sobre fondo oscuro.

**Placa del logotipo.** El logotipo está diseñado para fondo blanco y sus trazos azul marino no se ven sobre fondos
oscuros. Por eso se muestra sobre una placa blanca redondeada, sin modificar el dibujo. Se puede quitar con
`logo_plate: false`, pero entonces sólo se distinguen las partes naranjas.

## Marca de agua (permanente)

```
8bitsMedicine
S T U D I O S
[logo] historiasclinicas.net
```

- Posición: arriba a la izquierda, a un 6 % del borde izquierdo y un 11,5 % del borde superior (en 1080×1920, la
  caja es `[59, 215, 336, 112]`). Así queda por debajo de las barras superiores de Shorts, TikTok y Reels y lejos de
  sus controles laterales e inferiores. Se puede cambiar a `top_right`, `bottom_left` o `bottom_right`.
- Ancho: 30 % del fotograma; altura: como máximo el 6 % (si no cabe, se reduce el ancho). Opacidad del 90 %.
  Fondo transparente con una sombra suave para que se lea también sobre anatomía clara.
- En cine3d, los rótulos se apartan de la caja de la marca. Los subtítulos y la barra de escala están abajo y no se
  cruzan con ella. En el 2.5D queda por debajo de la cabecera del episodio, y el antiguo pie «8bitsMedicine» se
  omite mientras la marca esté activa.
- No incluye el nombre del creador.

## Cierre (1,8 s, dentro de la duración del episodio)

```
AN ORIGINAL PRODUCTION BY
8bitsMedicine
S T U D I O S
Medicine, one pixel at a time.
Created by Santiago Polo, MD          ← una línea, ≈25 % del tamaño de «8bitsMedicine»
[logo] historiasclinicas.net
```

Fondo `#071321` con una viñeta muy suave. El fondo entra en 0,35 s sobre el último plano y los textos aparecen en
cascada. No hay introducción corporativa: el episodio empieza directamente con el contenido médico.
En cine3d, la voz termina siempre antes del cierre; si no cabe, se alarga el último plano y se informa en
`narration.adjusted`.

## Control

| Medio | Cómo |
|---|---|
| Plan o proyecto | `"brand": {"watermark": {"position": "top_right", "opacity": 0.8}, "end_card": {"duration": 1.5}}`; en un proyecto 2.5D, `"brand": false` la desactiva |
| MCP | `get_brand`, `set_brand` (sesión), `preview_brand` |
| Colab | celda **1c** |

Parámetros editables: `watermark.enabled/position/width (0,15–0,45)/max_height (0,03–0,10)/opacity (0,3–1)/
margin_x/margin_y/shadow/logo_plate`, y `end_card.enabled/duration (1,5–2)/logo_plate`. Los textos de la marca
no se pueden cambiar desde MCP.

Las producciones ya renderizadas no cambian: la marca sólo se aplica a las nuevas.


## v1.1 — Marca de agua animada 8BM (por defecto desde 2026-12-11; aprobada por Santiago Polo, MD)

`brand.json` → `"symbol": "logo_8bm.png"`, `watermark.mode: "animated"` (o `"static"` = marca v1.0 de las producciones anteriores).

| Tramo | Qué se ve |
|---|---|
| 0–3 s (`hold`) | Identidad completa: «8bitsMedicine / S T U D I O S / [logo] historiasclinicas.net» · filete · **8BM** |
| 3–4 s (`transition`) | 1.ª mitad: el texto se contrae (escala uniforme, sin deformar) y se desvanece hacia el símbolo; después el 8BM se desliza a la esquina (smootherstep) |
| 4 s → cierre | Sólo **8BM**, `symbol_width` 0,11 del ancho (119 px en 1080), opacidad 90 %, sombra suave |

- Composición determinista a 2× con reducción por área (movimiento subpíxel sin parpadeo); fuera de la transición la capa
  es idéntica fotograma a fotograma (prueba `test_marca_animada_8bm`).
- Caja de la identidad completa en 1080×1920: x 58, y 218, 437×103 px (40 % × 5,4 %); los rótulos de cine3d la evitan.
- Símbolo: `studio/brand/assets/logo_8bm.png`, extraído del diseño 8BM entregado por Santiago Polo, MD (GIF 720×234):
  sólo se separó del fondo y se fijaron los colores blanco y #FF6A13; no se redibujó. **Pendiente**: el archivo original
  en alta resolución (PNG transparente o SVG) para máxima nitidez.
- MCP: `set_brand` admite `watermark.mode`, `hold` (1–6 s), `transition` (0,5–2 s), `symbol_width` (0,08–0,14),
  `lockup_text_width` (0,18–0,32); `preview_brand` admite `t_mark` (instante de la animación).
- BioScene 2.5D y cine3d usan la misma `compose_args`: la marca se compone sobre el vídeo montado, nunca dentro del motor.
