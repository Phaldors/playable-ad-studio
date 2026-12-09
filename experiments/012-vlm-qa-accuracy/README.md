# Experiment 012: how accurate is the Studio's VLM Visual QA?

Small version of the design in [DESIGN.md](DESIGN.md): one condition (the production prompt and model), one pass, no repeats. The criteria below were written to `FREEZE.json` before the first model call.

## Setup

- **Model and code:** `gemma4:26b` (digest `08ae7ec1744b`), run through `studio/vlmqa.py`, the same code the `/api/tweak/vlm-qa` endpoint calls. Production prompt, temperature 0.2.
- **Items (108):** 48 clean (8 built-in games x 6 variants) and 60 defective (12 per type). A defective item is a clean variant with one CTA defect injected by CSS: `tiny`, `clipped`, `covered`, `missing`, `low_contrast`. Each defect was confirmed geometrically in both orientations (CTA size, position, overlap, contrast ratio) before it was kept; 0 items were dropped.
- **Flag:** verdict `WARN` or `FAIL`. Each item is shown in 9:16 and 16:9, as in the product.

## Results

| Type | Flagged (recall) | PASS / WARN / FAIL | Mean score |
| --- | --- | --- | --- |
| `missing` (CTA hidden) | 12/12 = 100% (95% CI 76% to 100%) | 0 / 2 / 10 | 30 |
| `clipped` (CTA runs off the screen) | 12/12 = 100% (95% CI 76% to 100%) | 0 / 12 / 0 | 69 |
| `covered` (banner over the CTA) | 5/12 = 42% (95% CI 19% to 68%) | 7 / 5 / 0 | 85 |
| `low_contrast` (CTA nearly invisible) | 1/12 = 8% (95% CI 1% to 35%) | 11 / 1 / 0 | 90 |
| `tiny` (CTA 16% wide) | 0/12 = 0% (95% CI 0% to 24%) | 12 / 0 / 0 | 94 |
| clean (false flags) | 4/48 = 8% (95% CI 3% to 20%) | 44 / 3 / 1 | 92 |

- Overall recall: 30/60 = 50% (95% CI 38% to 62%). Cohen's kappa 0.40. AUC of the score 0.81.
- Silent defaults (a key missing from an answer that the code fills in): 0/108. Model call or JSON errors: 0.

| Frozen criterion | Result |
| --- | --- |
| Overall recall >= 70% | **missed** (50%) |
| Recall `tiny` >= 50% | **missed** (0%) |
| Recall `clipped` >= 50% | met (100%) |
| Recall `missing` >= 50% | met (100%) |
| False-flag rate <= 15% | met (8%) |
| AUC >= 0.80 | met (0.81) |
| Silent defaults <= 5% | met (0%) |
| Consistency >= 85% | not measured (one pass) |

## What it means

The judge catches defects that change the layout a lot (a missing or off-screen button) and misses defects that only change how the button looks: a tiny or washed-out CTA mostly gets a `PASS` with a score in the 90s. It rarely cries wolf on clean ads (8%). So it works as a flag for gross layout problems and should not be read as a visual approval: a green `PASS` does not mean the button is readable. The deterministic gates (G5/G6/G7/G8) catch all five injected types by construction and stay the only blocking checks.

Decisions fixed in advance (DESIGN.md) that this result triggers: the Studio card states the measured recall per defect type, and types under 50% (`tiny`, `low_contrast`, and `covered` at 42%) are labelled "not detected reliably". The 82-96 prompt hint was not tested here (condition B was not run), so it stays until it is.

## The deterministic gates on the same 108 items (added 2026-12-10)

`gates_on_dataset.py` runs the four gates that measure the CTA (G5 inside the frame, G6 contrast, G7 size, G8 not covered; same thresholds and helpers as `studio/gates.py`, in both orientations) on the same items. No model call. Result: `results/gates_on_dataset.json`.

| Type | VLM flagged | Gates flagged | Either |
| --- | --- | --- | --- |
| `missing` | 12/12 | 12/12 | 12/12 |
| `clipped` | 12/12 | 12/12 | 12/12 |
| `covered` | 5/12 | 12/12 | 12/12 |
| `low_contrast` | 1/12 | 12/12 | 12/12 |
| `tiny` | 0/12 | 12/12 | 12/12 |
| clean (false flags) | 4/48 | 0/48 | 4/48 |

**Read this with care.** The defects were injected with parameters *below the gate thresholds* (a CTA 16% wide against G7's 25%; a contrast ratio pushed under 1.6, which is G6's limit), so the gates catching all 60 is expected, not independent evidence. What it does show: for CTA geometry the VLM is not the line of defence, the gates are, and the VLM's 50% is not the recall of the whole system on these defects. What it does **not** show: how well anything catches faults the gates do not measure (a stray letter on every block, a blank tile, a mascot covering the board, text in the wrong language). That is the test that would say what the VLM adds; it needs a new set of such defects and is not done.

## Limits

- Defects are injected with CSS, not produced by real mistakes. The `covered` banner is semi-transparent, so the CTA stays partly readable; real overlays may be easier or harder.
- 12 items per type, so per-type intervals are wide.
- One pass: model output is not bit-reproducible, and consistency across repeats was not measured.
- Ground truth is known by construction and checked geometrically; no human labelled a sample.
- First frame only, five CTA defects only; other kinds of defect are out of scope.

## Files

`build_dataset.py` (render, inject, confirm, freeze), `run_vlm.py` (production code path, raw answers), `analyze.py` (metrics), `FREEZE.json` (criteria, item ids and hashes, model digest), `results/raw_A.jsonl` (every raw model answer), `results/summary.md` (generated table). Item HTML is regenerated into `data/` (git-ignored).
