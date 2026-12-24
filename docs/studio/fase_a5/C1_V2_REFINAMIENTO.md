# Fase A.5 — C-1 v2 (refined, opt-in) and the four modalities

C-1 v2 is a **new instance type**, `pgc_c1_v2` (kind 9). Its GLSL is compiled **only** when a scene uses it. Without it, the shader of every existing scene is identical, character for character, to that of A.4: this was checked against commit 9c232e1, including C-1 v1.1, embryo, embryo with heart window, and tissue. C-1 v1.1 (`pgc_c1`) is kept unchanged.

## What changes in v2 (and why)

| Element | v1.1 (A.4) | v2 | Basis / limit |
|---|---|---|---|
| Cell outline | Sphere/ellipsoid + surface noise | Ellipsoid with **low-order shape modes**, stable for each cell (phase `ph`, ≤4 % of the radius). No speckle | Morphological variability between cells. Not random noise, and it does not change over time |
| Plasma membrane | Rough noise | Smooth. In migration: **lamellipodium** flattened at the front, with folds; posterior **uropod**; 2 fine filopodia | Polarised form inferred from fixed tissue (register 4, as in A.4) |
| Contact with tissue | Floating over the tissue | Flattened **contact face** against the underlying tissue (`contacto`, 0–1) | Geometric convention for showing support. The adhesion area is not measured |
| Cytoplasm | Flat in the cut | Compartment with its own identity + depth shading in the cut (§modalities) | No decorative organelles |
| Nucleus | Centred sphere | Large, **eccentric**, almost spherical (low-order modes ≤3 %). Posterior and slightly elongated in migration | Large round nucleus (morphology, 1A). The migratory deformation is interpretation |
| Nuclear envelope | Line (edge) | **Visible band** in the cut (material `c1_envoltura`) | Visual thickness is a **convention**: the real envelope (tens of nm) would be invisible at this scale |
| Nucleoli | 2 perfect spheres | **1 or 2 depending on the cell**, irregular outline (fused lobes), illustrative size and position | **Not universal:** neither the number, the size nor the position is presented as a constant. Material `c1_nucleolo` with a legible ramp |
| Peach identity | `pgc_peach` | Same. Opaque surface with the A.1 C-1 membrane ramp (`pgc_peach_membrane`) | Under neutral light the `pgc_peach` ramp burns out to cream |

## Modalities (same geometry and materials)

- **A, surface:** opaque membrane. No transparency in a single layer, so the background no longer crosses the cell.
- **B, anatomical transparency:** **a convention for anatomical visualisation, not physical transparency.** Layers are peeled (membrane → envelope → nucleolus) with transparency chosen for legibility. The tissue *behind* the cell is **not** seen through it. It must not be presented as optically realistic.
- **C, teaching cut:** a local cut affecting only the cell (a sphere centred on it; in migration it is raised so as not to cut into the tissue). New in A.5, opt-in per scene:
  - `band`: the nuclear-envelope band;
  - `cut_ao` and `cut_l`: soft darkening next to the boundaries between compartments, for depth;
  - the cut faces stop being flat.
- **D, selective reveal:** the nucleolus is highlighted (`lift`: raised tone of the highlighted material); everything else is dimmed (`ghost`, `dim`). Contrast is clearly higher than in v1.1.

## Acceptance criteria (observed; validation is the directors')

| Criterion | v2 |
|---|---|
| Nucleolus clearly visible | Yes, in B, C (when the plane passes through it) and D |
| Nucleus distinct from the cytoplasm | Yes (lilac / peach + envelope band) |
| Spatial continuity | Yes: rest ↔ migration, cameras front, lateral, high, nucleus |
| No serious artifacts, rings or background lines crossing the cell | No background line. The cut shading uses 1–2 steps (fixed earlier concentric banding by narrowing `cut_l`). The background vignette produces large, soft elliptical steps that also exist in Atlas v2 (see the art report) |
| Consistent across cameras | Yes, frontal, lateral, high and nucleus close-up |
| Works with Atlas | Yes (A.5 art variants) |
| Keeps the peach identity | Yes |
| Compatible with earlier scenes | Yes (default shader identical; 131 tests) |

## Remaining limitations

- In migration the cell is long (~3.3 r). It needs a wider camera.
- The contact face is a plane in −y of the world: it assumes the tissue lies underneath.
- The cut sphere has to be sized for each shot.
- D depends on choosing `lift` and `dim` per scene.
- Optical transparency is still not physical (see B). Solving it would mean rebuilding the renderer (not done, per the directive).

Sheet: `hojas/HOJA_C1_v11_v2.png`. Rows: v1.1 frontal, v1.1 nucleus, v2 frontal, v2 nucleus, v1.1 migration, v2 migration. Columns: A, B, C, D. v2 is also rendered from the lateral and high cameras.
