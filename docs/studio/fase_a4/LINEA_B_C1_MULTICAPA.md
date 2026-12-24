# Fase A.4 — Line B: multilayer cell visualisation (C-1 prototype)

**Opt-in.** Without `"render": {"layers": >1}`, the generated shader is identical character for character to the previous one; the only difference is NMAT going from 38 to 40, because two materials were appended at the end. Earlier scenes and golden images are unchanged: **124 tests pass**.

## Design
- **Structures:** membrane, cytoplasm, nuclear envelope, nucleus (nucleoplasm), nucleolus. No decorative organelles.
- **Peeling by layers** (`gPeel`):
  - layer 1 = plasma membrane (and generic translucent prims);
  - layer 2 = nuclear envelope;
  - the nucleolus is opaque.
  - Each layer is composited with its own transparency (`MULTI_TRANS`) and fresnel.
- **Compartments with their own identity:** `uInner` maps each envelope to its interior material (`pgc_peach`→`c1_citoplasma`, `pgc_peach_nucleus`→`c1_nucleoplasma`). A cross-section or a ray that is inside takes the compartment's material, not the envelope's.
- **Four modalities on the same geometry and materials:**
  - **A** surface (v1.1);
  - **B** anatomical transparency (`layers: 3`);
  - **C** pedagogical cut (normal plane + local sphere `uCutS`, so the cut affects only the cell);
  - **D** selective reveal (`focus`, `ghost`, `dim`).
- **Director API:** `"render": {layers, trans, focus, inner, tau, ghost, dim}`, validated. `cut.sphere` follows an anchor.

## Results (sheet `hojas/HOJA_C1_multicapa.png`, 24 shots)

| Criterion | Status (observed; directors validate) |
|---|---|
| Nucleolus clearly visible | yes in B, C and D; hidden in v1.1 |
| Nucleus distinct from cytoplasm | yes (violet / peach) |
| Spatial continuity | yes across cameras and in migration |
| No horizon line or rings inside the cell | the v1.1 background line is removed in B; a dark nuclear-envelope rim remains (fresnel) |
| Consistent across cameras | lateral, posterior, overhead, high oblique: yes. The low oblique camera fell inside the tissue and was replaced |
| Works with Atlas | yes |
| Keeps C-1 colour identity | yes (peach and lilac ramps) |
| Compatible with earlier scenes | yes (identical default shader) |

## Artifacts and limitations
- C: the cut faces are flat, without shading.
- D: the contrast is modest because the nucleolus ramp is dark.
- B: tissue behind the cell is not visible through the cell.
- The nuclear-envelope rim may read as a line.

## Cost (CPU llvmpipe, 540×960 ss2)

| Shot | v1.1 | multilayer 3 | cut | reveal | multilayer 2 |
|---|---|---|---|---|---|
| frontal | 0.540 s | 0.544 | 0.503 | 0.595 | 0.549 |
| close-up | 0.611 s | 0.735 (+20 %) | 0.502 | 0.738 (+21 %) | 0.653 |

This is well below the ×2 limit.

## Reuse proposal (not implemented)
- **Future entities** (receptors, ligands, transcription factors, vesicles, chromatin…) are placed *inside a compartment* through `inner`/focus. The compartment provides the context of position and of relative transparency.
- **Gene expression** should not be shown as a colour change. Multilayer lets the expression product appear *in* the right compartment: the nucleus for the factor or the RNA, the cytoplasm for the protein, the membrane for the receptor. The concept stays separate from the anatomical material.
- **Next step if approved:** shading of the cut faces, a lighter nucleolus ramp in D, and a softer envelope rim.
