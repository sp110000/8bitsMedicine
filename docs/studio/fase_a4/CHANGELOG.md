# Changelog — Fase A.4 (experimental, branch ccr-2fb3f87a-pvsg8a-fase-a2; not merged)

## Added
- `looks.py`: materials `c1_citoplasma`, `c1_nucleoplasma`, appended at the end of BASE.
- `sdf.py`: `compile_scene_ex(..., multicapa=False)`, `Gen(peel=)`, `_resolve_ifdef` (the default shader is unchanged).
- `renderer.py`: `FRAG_MULTI` (layer peeling, compartments, local spherical cut, selective reveal); `Renderer3D(layers, trans_override, inner, focus, tau, ghost, dim)`.
- `director.py`: scene option `render` (validated), `cut.sphere`.
- `masters/embryo_cs16.py`: parameters `surface_only`, `body_volume`.
- `volumes.py`: signs `paridad` and `devanado` (winding number), `exact=True` (exact distance near the surface); default path unchanged.
- Scripts `scripts/fase_a4_*.py` (audit, alignment, bake, views, conversion error, benchmark).
- Plans `plans/cine3d_fase_a/fase_a4_*.json`.
- `data/externos/nih3d_3DPX-016953/PROCEDENCIA.json` + extracted metadata (e-mail redacted). The STL and HTML are not in Git (Drive backup).
- `tests/test_fase_a4.py` (9 tests). Total 124 passed.

## Not changed
Production, the master embryo, scientific scripts, storage.py, EP00, audio and music.
