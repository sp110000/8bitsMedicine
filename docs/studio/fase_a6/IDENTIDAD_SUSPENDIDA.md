# Decision record — Commercial identity suspended (December 2026)

**Executive decision:** the commercial identity of 8bitsMedicine is suspended. No replacement name has been approved, **8BM included**.

## Applied to new productions
- Removed: the previous commercial name, the slogan, corporate logos, watermark and end card.
- Kept:
  - the artistic identity **Cinematic Atlas** (look `atlas_cine`);
  - teaching elements (labels, captions, evidence register, time notes);
  - **authorship: Santiago Polo, MD**, stored in the MP4 metadata (`artist`) and in sheets and documents.
- How: `studio/brand/brand.json` now has `watermark.enabled = false` and `end_card.enabled = false` by default, plus a new `author` field and an `_estado` note. Any plan that has no explicit override produces a clean master.

## Clean masters and future identity (no repeat of the biological render)
1. The biological render (PNG master frames) **has never contained the brand**: it was composited afterwards, at final resolution.
2. New option `watermark.reserve_zone = true` (default): labels keep avoiding the identity zone even though nothing is drawn there. Placement is therefore the same with or without identity (test `test_identidad_suspendida_por_defecto_y_zona_reservada`). A future identity will not move any label.
3. To add the future identity, use **`studio.brand.apply(mp4, cfg)`**. It post-composites the watermark and end card onto the clean MP4 without touching the biological render (test `test_apply_keeps_duration_and_audio_and_ends_on_card`). It will need the new assets and texts.
4. Check carried out:
   - The three A.6 tests were re-issued clean. Their biological frames are **pixel-identical** to the earlier render (sample of 1 in 8 frames: 0 differences).
   - The identity zone of the new MP4 differs from the clean master only by codec noise (mean 1.3, against 20.5 with the earlier watermark).
   - Note: the frame cache is keyed on the engine code, so a change to `director.py` causes a full re-render even though the result is identical. That is why the future identity should be added with `brand.apply`, not by re-rendering.

## Not changed (as instructed)
- The repository, modules (`studio/brand`, `studio/cine3d`), technical identifiers and code comments.
- The old brand assets (`studio/brand/assets`) are **kept unused**.
- Previous productions and their versions are not deleted. The earlier A.6 MP4s with the watermark remain in `output/` as a superseded version.
