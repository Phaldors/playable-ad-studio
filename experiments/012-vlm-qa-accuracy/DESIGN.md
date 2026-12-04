# Experiment 012: how accurate is the Studio's VLM Visual QA?

Status: **the small version was run, see [README.md](README.md).** The full design below (three conditions, three repeats, about 160 items) was not run. Criteria are frozen in `FREEZE.json` before the first model call (same practice as experiment 007).

Small version actually run: condition A only, one pass, 108 items (48 clean, 12 per defect type), no repeats, no human label sample. Shared code now lives in `studio/vlmqa.py`.

## Question

The Studio's `VLM Visual QA` (`/api/tweak/vlm-qa`) takes a 9:16 and a 16:9 screenshot of a playable and asks a local vision model for a 0-100 score and a `PASS / WARN / FAIL` verdict. Nobody has measured how often that verdict is right. This experiment measures it, on the code path the product actually uses.

1. When a playable has a visible defect, how often is the verdict not `PASS` (recall), per defect type?
2. When a playable is clean, how often is it wrongly flagged (false-flag rate)?
3. Does the score rank defective ads below clean ones (AUC)?
4. Is the verdict stable when the same screenshot is asked three times (consistency)?
5. Does the prompt itself push the score up? (ablation)

## Why this is worth measuring (read from the code)

- The prompt contains "if elements are cleanly arranged and playable, mark ok=true and score 82-96": a prior toward `PASS` before the model has looked.
- Missing JSON keys fall back to pass-leaning defaults (`score` 85, `cta_ok` true, `clarity_ok` true), so an incomplete answer reads as a pass.
- One screenshot per orientation after 550 ms: it sees the first frame only, not play.
- Earlier evidence (experiment 006, another prompt and model): overlay defects were caught 7% of the time. The same may hold here.

These are hypotheses to test, not conclusions.

## Data

- **Clean set:** 60 renders, built from real example configs (10 modules x 3 styles x 2 seeds). A render is clean only if the deterministic gate suite passes in strict mode.
- **Defective set:** each clean render is the parent of one defective copy per type, produced by the CSS injectors of experiment 006 (`make_dataset.py`): `tiny`, `clipped`, `covered`, `missing`, `low_contrast`. 20 items per type, drawn from different parents. **Paired design:** a defective item and its parent differ only by the injected defect.
- **Ground truth:** known by construction, then checked two ways: (a) the matching deterministic gate must fail on the defective copy (G5/G6/G7/G8); (b) the labeller reviews a random 30 items blind to model output. Items where (a) disagrees with the injection are dropped and reported.
- Total about 160 items, each shown in both orientations.

## Procedure

1. `build_dataset.py` renders, injects, runs the gates, freezes item ids and file hashes into `FREEZE.json`.
2. `run_vlm.py` calls the **same code as the endpoint** (not a re-implementation) with the pinned model, 3 repeats per item, temperature as in production (0.2). Raw JSON answers are stored, including missing keys. Today that logic (screenshots, prompt, score/verdict rules) lives inside the request handler in `review/server.py`; before the run it is moved unchanged into `studio/vlmqa.py` so the endpoint and the experiment share one implementation, and a test checks that the endpoint output did not change.
3. `analyze.py` computes the metrics below. No threshold is tuned after seeing results.

Conditions (each is a full pass over the data):

| Condition | Prompt | Model |
| --- | --- | --- |
| A (production) | current, with the 82-96 hint | `gemma4:26b` |
| B (neutral prompt) | same questions, no score hint, no "be fair" sentence | `gemma4:26b` |
| C (other model) | current | `qwen3-vl:32b-instruct` |

Model digests are recorded in `FREEZE.json`.

## Metrics

- **Flag** = verdict is `WARN` or `FAIL`. A pass means `PASS`.
- **Recall** per defect type and overall, **false-flag rate** on clean items, both with Wilson 95% intervals.
- **Cohen's kappa** between flag and ground truth.
- **AUC** of the score (lower = more defective) for defective vs clean, rank based, so it does not depend on the verdict thresholds.
- **Consistency:** share of items with the same verdict in all 3 repeats; also the flip rate between `PASS` and not `PASS`.
- **Silent defaults:** share of answers that miss at least one key the product code then fills in.
- **Baseline for context:** what the deterministic gates catch on the same items (by construction, near 100% for the injected types) and a coin flip.

## Success criteria (frozen before running)

| Metric | Criterion for "usable as an advisory flag" |
| --- | --- |
| Overall recall | >= 70% |
| Recall for each of `tiny`, `clipped`, `missing` | >= 50% |
| False-flag rate on clean items | <= 15% |
| AUC | >= 0.80 |
| Consistency | >= 85% |
| Silent defaults | <= 5% |

Decisions fixed in advance:
- A criterion missed in condition A is reported as missed, and the Studio text changes: the card shows the measured recall per defect type, and a type with recall under 50% is labelled "not detected reliably".
- If condition B beats A on recall without raising the false-flag rate by more than 5 points, the 82-96 hint is removed from the production prompt.
- If false-flag rate on clean items is above 15%, the green `PASS` chip is renamed so it does not read as an approval.
- The deterministic gates stay the only blocking checks in every outcome.

## Threats to validity

- Defects are injected with CSS, not produced by real mistakes; real defects may look different.
- One labeller (the project author) checks 30 items; no inter-annotator agreement.
- About 160 items: per-type intervals will be wide (20 items per type).
- First frame only; defects that appear during play are out of scope.
- Local model output is not bit-reproducible; the 3 repeats measure it but do not remove it.
- The injected types match the prompt's three questions, which favours the judge compared with arbitrary defects.

## Files

```
experiments/012-vlm-qa-accuracy/
  DESIGN.md          this file
  FREEZE.json        criteria, item ids, hashes, model digests (written before running)
  build_dataset.py   render, inject, gate-check, freeze
  run_vlm.py         calls the endpoint's own audit code, 3 repeats, stores raw answers
  analyze.py         metrics and the results table
  README.md          results, written after the run
  data/ out/         generated (git-ignored)
```

## Effort

Build about 1 hour. The model pass is about 160 items x 3 repeats x 3 conditions at roughly 4 seconds per ad, so about 1.5 hours of unattended local compute. Analysis and write-up about 1 hour.
