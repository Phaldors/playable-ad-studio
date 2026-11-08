# 0002: Quality gates live in code; the VLM judge only flags

**Status:** accepted (3-6 Nov 2026). **Evidence:** `experiments/002`, `006`, `007`, `docs/ARTICLE.md`.

**Decision.** Geometry, contrast, overlay and behaviour checks are deterministic code. A vision-language model is used only as a *warning generator* for semantic questions, and a human decides.

**Why.** On real playable frames the judge accepted all good frames but caught 77% of injected defects (a semi-transparent overlay: 7%). On semantic questions against my own labels it could not replace me (kappa near zero on most questions). As a flagger for "the hook does not match the game" it looked useful on a small pre-registered hold-out (5 of 6 problem ads flagged, 1 false alarm in 12), which is consistent with usefulness, not proof.

**Consequences.** Failing a gate blocks a variant; a judge warning only informs the reviewer. The evaluation has known limits: one labeller (me), small n, no second labeller yet, test-retest pending.
