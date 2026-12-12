# Proposed update to the Visual Bible (A.5) — PROPOSAL, not approved

1. **Name:** «Cinematic Atlas — Un atlas que respira».
2. **Base look:** `atlas_hd2d` (4 px effective pixel, 270×480 internal) for anatomy; `atlas_pixel` (6 px, ≤5 tones) allowed for cellular and schematic shots. `atlas` v2 is kept as a reference and fallback.
3. **Pixel:** integer nearest-neighbour scaling only. Never mix pixel sizes within a shot.
4. **Outline:** navy-blue silhouette `rgb(6,8,26)`; inner edges one tone darker than the material.
5. **Text:** labels and stamps drawn at 1080×1920, outside the pixelation.
6. **Colour identity:** C-1 is peach (`pgc_peach`, opaque membrane `pgc_peach_membrane`); nucleus lilac; envelope `c1_envoltura`; nucleolus `c1_nucleolo`.
7. **Transparency (modality B)** is always labelled as a visualisation convention.
8. **Scientific rule:** a tonal step must not suggest a structure that does not exist. In case of doubt, use more tones (C).
9. **Pending:** temporal stability (flicker), to be checked in the animated test once it is authorised.
