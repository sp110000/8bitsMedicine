# Lenguaje de dirección 3D — «plan de rodaje» (V8.1, motor `cine3d`)

Un plan es un documento JSON que escribe el director (ChatGPT o Claude) y que el estudio valida y renderiza.
**No contiene código**: sólo entidades de la biblioteca, mecanismos registrados, cámaras, cortes, rótulos y
transiciones de listas cerradas, con números acotados. Nada de lo que contiene llega al shader como texto: el
compilador SDF genera GLSL desde una lista blanca de primitivas/operaciones y formatea cada número.

Ejemplo completo: `samples/v81_multiescala/plan.json` (18,5 s, cuatro escalas).

## Estructura

| Campo | Contenido |
|---|---|
| `engine` | `"cine3d"` (obligatorio) |
| `look` | dirección de arte: `atlas` (**Cinematic Atlas**, por defecto: + perspectiva aérea azul marino y viñeta escalonada) · `biolum` · `dramatico` (paleta, luz clave/relleno, contorno, niebla) |
| `title`, `subject`, `unit`, `episode`, `topic` | identifican la pieza; con ellos se guarda en Drive como `Asignatura/Unidad/EPnn - Tema/vNNN` |
| `voice`, `speed`, `subtitles` | voz de la narración (`kokoro:em_alex` por defecto; lista en `list_voices`), velocidad 0,7–1,3, subtítulos grabados (`true`) |
| `fps`, `size` | 24 y `[540, 960]` (interno; salida ×2 = 1080×1920, o ×4 = 2160×3840 con `master4k`) |
| `scenes` | escenarios **compuestos** con la biblioteca (`entities` + `relation`), `detail` (frecuencia del grano de superficie), `fog` |
| `shots` | planos, en orden (≤ 40, ≤ 30 s cada uno, ≤ 180 s en total) |
| `science` | afirmaciones con referencias y requisitos (ver «Integración científica») |

### Plano (`shots[]`)

| Campo | Valores |
|---|---|
| `type` | `plano_general` · `plano_medio` · `primer_plano` · `detalle` · `macro` · `cenital` · `contrapicado` · `subjetivo` |
| `intent` | por qué existe el plano (lo lee el revisor, no el motor) |
| `camera.move` | `orbita` · `dolly` · `travelling` · `grua` · `seguimiento` · `fijo` · `ruta` |
| `camera.target` | punto de interés: ancla (`"emb.heart"`), coordenadas, o `{"follow": "pgc", "index": 2, "offset": [0,2,0]}` (sigue a una célula/molécula simulada) |
| `camera.dist/yaw/pitch/fov/roll` | número o lista de claves (se interpolan a lo largo del plano) |
| `camera.up`, `camera.axis` | marco de la órbita; `"dorsal_de:emb.cut_trunk"` y `"normal_de:emb.cut_trunk"` orientan la cámara al corte (dorsal arriba) |
| `camera.eye` | con `move: ruta`: `[[0, [x,y,z]], [0.5, [...]], [1, [...]]]` |
| `camera.ease` | `suave` · `lineal` · `entrada` · `salida` |
| `camera.handheld` | 0–1: cámara en mano con ruido suave determinista (no varía al re-renderizar) |
| `lighting.key` | `mundo` (luz fija en la escena: el volumen se revela al orbitar) · `camara` (luz clave ligada a la cámara: legibilidad en órbitas amplias y cortes) |
| `cut` | corte anatómico animado: `{"plane": "emb.cut_trunk", "offset": [26, 0]}` (barrido que «abre» el tronco), o genérico `{"normal": [0,0,1], "w": 2.6}` (p. ej. membrana en sección) |
| `mechanism` | evento biológico animado: `tejido` · `union_scf_kit` · `ninguno` (+ `params`, p. ej. `t_union`, `t_dim`, `t_fos`) |
| `labels` | ≤ 8 rótulos con ancla 3D (proyectada con la misma cámara que el trazador) y ventana de tiempo `t: [0.2, 1.0]` |
| `caption`, `scale_bar`, `time_note` | texto breve; barra de escala; aviso «tiempo comprimido» cuando corresponde |
| `narration` | locución del plano (≤ 600 caracteres): voz Kokoro + subtítulos + `subtitulos.srt`. Si no cabe, el plano **se alarga** (nunca se corta) y se informa en `narration.adjusted` |
| `transition_in` | `corte` · `disolucion` (tramado ordenado, conserva la paleta) · `fundido` · `zoom_a_traves` (zoom multiescala) |

Continuidad: durante una transición el plano anterior **sigue su movimiento** (se renderiza más allá de su final),
así no hay congelados. El ritmo lo dan `dur`, las claves de cámara y las ventanas de los rótulos.

## Biblioteca anatómica componible (`studio/cine3d/library.py`)

Un escenario se **compone**, no se programa: `{"id", "type", "params", "relation": {"at": "otra.ancla", "offset": [...]}}`.
Cada entidad declara escala, parámetros, anclas, fuente/licencia y fidelidad (`get_capabilities_3d`).

| Escala | Entidades |
|---|---|
| molecular | `lipid_bilayer`, `receptor_population` (KIT: 5 dominios Ig + TM + cinasa), `ligand_population` (SCF dimérico), `particles` |
| subcelular | `mitochondrion` |
| celular | `cell_population` (`pgc`, `mesen`, `epi`, `rbc`) |
| histológica | `tissue_block`, `vessel` (endotelio translúcido), `ecm_fibers` |
| embrionaria | `embryo_cs13` (exterior + interior para cortes), `amnion`, `yolk_sac` |
| orgánica / sistémica | **sin entidades todavía** (se informan como capacidad faltante) |
| organismo | `neonate` (silueta) |
| importada | `asset`: JSON en `data/assets3d/` con licencia compatible (CC0, PD, CC-BY, CC-BY-SA, MIT, Apache-2.0, propia) y fuente obligatoria; ≤ 2 MB |

Añadir una entidad = una función que devuelve un nodo SDF (primitivas y operaciones de la lista blanca) y sus anclas,
más su registro en `ENTITIES`. No hace falta tocar el renderer ni el director.

## Integración científica (`science`)

```json
"science": {
  "status": "borrador — requiere verificación del director científico",
  "claims": [{"id": "c1", "text": "...", "refs": [{"type": "ISBN|DOI", "value": "...", "cite": "..."}],
              "evidence": "libro de texto | revisión | primario", "verified": false}],
  "requires": [{"entity": "embryo_cs13"}, {"anchor": "emb.cut_gonadal_ridge"},
               {"mechanism": "union_scf_kit"}, {"structure": "alantoides"}]
}
```

* `requires` es lo que la investigación exige mostrar. El validador comprueba cada requisito contra la biblioteca y
  devuelve en `missing_capabilities` todo lo que **no** está implementado. Un `structure` en texto libre siempre se
  declara pendiente de modelar: **nunca se sustituye por geometría genérica**.
* Una afirmación sin referencia aparece como falta. El estudio no inventa referencias; `verified: false` hasta que el
  médico responsable las revise.
* El contenido académico no se recorta para que «quepa»: si el plan pide más de lo que el motor sabe mostrar, el
  informe lo dice y la decisión es del director.

## Flujo por MCP

`get_capabilities_3d` → escribir el plan → `validate_plan` (leer `missing_capabilities`) → `preview_plan`
(inspeccionar PNG) → `request` de cambios en el propio JSON → `render_plan` (`preview` | `cinematic` | `master4k`,
tramos con `t0/t1`) → `get_render_status` → `export_mesh` si se quiere la geometría en Blender.
