# Clarifications on performance and negative results (A.5 §10)

- **No universal speed-up is claimed.** The ~7× from A.4 (volumetric vs analytic SDF) was measured on *different geometries* (NIH mesh vs master). It is not a property of the renderer.
- **Eye slit:** neither parity nor the winding sign (`devanado`, 12 voxels changed) removed it. This rules out those two hypotheses; it **does not prove** its exact geometric cause. Unconfirmed hypotheses still open: thin open/folded mesh at the optic cup; insufficient sampling resolution (n192).
- A.5 timings: `benchmark_a5.json` (CPU llvmpipe, ss2, 3 repetitions). C-1 v2 costs ~5–45 % more than v1.1 depending on the modality.
