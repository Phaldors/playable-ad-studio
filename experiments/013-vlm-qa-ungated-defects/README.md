# Experiment 013: what the VLM screen check adds where the gates are blind

Design and expectations were written before any model call: [DESIGN.md](DESIGN.md). Data: 13 clean ads (real runs of the five developed games) and 5 injected fault types x 13, each confirmed in the rendered page in portrait and landscape and checked not to trip the CTA gates (`FREEZE.json`). Code: `build_dataset.py`, `run_vlm.py`, `run_gates.py`, `analyze.py`; raw answers in `results/`.

Follow-up to [012](../012-vlm-qa-accuracy/README.md), where the five faults sat on the CTA button and the gates caught them by construction.

## Result (one pass, `gemma4:26b`, production prompt; flag = WARN or FAIL)

| Fault | VLM flags | Full hard-gate suite flags |
| --- | --- | --- |
| stray debug word ("undefined", "NaN") across the screen | 13/13 | 0/13 |
| opaque "Loading..." panel over the board | 13/13 | 0/13 |
| board invisible | 7/13 | 0/13 |
| board pushed off screen | 6/13 | 0/13 |
| HUD (title, score) mostly off screen | 0/13 | 0/13 |
| **All faults** | **39/65 (60%, 95% CI 48-71%)** | **0/65 (CI 0-6%)** |
| Clean ads wrongly flagged | 0/13 (CI 0-23%) | 0/13 |

AUC of the VLM score (faulty below clean): 0.95.

## What it shows
- For faults the gates do not measure, the gates catch **nothing** (0 of 65), and the VLM catches 60%. This is the gap the VLM screen check fills: the gates and the VLM do not overlap here.
- The VLM is good at faults that are obvious in one glance (stray text, a panel over the board: 26/26) and unreliable where the picture is merely *emptier* (blank or displaced board: 13/26). It never flagged a clipped HUD (0/13).
- It did not flag any of the 13 clean ads, so a flag is worth reading; a pass is not proof that nothing is wrong.
- Against the expectations written in advance: E1 (recall above 50%) held, narrowly (60%). E2 (gates flag under half) held, more strongly than expected. **E3 was wrong**: I expected the playability gate to catch a blank board, and it did not (0/13), so a hidden board passes every hard gate.

## Limits
13 clean items, 13 per fault, faults injected by CSS, first frame only, one model, one pass, no repeats, no human label (truth by construction and geometry). The AUC of 0.95 sits oddly next to 0/13 on the HUD fault: the score drops for most faulty items even when the verdict stays PASS, so a score threshold might do better than the verdict. That is a hypothesis, not tested here; the thresholds were not tuned on these items.

## What was done about it (2026-12-10)
Four hard gates were added to `studio/gates.py` (`play_area_gates`): **G21** board visible and at least 90% on screen, **G22** HUD at least 90% on screen (skipped when the HUD is `display:none` by design), **G23** the middle of the board is not under another element, **G24** no `undefined` / `NaN` / `null` / `[object Object]` in the visible text. A page without `#field` or `#hud` passes them (nothing to measure).

- Thresholds were taken from real data, not from this set: over all 216 variants in `runs/`, both orientations, the board and HUD were always 100% on screen (the only exceptions were 38 readings of an old demo whose HUD is hidden on purpose) and none had text from the list. Result of the new gates on those 216: **0 flagged**.
- On this experiment's items they flag **65/65** faults (G24 stray text 13, G23 covered 13, G21 board hidden 13 and displaced 13, G22 HUD 13) and **0/13** clean. **This is circular**: the faults were chosen as the ones the old gates miss and the new gates were written to measure exactly them, so 65/65 shows the gates work as written, not that they find faults nobody thought of. The real evidence is the 0 of 216 on real ads, and that the VLM's remaining job is faults outside this list (wrong art, odd layout, unreadable text).
- 11 unit tests (`tests/test_play_area_gates.py`) cover each gate, a word inside another word ("nullify") and the no-board page. Suite: 784 passed.
- Not measured: how often these faults happen in generated ads (none of the 216 had one), and the cost of a false fail on a future game whose board is meant to be partly off screen (a scrolling runner could be one).
