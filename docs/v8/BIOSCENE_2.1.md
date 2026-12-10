# BioScene 2.1 — proyectos del motor cinematográfico (`engine: "cine"`)

Un proyecto es **JSON puro**: no contiene código, rutas de archivo ni expresiones. El servidor lo valida contra el
catálogo real del motor (`get_capabilities`) antes de renderizar. Lo que no existe se informa como
**capacidad faltante**; nunca se sustituye por un sprite genérico.

Ejemplo completo: `projects/v8/embriologia_ep01_cgp.cine.json`.

## Raíz

| campo | tipo | notas |
|---|---|---|
| `bioscene` | `"2.1"` | obligatorio |
| `engine` | `"cine"` | obligatorio (sin él se usa el motor V6/V7, que sigue siendo compatible) |
| `meta` | objeto | `series` (asignatura), `unit`, `episode`, `topic`, `title`, `lang` |
| `output` | objeto | `internal` `[540, 960]` (recomendado), `duration` (5–180 s; 60 por defecto) |
| `narration` | objeto | `voice` (`kokoro:em_alex` por defecto), `speed`, `max_speed`, `gap`, `overflow` (`extend`: nunca recorta voz) |
| `science` | objeto | `references`, `claims`, `simplifications` — nunca se inventan citas |
| `review` | objeto | `status` (`pendiente` / `aprobado`), `notes` — sólo el médico responsable aprueba |
| `fidelity` | objeto | declaración libre del autor sobre el carácter esquemático |
| `scenes` | lista (≤ 40) | ver abajo |

## Escena

```json
{
  "id": "mesenterio",
  "world": "corte_transversal",
  "transition": {"type": "section", "duration": 0.9},
  "continue": false,
  "narration": "Ascienden por el mesenterio dorsal. …",
  "hud": {"stage": "Semana 5", "scale": "Corte transversal"},
  "track": "pgc",
  "handheld": 1.2,
  "shots": [
    {"at": "start", "x": 0, "y": 10, "zoom": 1.3},
    {"at": {"word": "mesenterio"}, "anchor": "dorsal_mesentery", "dy": 10, "zoom": 2.6, "ease": "cine"},
    {"at": {"word": "señal"}, "anchor": "pgc", "zoom": 4.2, "ease": "cine", "track_w": 0.85}
  ],
  "mechanisms": [
    {"type": "migration", "count": 10, "at": 0.3, "until": {"pct": 1.28}},
    {"type": "chemotaxis", "ligand": "SCF", "receptor": "KIT", "evidence": "modelos animales", "at": {"word": "señal"}}
  ],
  "labels": [
    {"text": "Mesenterio dorsal", "anchor": "dorsal_mesentery", "at": {"word": "mesenterio"}, "until": "end",
     "side": "left", "style": "name"}
  ]
}
```

- `world`: uno de `get_capabilities().worlds` (hoy: `embrion_sagital`, `corte_transversal`, `gonada_destino`).
- `continue: true`: misma simulación que la escena anterior (mismo mundo) → **continuidad celular**: las mismas
  células con los mismos identificadores siguen su trayectoria.
- `transition.type`: `cut`, `section` (plano anatómico que barre el encuadre), `dither` (fundido por tramado).
- **Tiempo** (`at`, `until`): segundos desde el inicio de la escena, `"start"`, `"end"`, `{"word": "KIT"}`
  (instante medido de esa palabra en la voz real), `{"sentence": 2}`, `{"pct": 0.5}`.
  La voz se genera primero; la línea de tiempo visual se ajusta a ella.
- **Planos** (`shots`): cada uno es un fotograma clave de cámara. Entre claves la cámara se mueve con curvas
  Bézier (`ease`: `cine`, `soft`, `inout`, `in`, `out`, `snap`, `linear`), el zoom se interpola en escala
  logarítmica (dolly perceptualmente uniforme) y `track_w` (0–1) mezcla un seguimiento críticamente amortiguado
  del ancla `track`. `anchor` es una entidad del mundo (`list_entities`) o `pgc` (centroide de las CGP).
- **Mecanismos**: deben estar implementados por el mundo (`list_mechanisms`). `chemotaxis` y
  `ligand_receptor` exigen `evidence`. Cada mecanismo tiene una clasificación de fidelidad
  (`aproximada` / `esquemática`) que se informa en la validación y en los informes.
- **Rótulos**: ≤ 48 caracteres; `style` `name` / `process` / `evidence` / `alert`; `side` `left` / `right` /
  `up` / `down`. Se dibujan a resolución final sin antialiasing y siguen a su ancla.

## Límites (validación)

documento ≤ 400 kB · escenas ≤ 40 · rótulos ≤ 16/escena · planos ≤ 24/escena · mecanismos ≤ 16/escena ·
agentes ≤ 64 · narración ≤ 1200 caracteres/escena · zoom 0,3–12 · claves prohibidas: `exec`, `eval`, `command`,
`shell`, `script`, `import`, `path`, `file`, `python`.

## Edición por el director

`request_changes(project, changes)` aplica operaciones `set` / `append` / `insert` / `remove` sobre rutas
(`scenes/3/shots/1/zoom`) y devuelve el proyecto revalidado. Nada se ejecuta: sólo se editan datos.
