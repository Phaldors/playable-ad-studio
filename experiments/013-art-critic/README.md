# 013: art critic, how often is it right

**Question:** can a local vision model tell whether a generated sprite shows what it had to show, without rejecting good ones?

## Cases

45 cases over 30 sprites this project generated (`cases.json`, pictures in `cases/`):

- 22 **correct**: the picture with its own requirement.
- 6 **defect**: a real generation fault. A stray letter "A" was painted above the skull on all six block faces, because an article from the plan ended up inside the prompt. It had passed the sprite quality gate and every playable gate.
- 17 **swapped**: a good picture judged against another requirement (a star block asked to be a skull block, a candy jar asked to hold coins). The label is true by construction.

Labels come from construction and from looking at the pictures. The prompt (`studio/artcritic.py`) was written before the run and not changed after it. Run: `python experiments/013-art-critic/run.py MODEL...`; every answer is in `results.json`.

## Result (2026-12-08, one run, temperature 0)

| Model | Good accepted | Real defects caught | Swapped caught | s per picture |
| --- | --- | --- | --- | --- |
| qwen3-vl:8b-instruct | 20/22 | 6/6 | 17/17 | 2.2 |
| gemma4:26b | 17/22 | 6/6 | 17/17 | 1.2 |

qwen3-vl:8b-instruct is the default in the pipeline.

## Limits

- Small, and from two themes and one art style. The swapped cases are easy: a different object or symbol.
- The model was chosen on this same set, so its row is optimistic.
- The two good pictures qwen rejected are coin jars whose coins have no stamp; "candies or tokens" is a defensible reading. The labels were not changed after seeing the answers.
- It judges content, not taste, size in the game, or whether pictures fit each other.

## The loop in real use (judge, rewrite, redraw, judge again)

| Input | Rejected | Accepted after redraw | Left for a person | Critic step |
| --- | --- | --- | --- | --- |
| The faulty pirate pictures | 9 of 14 (6 faces with the letter, 3 coin jars) | 8 | 1 | 6 min 48 s |
| New theme, "space base on a snowy mountain" | 5 of 14 (4 ice-crystal jars, 1 antenna) | 1 | 4 | 5 min 51 s of 14 min 37 s total |

- The letter fault: the rewrite found the cause ("skull and crossbones", article gone) and all six redrawn faces are clean by eye.
- Jars: weak. Two coin jars were accepted after a redraw that does not look clearly more like coins, and the model rewrote "ice crystals" to the same words both rounds, so only the seed changed. The image model keeps drawing round candies for a coloured jar filling; a retry does not solve that.
- So the loop pays off for faults a rewording can fix, and costs minutes where the image model cannot draw the thing.
