# Phase A.6 — Real benchmark (final render of the three tests)

Conditions, identical for all three:
- CPU, no GPU: Mesa llvmpipe (LLVM 20.1.2, 256 bits), 4 cores;
- internal resolution 270×480, supersampling ss2, 110 ray-marching steps;
- look `atlas_cine`, 24 fps, H.264 `slow` CRF 16;
- renders run one at a time.

| Test | Frames | s/frame | Total time (render + encoding) | Peak RAM | MP4 |
|---|---|---|---|---|---|
| 01 Embryo (CS16 v1.2 + heartbeat + heart window) | 264 (11 s) | 1.06 | 298 s | 619 MB | 1.36 MB |
| 02 Migration (tissue + 8 mesenchymal cells + fibres + C-1 v2) | 264 (11 s) | 0.81 | 228 s | 414 MB | 0.50 MB |
| 03 Interior (C-1 v2, 3 layers, local cut) | 288 (12 s) | 0.50 | 160 s | 471 MB | 0.93 MB |
| Animatics (4 fps, ss1) | 44–48 | 0.36–0.63 | 17–28 s | — | — |

- The three tests differ in geometry and content, so these numbers **are not a speed comparison between techniques**. Each is the real cost of its own test.
- On this CPU an 11 s test costs about 4–5 minutes.
- Per-test logs: `registro_render_prueba0N.json`; frame hashes are in the `shot_hashes` field.
