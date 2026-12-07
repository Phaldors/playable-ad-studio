# One command for every model-dependent part

```bash
python -m studio.evals            # score the recorded answers: seconds, no models
python -m studio.evals --live     # re-ask the art critic and the repair agent: about 10 minutes (Ollama + Chrome)
```

Exit code 1 when a metric falls below `baseline.json`. After a deliberate change: `--update-baseline`, and say why in the commit.

## Reference values (2026-12-08)

| Part | What it says | n |
| --- | --- | --- |
| Art critic | accepts 0.91 of good sprites, catches 1.00 of wrong ones | 45 |
| Repair agent | fixes 1.00 of planted faults; 0.50 of colour fixes clear the threshold by 15% | 14 (6 colour) |
| Vision QA on whole screens | passes 0.92 of clean screens, flags only 0.50 of broken ones | 108 |
| Ad judge vs human labels | no better than always giving the most common label on 4 of 5 questions; only the brand question is useful | 42 |
| Style metric | AUC 0.57: does not separate pictures with and without the style LoRA | 32 |

The last three rows are weak results and are kept: they say what must not be trusted. Their answers are frozen experiment runs (007, 010, 012); the 007 answers exist only on the machine that produced them, elsewhere that row is reported as skipped.

## What the harness found on its first run

The repair agent fixed 13 of 14. It gave up on a button whose colour and label had to change together: the contrast tool suggested a button colour that broke the label rule, and each rejected patch was thrown away without saying so. Both were fixed (`studio/tools.py`, `studio/agent_fix.py`), then 14 of 14.

- **That 1.00 is not independent evidence:** the fix was made after seeing this set. New fault kinds would be needed to measure it again.
- Colour repairs that the config validator drives tend to land right at the threshold, because the suggestion tool aims at the minimum passing colour. That passes the stated rule; the margin number is there so that "fixed" is never read as "looks clearly better".
- All planted faults are single and obvious. Nothing here says how the agent does on a variant with several interacting faults.
