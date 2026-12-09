# 010: flagship style LoRA, with vs without

**Question:** does a LoRA trained on the sprites of our four flagship packs make new subjects look like those packs?

## Training

38 images (our own generated and edge-normalised sprites, no third-party data), `flux2-klein-base-4b`, rank 16, 25 epochs = 950 steps, about 95 minutes on this Mac. Config: `train.json`. Weights: registry id `flagship` in `../models.json` (not committed).

## Comparison

8 subjects that are not in the training set, 2 seeds, the same prompt (including the trigger word `pkflag`) with and without the LoRA, 30 steps. All 32 pictures are in `contact_sheet.jpg`; none was selected or dropped. Numbers: `results.json`. Run: `python experiments/010-flagship-lora/compare.py`.

| | without LoRA | with LoRA |
| --- | --- | --- |
| Sprite quality gate | 16/16 | 16/16 |
| Style gate (distance <= 1.89) | 16/16 | 16/16 |
| Median style distance to the training set | 0.98 | 0.90 |

AUC of the distance (base farther than LoRA): **0.57**, which is close to chance.

## What this shows, and what it does not

- By eye, the LoRA pictures share one treatment (a thick warm dark outline and soft highlights) that the base pictures do not. That is the author's judgement of the sheet, not a measurement.
- The style metric (`studio/stylemetric.py`) **does not separate the two**. Both pass its gate. The prompt already asks for "bold dark outline, rich saturated colours", so the base model satisfies the properties the metric counts; the visible difference (outline colour and softness of shading) is not among them.
- So the metric is useful for catching a clearly off-style sprite (flat, washed out, no outline: see the test), and is **not** evidence that the LoRA works.
- Not tuned after seeing these results. A better metric (outline hue, or an image embedding) would have to be designed first and tested on new subjects.
- Next evidence that would count: a blind pick by people who do not know which is which. Not done.

## Blind pick (2026-12-10)

`blind_test.py`: the 16 pairs above, sides and order shuffled (seed 7, key kept out of the page), a reference sheet of 12 training sprites on top, one question: "which picture is closer to the reference in treatment (outline, shading, colour)?". One person, the project's author, who knew the question but not which side was which. Answers: `blind_test/answers.json`, key: `blind_test/key.json`.

| Picked | n of 16 |
| --- | --- |
| picture without the LoRA | 15 |
| picture with the LoRA | 1 |
| could not tell | 0 |

Against chance (8 of 16) this is far from it, in the **wrong direction** for the LoRA (two-sided binomial p about 0.0005). Only the cat mascot (seed 1) went to the LoRA.

How to read it:
- The earlier note "by eye, the LoRA pictures share one treatment that the base pictures do not" is true, and this test says that treatment is **not** what made the pictures look closer to the training sprites for this rater. The LoRA pictures have a soft, warm brown outline and a glow; the base ones have a crisp black outline and sharper highlights.
- The reference sheet was the first 12 files: seven glossy rounded squares, the dragon in four moods and a frame. Subjects such as a mushroom or a barrel look different from all of these, so "closer to the reference" was a hard question for any picture.
- One rater, no repeats, the rater knew the hypothesis. A second person and a second wording ("which looks more like it belongs in the same game as these?") would be needed before calling this settled.
- Not tuned or re-run after seeing the result.

**So the claim that the LoRA makes new sprites look like the pack's own is not supported.** The sprites still pass the quality and style gates with and without it.

## Theme to ad without the LoRA (2026-12-10)

`theme_without_lora.py` reruns four of the six recorded themes with `PA_THEME_LORA=0` (sprites drawn by the base model only; same themes, modules and models; backgrounds were never drawn with the LoRA). Rows: `theme_without_lora.json`; recorded LoRA runs: `../evals/theme_runs.json`.

| Theme (module) | Accepted at once, with LoRA | Accepted at once, without |
| --- | --- | --- |
| candy kingdom at night (Block Blast) | 3/6 | 5/6 |
| enchanted garden in spring (Merge Up) | 3/5 | 3/5 |
| pirate island at sunset (Match-3) | 1/5 | 2/5 |
| space base in snowy mountains (Cannon Smash) | 9/14 | 8/14 |
| **Together** | **16/30 (53%)** | **18/30 (60%)** |
| Accepted in the end | 18/30 (60%) | 22/30 (73%) |

All four runs without the LoRA ended with a passing variant, as the LoRA runs did.

What it does and does not show:
- Dropping the LoRA lost nothing the gates or the critic can see. That matches the blind pick above.
- The difference (16 against 18 of 30) is far inside what chance and re-wording by the planning model would give. It is **not** evidence that the base model is better.
- The critic checks that a sprite shows the right subject, not its style, so none of this measures style. The blind pick is the only style measurement, and it is one rater.
- The pirate row compares against one of its two recorded LoRA runs (1/5 and 1/5 both).
- **Default changed the same day:** theme to ad now draws sprites with the base model; `PA_THEME_LORA=1` brings the LoRA back. The decision rests on this test and the blind pick, both small.

