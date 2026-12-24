# Winding-number bake (diagnosis of the eye slit)

Hypothesis: the slit at the eye bump in C comes from the self-intersections (overlapping shells) and from parity mislabelling the overlap as outside.

Test: `python3 scripts/fase_a4_hornear_nih.py output/fase_a4/derivados --n 192 --signo devanado --exacta` → `nih3d_cs16_devanado_exacta_n192`. Bake 601.9 s, SHA-256 `4df7177301cb20a7677dd127360fb9d7f193391c2b913e649b1715a1f9243997`.

Result: against `exacta_n192` (pseudonormal sign + exact distance), **only 12 of 7,077,888 voxels change sign** (640,559 vs 640,569 inside).

Conclusion: **the hypothesis is rejected.** The slit is not a sign error. It is the actual geometry of the mesh at that point (probably a thin fold or a narrow crease from the repair or smoothing), below the voxel size. Fixing it would mean editing the geometry, which this phase does not do: "no undocumented beautifying". The `devanado` option stays in `volumes.py` (opt-in, with a test) for meshes with genuinely overlapping shells.
