# Changelog — Phase A.6 (branch ccr-2fb3f87a-pvsg8a-fase-a6, created from A.5 2f6b937; experimental, not merged)

- **Director:** per-shot `animate` (key/fill/rim/ambient light, lift/dim/ghost/band, `trans.<material>`), validated, with base values restored between shots. Opt-in.
- **C-1 v2 (kind 9, `#ifdef C1V2` only):** optional channels for protrusion extension and tail length. When they are 0, the shape is the A.5 one.
- **Mechanism `c1_migracion`:** pedagogical migration cycle (rest → polarisation → protrusion → displacement with fixed front → rear retraction), optional mesenchymal neighbours. Evidence register 4.
- **Look `atlas_cine`:** HD-2D base without dithering, plus B's silhouette outline and stray-pixel cleanup.
- Three plans `plans/cine3d_fase_a/fase_a6_prueba0{1,2,3}.json` (generator `scripts/fase_a6_planes.py`).
- Scripts:
  - `fase_a6_animatic.py`: animatic and temporal contact sheet;
  - `fase_a6_render.py`: final MP4 with time and resource log;
  - `fase_a6_estabilidad.py`: temporal metrics.
- Tests: `tests/test_fase_a6.py` (6). Full suite: **137 passed**.
- GLSL of all reference scenes identical to A.5, and, outside FRAG_MULTI (changed in A.5), to A.4.
- No anatomical changes. No changes to the script, chapters, Anatomía, Inmunología, TTS or music. Nothing deleted.

## A.6 bis — commercial identity suspended (December 2026)
- `brand.json`: watermark and end card disabled by default; `author` field = «Santiago Polo, MD»; note in `_estado`.
- `brand.reserved_rect`: new option `watermark.reserve_zone` (default true), so labels stay in the same place with or without identity.
- `render_plan`: MP4 metadata `artist` (author), `title` and `comment=Cinematic Atlas`.
- A.6 plans renamed «Cinematic Atlas A6 …», with no brand override. The three MP4s were re-issued as clean masters (biological frames identical).
- Tests: brand tests updated (suspended identity; post-composition still available) and 1 new test. Full suite: **138 passed**.
- Record: `IDENTIDAD_SUSPENDIDA.md`.
