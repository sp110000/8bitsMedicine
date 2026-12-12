# Phase A.6 — Cinematographic decisions (three experimental tests)

Common to all three: 9:16, 24 fps, internal resolution 270×480 → nearest-neighbour integer scaling ×4 → 1080×1920, look `atlas_cine`, H.264 (CRF 16, `-tune animation`), **no narration, music or sound** (silent MP4), **clean master: no commercial name, slogan, logo, watermark or end card** (identity suspended, see `IDENTIDAD_SUSPENDIDA.md`); author in the MP4 metadata. **They are not definitive scenes of the documentary.** Each test is **a single continuous take**: light, cut and reveal are animated within the same take (tracks `animate` / `cut.offset`). It is not a sequence of diagrams joined by dissolves.

## Look `atlas_cine` (single language, A.6 directive §1–2)
- Base: **variant C (HD-2D)**: 270×480, full ramps, quantised back-light halo, quantised depth of field snapped to the palette, navy-blue background.
- From **B**: navy-blue silhouette outline `rgb(6,8,26)`, inner edges one tone darker, and **orphan-pixel cleanup**.
- **Without ordered dithering** (removed from C): the 2×2 pattern formed a visible grid on the tissue and, with a moving camera, would drift over the surface (directive §2: avoid artificial grids).
- The same look for embryo and cell: a single identity across scales (A.5's split recommendation is withdrawn).

## Production protocol (directive §7)
1. Objective → 2. sequence description (below) → 3. animatic at 4 fps, ss1 (`animatic_0N/animatic.mp4`, `HOJA_TEMPORAL.png`) → 4. full inspection → 5. corrections (below) → 6. final MP4 → 7. time and resource log (`registro_render.json`).

## Test 01 — The breathing embryo (11 s)
**Teaching objective:** global form of the CS16 embryo (C-shaped curvature, large head, limb buds) and the heartbeat as the only biological movement shown. **Cinematographic objective:** presence, depth, temporal stability under camera motion and under changing light.
| s | Light | Camera | Content |
|---|---|---|---|
| 0–2 | Darkness: no key, fill or ambient light; only a faint rim light | Wide shot, distance 112 | Silhouette barely suggested by the rim light |
| 2–5 | The key and fill lights rise gradually (lighting reveal) | Slow dolly-in with ~35° orbit | Volume and curvature appear |
| 5–11 | Full light | Ends at distance 62, aimed between the centre and the heart | Heart beating; label «Prominencia cardíaca» from 8.1 s |
- Heart at ~150 bpm in **real time** (no compression).
- The heart window (translucent body wall) is a **visualisation convention** inherited from A.1.
- **No breathing and no embryonic movements**: «un atlas que respira» is a metaphor; nothing else moves.
- CS16 v1.2 unchanged (no anatomical modifications in this phase).

## Test 02 — C-1: a living cell (11 s)
**Objective:** show migration as an ordered change of shape, not as a sliding sphere. Mechanism `c1_migracion` (new, opt-in):
| s | Phase | What changes |
|---|---|---|
| 0–1.5 | Rest | Rounded cell, flattened contact face on the tissue |
| 1.5–3.5 | Polarisation | Elongation; narrower rear, nucleus displaced backwards |
| 3.5–6 | Protrusion | The front extends; the body stays still |
| 6–8.5 | Body displacement | The body advances; the protrusion **shortens so that its front end stays fixed** on the substrate; the tail stretches |
| 8.5–10.5 | Rear retraction | The tail shortens; slight final advance |
- **Context:** tissue with mesenchymal neighbours (scaled up so the PGC/mesenchymal-cell size ratio stays plausible), extracellular matrix fibres in the background, and fog for depth. This replaces the "platform" of A.5.
- Camera: almost fixed, slow lateral travelling (yaw 22→12°), downward pitch 36→32° so that the tissue fills the background (no horizon or edge of the block).
- **Conventions:** the type of protrusion (lamellipodium, bleb…), the timings and the size of the step are **not** attributed to human PGCs. See the evidence register.

## Test 03 — Journey into C-1 (12 s)
**Objective:** a continuous exploration inside the cell. The same cell, in the same position and with the same geometry, becomes legible layer by layer.
| s | Event | Camera |
|---|---|---|
| 0–3.4 | Opaque surface (membrane); label «Membrana plasmática» | Slow orbit, distance 38 |
| 3.4–8.6 | **Pedagogical cut** advancing in depth (a local cut sphere that does not touch the tissue): cytoplasm → nucleus with its envelope band | Dolly-in |
| 8.6–12 | **Selective reveal**: everything except the nucleolus is dimmed (ghost/dim) and the nucleolus is lifted (lift) | Close-up, distance 21 |
- Labels appear in sequence: Membrana, Citoplasma, Núcleo, Envoltura nuclear, Nucléolo.
- Caption on screen: «Corte y revelado selectivo: convenciones pedagógicas, no propiedades ópticas de la célula».
- The surface uses the opaque membrane material from A.5 (`pgc_peach_membrane`), with cytoplasm in the cut, to avoid the burnt-out cream tone.

## Corrections made after the animatic (only those that prevented evaluation)
1. **Test 01:** the initial darkness was not dark enough (ambient light 0.15 → 0). The final framing was too tight and cut off the head (end distance 54 → 62; the target was raised).
2. **Test 02:**
   - The camera was too close: the migration did not fit in the frame (distance 50 → 80).
   - A mesenchymal cell in the foreground dominated the shot; it was moved to the background.
   - After the final render, the far edge of the tissue block still read as a «plinth». Denser fog produced a hard horizon line, so it was discarded. I tilted the camera down (pitch 36°) and re-rendered test 02.
3. **Test 03:**
   - The surface was burnt out to cream; changed to the opaque membrane material.
   - The cut sphere cut into the tissue and produced a pink crescent; the sphere was raised and reduced in size.
   - The sequence went membrane translucent → cut, which made the nucleus **appear and then disappear** (the opaque cut covered it): a discontinuity. Replaced by a single cut advancing continuously, followed by the selective reveal.

## Engine changes (minimal, opt-in)
- `animate` per shot (director): light (key/fill/rim/ambient as multipliers), `lift` `dim` `ghost` `band`, and `trans.<material>`; validated; base values are restored between shots.
- C-1 v2: optional channels for protrusion extension (`div`) and tail length (`apo`). When they are 0, the shape follows the migration parameter as in A.5.
- Mechanism `c1_migracion`; look `atlas_cine`; scripts `fase_a6_planes.py`, `fase_a6_animatic.py`, `fase_a6_render.py`, `fase_a6_estabilidad.py`.
