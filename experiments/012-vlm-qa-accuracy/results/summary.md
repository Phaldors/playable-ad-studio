# Results: 012-vlm-qa-accuracy (small version)

Model `gemma4:26b` (digest `08ae7ec1744b`), 108 items (48 clean, 60 defective), one pass, production prompt.

## Per defect type

| Type | Flagged (recall) | PASS / WARN / FAIL | Mean score |
| --- | --- | --- | --- |
| low_contrast | 1/12 = 8% (95% CI 1% to 35%) | 11 / 1 / 0 | 90 |
| tiny | 0/12 = 0% (95% CI 0% to 24%) | 12 / 0 / 0 | 94 |
| clipped | 12/12 = 100% (95% CI 76% to 100%) | 0 / 12 / 0 | 69 |
| covered | 5/12 = 42% (95% CI 19% to 68%) | 7 / 5 / 0 | 85 |
| missing | 12/12 = 100% (95% CI 76% to 100%) | 0 / 2 / 10 | 30 |
| clean (false flags) | 4/48 = 8% (95% CI 3% to 20%) | 44 / 3 / 1 | 92 |

## Summary metrics

- Overall recall: 30/60 = 50% (95% CI 38% to 62%)
- False-flag rate on clean items: 4/48 = 8% (95% CI 3% to 20%)
- Cohen's kappa (flag vs truth): 0.40
- AUC of the score (defective below clean): 0.81
- Items with at least one silently defaulted key: 0/108 = 0% (95% CI 0% to 3%); model call or JSON errors: 0

## Frozen criteria

| Criterion | Result |
| --- | --- |
| Overall recall >= 70% | MISSED |
| Recall tiny >= 50% | MISSED |
| Recall clipped >= 50% | met |
| Recall missing >= 50% | met |
| False-flag rate <= 15% | met |
| AUC >= 0.80 | met |
| Silent defaults <= 5% | met |
