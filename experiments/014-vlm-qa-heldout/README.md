# Experiment 014: improving the VLM screen check, measured on items it was not tuned on

Design frozen before the test set existed: [DESIGN.md](DESIGN.md) (commit `8b58a98`). Dev set = [013](../013-vlm-qa-ungated-defects/README.md). Test set = 117 new items from runs that are not 013's parents: 25 clean + 8 fault types x 12 (`dim_scrim`: 8). Raw answers in `results/`; `build_dataset.py`, `run_vlm.py`, `run_gates.py`, `analyze.py`.

Deviations from the design, both forced by its own rules: 25 clean parents instead of 24 (five per game), and 8 `dim_scrim` items instead of 12 (a 62% dim also drops the CTA contrast gate G6, and the design drops items that trip G5-G8).

## Test result (gemma4:26b, one pass; flag = not PASS; V1 = mean score below T = 93, the lowest clean dev score)

| | V0 production | V1 score < 93 | V2 region questions | V3 gates G21-G24 | V5 V0 or V3 |
| --- | --- | --- | --- | --- | --- |
| clean ads flagged | 0/25 | **0/25** | **7/25** | 0/25 | 0/25 |
| 5 dev-set fault types (60) | 35 | **49** | 50 | 60 | 60 |
| 3 new fault types (32) | 5 | **25** | 18 | 0 | 5 |
| all faults (92) | 40 | **74** | 68 | 60 | 65 |

Per new type (V0 / V1 / V2 / gates): `blur_scrim` 2 / 12 / 4 / 0 of 12, `board_squashed` 3 / 10 / 11 / 0 of 12, `dim_scrim` 0 / 3 / 3 / 0 of 8. The gates are circular on the five dev types (written for them) and blind to all three new types, as designed.

## Against the frozen adoption rule
- **V2 (region questions): rejected.** 7 of 25 clean ads flagged (limit 2). It helps on `board_squashed` but is too noisy.
- **V1 (score threshold): adopted.** 0/25 false flags; recall on the five dev types 49/60 against 35/60 (+23 points, rule: +15); recall on the new types 25/32 against 5/32. `studio/vlmqa.py` now takes `PASS_SCORE = {"gemma4": 93}`; any other model keeps the old 78.

## What to be careful about
- **The margin is zero.** Clean ads score 93-95 in both sets, and T = 93 is the lowest of them: three clean test ads score exactly 93, and at T = 94 three of 25 are flagged. The threshold works because this model gives clean ads a nearly constant score, which depends on the model, the prompt (its "82-96" hint) and temperature. Change any of them and T has to be measured again.
- **It does not generalize to every kind of clean ad.** On [012](../012-vlm-qa-accuracy/README.md)'s clean set (48 renders across 10 modules and 3 styles) the same threshold flags **8 of 48 clean ads (17%)**, against 0/25 here. That check was made after the adoption decision and is not part of the frozen rule; it is the reason the Studio note now says "wrongly flags 8 of 48 clean ads". Over 012 and 014 together: 8 of 73 clean ads (11%).
- On 012's CTA faults the new threshold gives: missing 12/12, off-screen 12/12, covered 10/12 (was 5), washed-out 8/12 (was 1), tiny 1/12 (was 0).
- The VLM still misses most dimming (3/8) and a clipped HUD (2/12, the gates catch 12/12); in the product the gates and the VLM run side by side, and together (V1 or V3, computed after the fact) they flag 85/92 faults with 0/25 clean flagged.
- 25 clean and 8-12 per type, CSS-injected faults, first frame only, one model, one pass, no human label.
