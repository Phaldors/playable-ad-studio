# 0005: A/B packages change exactly one axis per file

**Status:** accepted (2026-11-08). **Evidence:** `studio/ab.py`, `tests/test_ab_explain.py`.

**Context.** `studio/variants.py` produces mixed variants (1-3 axes changed at once). If a mixed variant wins, you cannot say why.

**Decision.** The A/B export writes a control plus one file per axis (palette, CTA, hook, difficulty, ...), each differing from the control in exactly one thing, with a stated hypothesis. Locked or impossible axes are listed as skipped, with the reason.

**Consequences.** A difference can be attributed to an axis, but you need enough traffic per arm. `studio/abresults.py` refuses to give a verdict below 1,000 impressions or 20 successes and 20 non-successes per arm and adjusts p-values for multiple comparisons. No real ad-network data has been analysed yet.
