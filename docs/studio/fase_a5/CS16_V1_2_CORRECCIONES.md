# Fase A.5 — Embrión maestro CS16 v1.2 (CANDIDATA): correcciones y fundamentos

**v1.2 is an opt-in candidate:** `embryo_cs16` with `{"version": "1.2"}`. v1.1 stays the default and does not change by a single pixel (golden images pass). v1.0 (`embryo_cs16_v1_0`) is also kept. Nothing replaces the master until the directors decide. It is not approved, and medical validation is pending.

## 1. Method (intervención mínima)

The NIH 3D reconstruction 3DPX-016953 (CC BY 4.0; Carnegie Collection, NMHM) is used **only as a reference for external proportions and morphology**, under three rules:

- **Proportions, not size.** In each comparison the master is rescaled to the same greatest length as the reference. The real scale and the specimen are unknown (see A.4), so no absolute measurement is transferred.
- **Free placement of the reference.** The A.4 alignment had been fitted to v1.1 and would have biased the result. The rotation (z) and translation (x, y) of the reference are therefore fitted at the same time as the master. That placement is **not** part of v1.2.
- **Bounded, regularised fit of 9 proportion parameters** (`scripts/fase_a5_ajuste_v12.py`):
  - head region: scale, sagittal rotation, translation;
  - trunk thickness;
  - radius of the C-shaped curvature;
  - extent of the caudal arc;
  - mesencephalic prominence;
  - fraction by which the face and arches follow the head region.
  - Penalty for moving away from v1.1. Coarse grid search followed by 3 Nelder-Mead starts. Deterministic.

**Not copied from the mesh:** relief, grooves or any detail. All v1.1 regional structures (arches, auricular hillocks, nasal pits and rims, optic cup, limbs, heart) are kept and **move with their region**. Every structure absent from the mesh is decided by the CS16 references already verified in A.1 (`docs/studio/fase_a1/REFERENCIAS_CS16_VERIFICADAS.md`), not by the mesh.

## 2. Result (`output/fase_a5/ajuste_v12.json`)

| Parameter | v1.1 | v1.2 | Reading |
|---|---|---|---|
| head_dx, head_dy (u) | 0, 0 | +2.43, +4.59 | head region shifted dorsally and caudally relative to the trunk (≈0.6 / 1.1 mm at 10 mm) |
| head_scale, head_rot | 1, 0° | 1.014, −1.4° | practically unchanged |
| face_k | — | 0.98 | face and arches move with the head (relation kept) |
| trunk_k | 1 | 0.979 | trunk 2 % thinner |
| R_k, tail_k, mes_k | 1 | 0.997, 1.001, 1.031 | **no correction**: the data do not support changing the curvature, the caudal region or the prominence |

**Mean symmetric surface distance to the reference, each version with its own best placement:**
- v1.1: 1.653 / 1.334 u, mean **1.494 u**;
- v1.2 final: 1.340 / 1.168 u, mean **1.254 u** (**−16 %**).

These are model units at equal greatest length, not millimetres of the specimen.

**Post-fit adjustments (from visual review; documented; not fitted):**
1. **Neck** (the bridge from hindbrain to trunk) follows the head region (`NECK_F = 1`). If it stayed in place it buried the displaced pharyngeal arches.
2. **Cervical sinus** moved outward by +1.8 u (`sinus_dz`). With the head region displaced, the depression formed an artificial circular "cup" with a rim. It is now a soft, shallow depression (measured depth 0.42 u, against 1.22 u in v1.1). At CS16 the second arch covers arches 3–4, so this is plausible, but it **is pending medical validation**.
3. **Wall over the outflow tract** (`outflow_cover = 0.45 u`). See §4.

## 3. Correction by region (what changed and why)

| Region | v1.2 | Basis |
|---|---|---|
| Cranial volume | Same scale (1.014) | The fit does not support reducing it at equal length. The "much bulkier v1.1" of A.4 came largely from the alignment fitted to v1.1, not from the proportions |
| Trunk proportions | 2 % thinner | Reference fit |
| Flexures / C-shaped curvature | Head region more dorsal over the trunk; C radius unchanged | Reference fit; the cervical flexure follows from where the head sits |
| Dorsal silhouette | Follows from the above | — |
| Caudal region | No change (tail_k 1.001) | The fit does not support it. In the silhouette the master's caudal end runs about 2 u further than the reference; **listed as a residual, not corrected**. The difference could be in the specimen, the mesh smoothing or the placement |
| Limbs, hand and foot plates | No change in shape (they move with the trunk). No digital rays | Rays are not named until CS17 (A.1); the reference shows them absent as well |
| Visceral prominences | Unchanged (hepatic difference ≈0) | Fit |
| Craniofacial | Kept: nasal pits and rims, 6 auricular hillocks, optic cup, arches 1–3 | **Not deleted** although the smoothed mesh does not show them: their absence in a ZBrush-smoothed mesh does not prove they are absent. CS16 references verified in A.1 (UNSW) |

**Laterality:** still **unknown**. The reference was only rotated, never mirrored.

## 4. Internal mechanisms (`output/fase_a5/coherencia_interna.json`)

Separation is kept: the **body surface** (`nest`) and the **heart** (its own surface outside `nest`, with `beat`). No internal organ was deformed. The table gives the fraction of each structure that ends up outside the corrected body surface.

| Structure | v1.1 | v1.2 (initial) | v1.2 final |
|---|---|---|---|
| Neural tube, notochord, aorta, gut, mesentery, mesonephros, gonadal ridges | 0 % outside | 0 % | 0 % (minimum clearance ≥0.47 mm) |
| Heart cavities | 0.08 % (≤0.002 mm) | **1.5 %** (outflow tract, ≤0.03 mm) | **0 %** (clearance 0.056 mm) |
| Eyes | rest on the surface (by design) | same | same |

The outflow tract was exposed because the first arch, which covered it in v1.1, rises with the face. Body wall was added **only over the tract**; the heart was not moved. The relation between outflow tract, aortic sac and the floor of the arches needs **medical review**.

**Heartbeat:** the evidence register by component **does not change** (`mechanisms.latido`):
- rate ≈150 bpm: 1A (functional, ultrasound);
- rhythmic contraction: 1B;
- 12 % amplitude: 4 (pedagogical convention);
- atrium → ventricle → outflow sequence: 4 (qualitative).

Each component keeps its own degree of evidence.

## 5. Provenance of the components (v1.2)

- **External surface:** Studio's own schematic model. Proportions adjusted against a human CS16 morphological reference (NIH 3D 3DPX-016953, CC BY 4.0, attribution in the record from A.4). **No geometry from the mesh is incorporated.**
- **Internal structures and heart:** reconstruction by Studio (A.1). They do not come from the NIH reconstruction and must not be presented as if they did.

## 6. Comparison

`hojas/HOJA_CS16_v11_NIH_v12.png` shows v1.1 | NIH (original mesh, raster, rigid placement only) | v1.2. Views:
- left and right lateral;
- ventral and dorsal;
- anterior oblique;
- lateral and anterior cranial;
- hand, foot, cardiac, caudal.

It also includes the full v1.1 and v1.2 (eyes, heart behind a window).

`hojas/silueta_v12_nih.png` overlays the silhouettes (lateral and frontal).

**Observed (v1.2 against v1.1):** the head region sits more dorsal over the trunk; the arch region is more exposed in lateral view; there is a cleft between the arches and the heart prominence, as in the reference. **Interpreted:** the change brings the profile closer to the reference, and its anatomical validity has to be judged by the medical director.

## 7. Limitations

- Global metric only. The 9 parameters cannot capture local differences: the caudal end, the shape of each vesicle.
- The fit is sensitive to the reference placement: v1.1's best placement turns 50.7°, v1.2's 36.6°.
- A single specimen of unknown identity and scale.
- The post-fit adjustments (2) and (3) come from visual and geometric review, not from measurement against the specimen.
