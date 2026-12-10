# BioScene DSL v0.1

Lenguaje declarativo (JSON) para describir mecanismos médicos sin programar fotogramas. Diseñado para que un LLM pueda generar un archivo completo y el motor lo convierta en video. Validación: `python -m studio validate archivo.bioscene.json` (JSON Schema en `studio/engine/dsl.py` + comprobaciones semánticas: estructuras, comportamientos, grupos y anclajes existentes).

## Esqueleto
```json
{
  "bioscene": "0.1",
  "meta": {"series": "embriologia", "unit": "U1 · GAMETOGÉNESIS", "episode": 1, "topic": "..."},
  "science": {"objective": "...", "audience": "...", "mechanism": "...",
              "claims": [{"text": "...", "evidence": "humano|primate|animal|consenso|hipótesis", "refs": ["id"]}],
              "simplifications": ["..."], "references": [{"id": "...", "cite": "...", "verify": true}],
              "structures": [], "sequence": [], "clinical": "..."},
  "review": {"status": "borrador|pendiente|aprobado|rechazado", "approved_by": null, "date": null},
  "output": {"duration": 60},
  "narration": {"voice": "kokoro:em_alex", "speed": 1.0, "max_speed": 1.12, "align": "auto"},
  "worlds": {"sagital": {"structures": [{"id": "emb", "type": "embryo_sagittal", "x": 180, "y": 288, "fold": 0}]}},
  "scenes": [ ... ]
}
```

## Escena
| Campo | Significado |
|---|---|
| `world`, `narration` | mundo usado y texto narrado (la voz fija la duración) |
| `hud` | `{"stage": "Semana 4", "scale": "Embrión"}` |
| `transition` | `dither` · `section` (plano de corte) · `iris` · `cut`, con `duration` |
| `set` | parámetros de estructura al inicio de la escena |
| `animate` | `{"structure", "param", "from", "to", "start", "end", "ease"}` (p. ej. `fold`, `growth`, `reveal`) |
| `camera` | fotogramas clave `{"at", "x","y" \| "target": ancla \| "follow": grupo, "zoom", "ease"}` |
| `entities` | grupos `{"id","type","count","at","spread","r","state"}` o `{"id","from_previous":true}` (continuidad entre escenas) |
| `events` | `{"at","group","do": comportamiento, ...parámetros}` |
| `fields` | difusión de señales `{"source", "rate", "life", "bind_to": grupo}` |
| `labels` | `{"text","anchor","at","until","side","style": name\|process\|evidence\|alert}` |
| `spotlights` | iluminación selectiva `{"target","radius","at","until","strength"}` |

**Tiempos** (relativos a la escena): `2.5`, `"start"`, `"end"`, `{"pct":0.5}`, `{"sentence":1,"edge":"end","offset":0.2}`, `{"word":"alantoides","offset":-0.1}` (requiere alineación; insensible a tildes).
**Espacio**: `"emb.pgc_zone"` (anclaje), `"@pgc"` (centroide de grupo), `[x, y]` (mundo; el lienzo nativo es 360×640).

## Ejemplo: migración de CGP por el mesenterio dorsal
```json
{"id": "mesenterio", "world": "corte", "narration": "Ascienden por el mesenterio dorsal...",
 "entities": [{"id": "pgc", "from_previous": true, "at": "gut.wall", "respace": 0.5}],
 "events": [{"at": 0, "group": "pgc", "do": "follow_path", "path": ["gut.wall", [180, 304], [180, 278]], "duration": 4.2},
            {"at": {"word": "SCF"}, "group": "pgc", "do": "bind"}],
 "fields": [{"source": "grR.surface", "rate": 3, "bind_to": "pgc"}],
 "camera": [{"at": 0, "x": 180, "y": 288, "zoom": 1.08}, {"at": {"word": "SCF"}, "follow": "pgc", "zoom": 4.2}]}
```

## Catálogo
`python -c "from studio.engine.components import catalog; import json; print(json.dumps(catalog(), ensure_ascii=False, indent=1))"` lista estructuras (nivel, capa, parámetros, anclajes) y tipos de entidad. Hoja visual: `python -m studio library -o biblioteca.png`.

## Versionado
`bioscene` declara la versión; el motor rechaza versiones no soportadas. Cambios incompatibles ⇒ nueva versión mayor con migrador.
