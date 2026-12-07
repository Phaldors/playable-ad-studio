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
