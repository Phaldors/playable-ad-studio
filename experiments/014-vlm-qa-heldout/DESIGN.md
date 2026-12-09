# Experiment 014: can the VLM screen check be improved, measured on items it was not tuned on?

Written and frozen **before the test set is built or any model is run on it**. Experiment [013](../013-vlm-qa-ungated-defects/README.md) is the **dev set** (78 items) and is the only data used to choose anything below.

## Candidates (all decided on the dev set, then frozen)
- **V0 production**: `studio/vlmqa.py` prompt, verdict as in production.
- **V1 score threshold**: V0's two-orientation mean score, flag when `score < T`. **Rule for T (frozen now): T = the lowest mean score of any clean dev item** (so no clean dev item is flagged). Computed from `013/results/raw_vlm.jsonl`.
- **V2 region questions**: a new prompt `prompt_regions` (written below, not edited after the first dev run): five yes/no questions, "true" = a problem: `board_not_whole` (the main play area is hidden, cut off by the screen edge, or much smaller than the screen allows), `hud_not_whole` (the title / score bar at the top is cut off or missing), `board_covered` (something sits on top of the play area and hides part of it), `error_text` (text that looks like a code error, e.g. undefined, NaN, null, [object Object]), `other_problem` (anything else that looks broken). Any `true` in either orientation = flag. Same model, same temperature.
- **V3 new gates only** (G21-G24, `studio.gates.play_area_gates`), for reference.
- **V4 V2 or V3**, **V5 V0 or V3**: what the product would flag if the VLM runs next to the gates.
If V2 on the dev set is not at least as good as V0 on dev, it is dropped without a test run.

## Test set (built once, after this file is committed)
- **Clean parents:** 24 real variants from runs that are **not** among the 15 dev parents' runs, five games (Match-3, Magic Sort, Block Blast, Merge Up, Cannon Smash), kept only if G5-G8 pass in both orientations and the page loads without errors.
- **Faults, 8 types x 12:** the five 013 types (`stray_text`, `board_blank`, `board_offscreen`, `hud_clipped`, `board_covered`, same injections) and **three types that are new for everyone** (not in the dev set, nothing tuned on them, and by construction not seen by G21-G24):
  - `dim_scrim`: a 62% black full-screen overlay with `pointer-events:none` (a stuck loading scrim); confirmed when the overlay covers the viewport.
  - `blur_scrim`: a full-screen `backdrop-filter: blur(7px)` overlay with `pointer-events:none`; confirmed likewise.
  - `board_squashed`: `#field` scaled to 15% of its height (about the same width, a thin strip); confirmed when its rendered height is under 25% of its original height.
  Each confirmed in both orientations and checked not to trip G5-G8.
- Writing the checklist of V2, I knew these three types would be in the test set. V2 asks about the dev-type faults and one open `other_problem`; it does not mention dimming, blur or squashing. Results on those three types are reported separately for that reason.

## Measures
Flag rate per type, false-flag rate on the 24 clean items (Wilson 95% intervals), for V0-V5. One pass. No change of any candidate after seeing test results.

## Adoption rule (frozen)
A candidate becomes the product's default only if on the test set: false flags on clean items **at most 2 of 24**, and recall over the five dev types **at least 15 points above V0**, and recall over the three new types **not below V0**. Otherwise it stays an option and the README says so.

## Limits (known now)
24 clean and 12 per type, CSS-injected faults, first frame only, one model, one pass, no human label. The three new types are my choice of "realistic" faults; real broken ads may fail differently.
