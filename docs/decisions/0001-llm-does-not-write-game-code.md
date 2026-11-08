# 0001: The LLM never writes game code

**Status:** accepted (3-6 Nov 2026). **Evidence:** `experiments/003-codegen/`, `docs/ARTICLE.md`.

**Context.** The first experiment let local models write a whole playable HTML for 10 briefs (one generation per brief per model) and ran the gates on the result.

**Decision.** Games are hand-written, gate-tested templates. The LLM fills a validated JSON config (theme, texts, difficulty parameters, options) and never writes code.

**Why.** The best model passed every gate on 6 of 10 briefs with the "clear defect" contrast rule and 2 of 10 with a strict 3:1 rule (n = 10, wide intervals: no ranking is claimed). The failures were basic ones (CTA contrast, a playable that ignores touch, a CTA that does not call `mraid.open`).

**Consequences.** "Broken game" is no longer an LLM failure mode. The price is a limited menu (15 mechanics today), each written and tested by hand, and creativity bounded by the config schema.
