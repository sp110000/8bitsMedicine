# Fase A.4 — Línea A: malla NIH 3D «Carnegie Human Embryo Stage 16» (3DPX-016953)

Experimental line. **The mesh is not incorporated into production and does not replace the master embryo.** Validating anatomy and cinematography is for the medical and art directors to decide; the tests do not approve quality.

## 1. Provenance and licence (verified on the entry page, 2026-12)

| Field | Value | Status |
|---|---|---|
| Entry | https://3d.nih.gov/entries/3DPX-016953 | verified |
| ID | 3DPX-016953 (submission 46023) | verified |
| Author / account | kbrowne (contact e-mail withheld for privacy) | verified |
| Attribution required by the entry | "Carnegie Collection of Embryology, Archives of the Human Developmental Anatomy Center, National Museum of Health and Medicine, Silver Spring, MD" | verified |
| Licence | `CC-BY` field, linked to CC BY 4.0 (the FAQ says licensing varies by entry) | verified |
| Modification / audiovisual / commercial use | allowed under CC BY 4.0 with attribution and an indication of changes | derived from the licence |
| Dates | created 2022-03-18, modified 2022-04-26; version 3.02 | verified |
| Software | 3D Slicer (segmentation), ZBrush (CAD) | declared |
| Repair | `meshRepairModel=true`: "Repaired for 3D printing by NIH 3D" | declared |
| Formats | glb, 3mf, wrl, stl, blend | verified |
| Specimen number, source data, units, scale, DOI | **unknown** | not available |
| Raw input `Stage_16.stl` | `makeRawDataAvailable=false`; not downloaded | — |
| terms-of-use / disclaimer / policies pages | HTTP 404 | — |

Downloaded file: `stage_16-repaired-nih3d.stl`, 4,554,884 B. SHA-256 `88a3a5b0995cbc0041a5b425319b79c313fc9f559c43999ff565a0f5c7d8a5cf`. Its MD5 matches the published eTag `ec245166bcb857dbfaf016e39a5f9a55`.

The full record is in `data/externos/nih3d_3DPX-016953/PROCEDENCIA.json`. The original is kept intact (gitignored; Drive backup). Every transformation is a script listed in `MANIFIESTO.md`.

## 2. Scientific audit

- **Identity and stage:** labelled Carnegie stage 16 of the Carnegie Collection. The specific specimen is unknown, so it cannot be tied to a series or a published measurement.
- **Method:** segmentation in 3D Slicer followed by ZBrush work. The original data (histological series? MRI?) is not declared. **Unknown.**
- **Scale and units:** unknown. Extent is about 260 units. For the comparison I *assumed* a greatest length of 10 mm (the same assumption as v1.1), which gives 0.03842 mm per unit. **This is an assumption, not a measurement.**
- **Repair and simplification:** repaired for printing, and the surface is strongly smoothed (ZBrush). It is a single closed, external shell. **It is a printable mesh, not a complete anatomical reconstruction:** it has no internal organs, no separate tissues, and fine relief (digital rays, auricular hillocks, nasal pit) is lost or blurred.
- **Artifacts:** NIH reports 382 self-intersections (I did not measure this myself). At the eye bump they create a slit after conversion (see §5). Left/right handedness relative to the real specimen is **unknown**: it was rotated, not mirrored.

## 3. Geometric audit (`auditoria_malla.json`)

| Measure | Value |
|---|---|
| Triangles | 91,096 |
| Vertices (welded) | 45,548 |
| Degenerate triangles | 0 |
| Open edges | 0 |
| Non-manifold edges | 0 |
| Orientation consistent | yes |
| Components | 1 |
| Normals | outward |
| Mean edge length | about 77 µm (at the 10 mm assumption) |

**Alignment to v1.1** (`alineacion.json`): rotation Y 180°, uniform scale 0.15208, rotation Z −22°, translation [3.276, −1.424, −0.084]. Surface-to-surface distance from NIH to v1.1: mean 0.308 mm, p95 0.802 mm, max 1.383 mm; 42.7 % of the NIH surface lies outside v1.1.

## 4. Conversion to the volumes channel (`error_conversion.json`, `horneado_nih.json`)

| Volume | Voxel | Bake | Texture f32 | Mean err. | p95 | Hausdorff | Normal err. mean/p95 |
|---|---|---|---|---|---|---|---|
| n128 | 82.3 µm | 68 s | 8.4 MB | 31.3 µm | 67.6 | 291 | 5.15° / 12.2° |
| n192 | 54.7 µm | 674 s | 28.3 MB | 31.0 | 66.8 | 192.5 | 4.58° / 10.4° |
| paridad n192 | 54.7 µm | 601 s | 28.3 MB | 30.9 | 66.2 | 192.5 | 4.29° / 10.2° |
| **exacta n192** | 54.7 µm | 662 s | 28.3 MB | 30.7 | 66.3 | 195.5 | **2.53° / 6.74°** |

The measurement floor is about 20–30 µm, because distances are measured to the vertices of the original mesh. The pits in volume C were not sign errors, since parity did not remove them. They were removed by computing the exact point-to-triangle distance near the surface. I did not raise the resolution beyond n192: the gain from n128 to n192 is in the maximum error, not the mean.

Sign by **winding number** (`sign="devanado"`) was added for the self-intersecting regions. It ruled out a sign error at the eye slit (see `HORNEADO_DEVANADO.md`).

## 5. A/B/C comparison (sheets in `hojas/`)

- **A** = master v1.1 (SDF).
- **B** = original NIH mesh, drawn by direct raster.
- **C** = NIH mesh converted to the hybrid channel (`exacta n192`), with the `body_volume` surface.

All three use the same assumed scale, the same orientation, camera, resolution and lighting, in neutral light and in Atlas v2. Views: left and right lateral, ventral, dorsal, anterior and posterior oblique, three cranial close-ups, hand, foot, cardiac region and caudal region.

**Observed in the reconstruction (B and C):**
- mesencephalic dome and distinct brain prominences;
- tight C-shaped curvature with cervical flexure;
- small eye bump;
- shallow pharyngeal arch grooves;
- hand paddle **without** digital rays;
- foot bud smaller than the hand;
- tapering caudal end;
- large cardiac and hepatic prominences.

Not observed: auricular hillocks, a distinct nasal pit.

**Observed in A against B (same assumed length):** v1.1 is clearly bulkier, with a thick trunk and head.

**Interpretation (not observation):**
- The stage 16 morphology in B is consistent with the expected stage features: a hand plate without rays and a foot that lags behind.
- The absence of auricular hillocks and nasal pit may be due to smoothing, not to the specimen.
- The proportion difference with v1.1 suggests v1.1 overstates the volume, but it depends on the 10 mm assumption and on how representative the specimen is.

**C against B:** faithful in overall form. Defects:
- a sharp slit at the eye bump, probably at the self-intersections;
- slight voxel staircase in deep creases.

The v1.1 anchors (eye, heart, hand…) do not match the NIH anatomy, so the close-ups use NIH-specific targets (`objetivos_nih.json`).

**Artistic (neutral and Atlas v2):** the NIH surface reads as more "real" and less cartoonish; in Atlas v2 the smoothing gives it a clay-like look. No geometry was beautified.

## 6. Benchmark (540×960 ss2, median of 5, CPU llvmpipe — no GPU)

| Configuration | s/frame |
|---|---|
| v1.1 complete | 2.462 |
| v1.1 surface only | 2.078 |
| NIH n128 | 0.330 |
| NIH n192 | 0.338 |
| NIH exacta n192 | 0.354 |

The volume is about 7× faster per frame than the analytic SDF. The cost is 28 MB of texture and about 11 min of bake time, once.

## 7. Integration options and recommendation

1. **Morphological reference** for correcting v1.1 (proportions, flexures, limbs): **recommended**.
2. **Complete external geometry:** only for the external surface. Smoothing and the unknown scale limit it.
3. **Source of regions:** not reliable without segmentation; there are no internal structures.
4. **Hybrid base** (NIH external surface + Studio internal organs, each with its own provenance and evidence class): **feasible**, but it needs organs re-placed to fit the thinner body, and medical validation. Studio-generated internal organs must never be presented as coming from the reconstruction.
5. **Reference for correcting v1.1:** the same as 1. This is the low-risk path.

**Recommendation (not final; the directors decide):** integrate it as a morphological reference now (option 1/5), and evaluate option 4 as a separate prototype after medical review. **Do not adopt it as the definitive master.**

## 8. Limitations

- Scale and units unknown; 10 mm assumed.
- Specimen unknown.
- ZBrush smoothing and printing repair.
- 382 self-intersections, with the eye artifact.
- Handedness unknown.
- No internal anatomy.
- Benchmark is CPU only.
- Visual observations are mine and need validation.

**Winding-number bake:** this ruled out a sign error as the cause of the eye slit (12 voxels changed). See `HORNEADO_DEVANADO.md`.
