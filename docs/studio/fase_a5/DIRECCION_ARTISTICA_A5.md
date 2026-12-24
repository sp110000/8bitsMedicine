# Phase A.5 — Art direction: «Cinematic Atlas — Un atlas que respira»

Three variants with **identical geometry, camera, composition and labels** (plans `fase_a5_arte_{A,B,C}.json`; generator `scripts/fase_a5_plan_arte.py`). Sheet: `hojas/HOJA_ARTE_ABC.png`. Subjects: full embryo, cranial close-up, C-1, cell cut, migrating C-1. Final output 1080×1920.

| | A Atlas v2 | B Atlas Pixel | C Atlas HD-2D |
|---|---|---|---|
| Internal resolution | 540×960 | 180×320 | 270×480 |
| Effective pixel (final px) | 2 | 6 | 4 |
| Scaling | Nearest-neighbour, integer | Same | Same |
| Quantisation | Full ramps per material | ≤5 tones per material, no dithering | Full ramps + ordered 2×2 dithering |
| Edges | Atlas v2 | Navy-blue silhouette outline (`silueta`) + inner edges one tone darker | Selective: dark tone of the material itself |
| Shadows | Soft | Hard, stepped | Medium, quantised |
| Extras | — | Orphan-pixel cleanup | Quantised rim glow; depth of field re-snapped to the palette |
| Cost (s/frame, CPU llvmpipe, ss2) | 0.67–2.76 | 0.09–0.32 | 0.41–1.04 |
| Mobile legibility (labels at final resolution) | Good | Good; very coarse anatomy in the cranial close-up | Good |

Costs come from `benchmark_a5.json`, measured on this CPU (no GPU). They are not comparable to a GPU machine.

## Observations (subjective; to be validated by the directors)
- **A** reads as conventional 3D illustration. This is the problem the directive points out.
- **B** is unmistakably pixel art and has the strongest identity. In the embryo and the cranial close-up, however, the 5-tone steps generate large patches that can be **confused with anatomical structures** (a scientific risk). It works very well on the cell, the cut and migration.
- **C** keeps the anatomical reading and shows a visible pixel at 4 px. Its identity is weaker than B's.

## Recommendation (grounded, not binding)
A **hybrid within the existing parameters, with no new architecture**: C as the base for anatomical shots (embryo, close-ups), because step shading must not invent reliefs; B's silhouette outline and orphan cleanup on all subjects; full B for cellular and schematic shots, where large flat surfaces carry no misleading information. If a single look is required: **C**.

## Cross-subject identity (proposal)
Same navy-blue background and vignette, same palette ramps for each material, same integer-pixel scale within a scene, labels always drawn at final resolution (never pixelated), and the same register/evidence stamp.

## Temporal stability
**Not demonstrated.** Only stills were rendered. Ordered dithering (C) and quantised DOF are candidates for flicker. This will have to be measured in the authorised animated test, which was not produced in this phase, as instructed.

## Known minor limitations
- In close-ups the vignette produces large elliptical steps (A and C).
- B's camera in the cranial close-up loses fine detail at 6 px.
