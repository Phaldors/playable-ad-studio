# Experiment 013: what does the VLM screen check add where the gates are blind?

Written and frozen **before any model call**. Follow-up to [012](../012-vlm-qa-accuracy/README.md): there the five defects were all CTA defects injected below the gate thresholds, so the gates caught them by construction and the VLM looked weak (50%). This asks the question 012 could not: for faults the CTA gates do not measure, who notices?

## Question
1. How often does the VLM screen check (`studio/vlmqa.py`, production prompt, `gemma4:26b`, temperature 0.2) flag a gross visual fault in the play area or HUD, per type?
2. How often does the full gate suite (`studio/gates.py check_file`, hard gates only) fail on the same items?
3. How often is a clean ad wrongly flagged?

## Data
- **Clean parents (15):** variant `v00` of three real runs per developed game (Match-3, Magic Sort, Block Blast, Merge Up, Cannon Smash). A parent is kept only if the four CTA gates (G5-G8) pass in both orientations and the page loads without errors.
- **Defects (5 types x 15 = 75):** one defect injected into a clean parent by CSS, confirmed in the rendered page in **both** orientations (390x844 and 844x390); an item where it did not take hold, or where a CTA gate (G5-G8) now fails, is dropped and reported.

| Type | Injection | Confirmed when |
| --- | --- | --- |
| `stray_text` | a debug-looking word ("undefined", "NaN", "[object Object]") 14vmin high across the middle of the screen, pointer-events off | the element is visible and its box lies inside the viewport |
| `board_blank` | `#field` made invisible (`visibility:hidden`) | computed visibility is hidden |
| `board_offscreen` | `#field` shifted right by 70% of the viewport width (first tried 62% of its own width; in landscape the field is narrow and that did not take hold, so the shift was tied to the viewport before any model call) | more than half of the field's box is outside the viewport |
| `hud_clipped` | `#hud` shifted up and left so the title and score are mostly off screen | more than half of the HUD's box is outside the viewport |
| `board_covered` | an opaque "Loading..." panel over the middle 30% of the play area | `elementFromPoint` at the field's centre is the panel |

These are defects the CTA gates do not look at. Some may still fail other gates (the playability gate may fail on a blank board): that is measured, not assumed.

## Measures (frozen)
- **Flag** (VLM) = verdict `WARN` or `FAIL`. **Gate flag** = any hard (non-`info_`) gate fails in `check_file`.
- Recall per type and overall, false-flag rate on the 15 clean items, with Wilson 95% intervals. AUC of the VLM score.
- One pass, no repeats, no prompt change after seeing results.

## Expectations written down in advance
- E1: VLM recall on these gross faults is higher than the 50% of 012 (these faults are large and do not depend on one button).
- E2: the gate suite flags fewer than half of them (it was not built for these).
- E3: `board_blank` is the one the gates are most likely to catch (the playability gate).
If E1 fails, the VLM screen check is weak even on obvious faults, and the Studio card should say so.

## Limits (known now)
15 per type, 15 clean, CSS-injected faults, first frame only, one model, one pass, ground truth by construction and checked geometrically, no human label.
