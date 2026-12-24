# Changelog — Fase A.5 (branch ccr-2fb3f87a-pvsg8a-fase-a5, experimental, not merged)

- CS16 master: version `1.2` opt-in (head/face/trunk proportions fitted against NIH 3DPX-016953 as a reference; `sinus_dz`, `outflow_cover`). v1.1 identical (golden tests).
- New instance `pgc_c1_v2` (kind 9, `#ifdef C1V2`); the default GLSL is identical to 9c232e1.
- Renderer: envelope band, cut shading, focus lift; `trans_override` for a single layer.
- Looks `atlas_pixel` and `atlas_hd2d`; `pixelize` gains silhouette/selective edges, orphan cleanup, quantised rim glow, palette-snapped DOF.
- Director: `upscale` (1–8) and new render keys validated.
- New materials `c1_envoltura`, `c1_nucleolo`.
- Tests: `tests/test_fase_a5.py` (7). Full suite: 131 passed.
- Scripts `scripts/fase_a5_*.py`; plans `plans/cine3d_fase_a/fase_a5_*.json`.
- Nothing was deleted; earlier versions are kept.
