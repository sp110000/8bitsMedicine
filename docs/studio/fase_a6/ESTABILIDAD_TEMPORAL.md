# Phase A.6 — Temporal stability report for the pixel art

Measured on the **real frames** of the final render (1080×1920 masters), sampled on the internal grid of 270×480 «art pixels», with `scripts/fase_a6_estabilidad.py`. Files are in `estabilidad/`: series, a map showing where flicker occurs, and JSON.
**It does not replace watching the video.** The numbers locate and compare defects; they do not approve quality.

Metrics:
- **change:** pixels that change between consecutive frames (legitimate motion included).
- **reversal:** A→B→A pattern in 3 frames, i.e. one-frame flicker.
- **isolated:** reversals whose neighbours do not change (point twinkle).
- **quantisation jump:** >25 % of the image changing at once.

| Test | Mean change | Mean reversal (max) | Isolated per frame, mean (max) | Quantisation jumps |
|---|---|---|---|---|
| 01 Embryo (camera in motion + heartbeat + light ramp) | 3.3 % | 0.15 % (0.75 %) | 43 (119) of 129,600 | 0 |
| 02 Migration (almost fixed camera) | 0.43 % | 0.011 % (0.03 %) | 7 (18) | 0 |
| 03 Interior (dolly + advancing cut + reveal) | 2.6 % | 0.03 % (0.2 %) | 2.4 (19) | 0 |

## Controlled diagnostic (test 01, fixed camera, 2 s)
| Condition | Change | Reversal | Isolated |
|---|---|---|---|
| Heartbeat off | **0** | **0** | **0** |
| Heartbeat on | 1.1 % | 0.09 % (max 0.77 %) | 3.2 |
→ With nothing moving, the renderer and the quantisation are **fully deterministic**: there is no noise or flicker of their own.

## Findings by criterion (directive §5)
| Criterion | Result | Assessment |
|---|---|---|
| Pixel flicker | Present only with motion | In 01 it grows as the camera approaches (isolated twinkles from ~1/frame at 0 s to ~80/frame at 8–9 s), concentrated on the heart and its window and on the outline of the body. Each event affects 1 cell out of ~130,000; whether it is perceptible must be judged by watching the video |
| Contour instability | Present, slight | Silhouette crawl of one pixel when the camera moves: inherent to point sampling at 270×480 |
| Abrupt quantisation changes | No jumps (>25 %) | The light ramp of 01 is quantised into steps (visible as tonal bands during 2–5 s). It is intentional and reads as a stepped reveal |
| Dither-pattern drift | **Eliminated by design** | `atlas_cine` has no dithering |
| Details appearing and disappearing | Not detected as systematic | In 03 the nucleus appears when the cut reaches it: this is content, not a defect (corrected in the animatic, see decisions) |
| Shadow stability | Stable in 02/03 (fixed light relative to the camera) | In 01 the shadows move with the camera because the key light is tied to it (`camera_key`) |
| Material continuity | Stable | No material changes from one frame to the next outside the cut and the heart window |
| Smoothness of movement | Adequate in 02/03 | **Heartbeat:** the systolic upstroke of the `beat` operator lasts ≈0.042 s (≈1 frame at 24 fps), so the contraction reads as a **one-frame jump**. This is the main temporal defect detected |
| Legibility during camera movement | Labels are drawn at final resolution and do not flicker | Captions are fixed |

## Proposals (not applied; they need authorisation)
1. **Heartbeat at 24 fps:** lengthen the upstroke of the convention to ≥3 frames, or sample the beat with sub-frame averaging (temporal supersampling) only on the beat. The rate (1A) would not change; the waveform is a register-4 convention.
2. **Camera crawl:** if it is perceptible on mobile, add quantisation **hysteresis** (keep a cell's previous tone when its level is close to the threshold) or move the camera along integer-pixel steps. Both are local interventions in `pixelize`, not a new renderer.
3. Do not declare temporal stability solved: these are three short tests on CPU. Final validation belongs to the direction after watching the MP4s.
