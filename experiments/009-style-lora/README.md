# 009: style LoRA for sprite generation (feasibility + integration)

**Question:** can a small style LoRA, trained locally on our *own* drawn pack, produce consistent game sprites that plug into the existing asset-pack flow?
**Answer (n small):** yes, end to end. Honest limits below.

## Setup
- Base: `black-forest-labs/FLUX.2-klein-base-4B` (Apache 2.0), trained and run with `mflux` 0.24 (MLX) on an M5 Pro, 48 GB. venv lives outside the Drive folder (`~/pa_lora/venv`).
- Data: 20 sprites from our own `test-assets/jelly-critters` pack (characters, items, hazards, tiles), flat grey backdrop, 512 px, one caption each with the rare token `jellycrit` (`make_dataset.py`, `data/`). No third-party or company art.
- Training (`train.json`): LoRA rank 16, 600 steps (30 epochs, batch 1, lr 1e-4), gradient checkpointing. **About 55 minutes**, ~3 s/step; adapter 77 MB. Outputs (checkpoints, previews, loss) are in `~/pa_lora/train` and not committed.
- Generation: ~30 s per 512 px sprite (30 steps), LoRA adds ~1 s.

## Result 1: style consistency (`compare.py`, 4 held-out subjects, 1 seed)
Same prompts and seeds, with and without the adapter. Without it the four subjects came out in four different looks (realistic dark-outline pineapple, blue glass chest, glassy mushroom, glossy gold key). With it all four share one look: flat bright colors, white sticker outline, round shapes, simple faces on characters, i.e. the look of the training pack. Judged by eye, n=4, one seed, no blind test, no embedding metric yet.

## Result 2: quality gate (`studio/artgen.py`)
Keying the grey backdrop out (soft alpha) + gate: subject size 25-97% of the frame, not touching the border, one connected subject, clean border alpha. The first version of the gate rejected thin/branching shapes (keys, mushrooms) because it required bounding-box fill; it was recalibrated **after seeing these results** (same caveat as the G6/Gp thresholds). After recalibration: LoRA 3/4, no-LoRA 3/4 pass; the LoRA pineapple fills the whole frame and is correctly rejected.

## Result 3: integration (`make_pack.py`)
5 tile sprites (apple, gem, plum, clover, orange) generated with up to 3 seeds each, gated and imported into an asset pack (`assets.add_image`, so existing validation, WebP re-encode and size budget apply). Match-3 rendered with the pack: all gates G1-G17 pass, 199 KB HTML, no page errors. Known flaw: the purple plum is low-contrast on the purple jelly tile; a per-sprite contrast check against the tile colors is still missing.

## Not done / caveats
- n is tiny; no blind human comparison; no automatic style-consistency metric (CLIP/judge) yet.
- Only the tile role was generated; characters/backgrounds untested.
- No studio button yet ("Generate art pack"); the flow is script-driven.
- Style is the pack's own style, not any company's. A company's art (e.g. a commercial game) must not be used for training.
