# Experiment 013: what the VLM screen check adds where the gates are blind

Design and expectations were written before any model call: [DESIGN.md](DESIGN.md). Data: 13 clean ads (real runs of the five developed games) and 5 injected fault types x 13, each confirmed in the rendered page in portrait and landscape and checked not to trip the CTA gates (`FREEZE.json`). Code: `build_dataset.py`, `run_vlm.py`, `run_gates.py`, `analyze.py`; raw answers in `results/`.

Follow-up to [012](../012-vlm-qa-accuracy/README.md), where the five faults sat on the CTA button and the gates caught them by construction.

## Result (one pass, `gemma4:26b`, production prompt; flag = WARN or FAIL)

| Fault | VLM flags | Gate suite before G21-G24 flags | Either |
| --- | --- | --- | --- |
| stray debug word ("undefined", "NaN") across the screen | 13/13 | 0/13 | 13/13 |
| opaque "Loading..." panel over the board | 13/13 | 1/13 | 13/13 |
| board invisible | 7/13 | 11/13 | 13/13 |
| board pushed off screen | 6/13 | 3/13 | 9/13 |
| HUD (title, score) mostly off screen | 0/13 | 1/13 | 1/13 |
| **All faults** | **39/65 (60%, 95% CI 48-71%)** | **16/65 (25%, CI 16-36%)** | **49/65 (75%)** |
| Clean ads wrongly flagged | 0/13 (CI 0-23%) | 0/13 | 0/13 |

AUC of the VLM score (faulty below clean): 0.95. "Gate suite before G21-G24" = every hard gate that existed when the experiment was designed; the 27 flags that make up the 16 are the playability gate `Gp` (all except one `G3d`).

**Correction (2026-12-11).** The first version of this page said the gate suite flagged 0 of 65 and that a hidden board passes every hard gate. That came from a bug in `run_gates.py`: it looked for failed gates in the wrong shape of `check_file`'s return value, so its list of failures was empty for all 78 items, clean or not. After the fix the numbers are the ones above. The conclusion changes from "the gates catch nothing here" to "the gates catch a quarter of these faults, mostly the blank board, and the VLM and the gates fail in different places".

## What it shows
- For these faults the gates catch 16 of 65 (25%): the playability gate flags 11 of 13 blank boards and 3 of 13 pushed-off boards, and almost nothing else (stray text 0/13, covered board 1/13, clipped HUD 1/13). The VLM catches 60%. Together they flag 49 of 65 (75%) with 0 of 13 clean ads flagged.
- The VLM is good at faults that are obvious in one glance (stray text, a panel over the board: 26/26) and unreliable where the picture is merely *emptier* (blank or displaced board: 13/26). It never flagged a clipped HUD (0/13). The gates are the other way round on the blank board (11/13 against 7/13): the two do not fail in the same places.
- It did not flag any of the 13 clean ads, so a flag is worth reading; a pass is not proof that nothing is wrong.
- Against the expectations written in advance: E1 (recall above 50%) held, narrowly (60%). E2 (gates flag under half) held (25%). E3 (the playability gate catches a blank board) held for most items (11/13); the first version of this page reported it as wrong because of the bug above.

## Limits
13 clean items, 13 per fault, faults injected by CSS, first frame only, one model, one pass, no repeats, no human label (truth by construction and geometry). The AUC of 0.95 sits oddly next to 0/13 on the HUD fault: the score drops for most faulty items even when the verdict stays PASS, so a score threshold might do better than the verdict. That is a hypothesis, not tested here; the thresholds were not tuned on these items.

## What was done about it (2026-12-10)
Four hard gates were added to `studio/gates.py` (`play_area_gates`): **G21** board visible and at least 90% on screen, **G22** HUD at least 90% on screen (skipped when the HUD is `display:none` by design), **G23** the middle of the board is not under another element, **G24** no `undefined` / `NaN` / `null` / `[object Object]` in the visible text. A page without `#field` or `#hud` passes them (nothing to measure).

- Thresholds were taken from real data, not from this set: over all 216 variants in `runs/`, both orientations, the board and HUD were always 100% on screen (the only exceptions were 38 readings of an old demo whose HUD is hidden on purpose) and none had text from the list. Result of the new gates on those 216: **0 flagged**.
- On this experiment's items they flag **65/65** faults (G24 stray text 13, G23 covered 13, G21 board hidden 13 and displaced 13, G22 HUD 13) and **0/13** clean. **This is circular**: the faults were chosen as ones the original gates were not written to measure (they still flag 16 of 65 by side effect) and the new gates were written to measure exactly them, so 65/65 shows the gates work as written, not that they find faults nobody thought of. The real evidence is the 0 of 216 on real ads, and that the VLM's remaining job is faults outside this list (wrong art, odd layout, unreadable text).
- 11 unit tests (`tests/test_play_area_gates.py`) cover each gate, a word inside another word ("nullify") and the no-board page. Suite: 784 passed.
- Not measured: how often these faults happen in generated ads (none of the 216 had one), and the cost of a false fail on a future game whose board is meant to be partly off screen (a scrolling runner could be one).
