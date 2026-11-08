# 0003: Gates run in real Chrome, in two orientations (plus informational checks)

**Status:** accepted (3-6 Nov 2026), extended 2026-11-08. **Evidence:** `studio/gates.py`, `tests/test_gate_fixtures.py`, `tests/test_g19_g20.py`.

**Decision.** Every playable is loaded in headless Google Chrome (portrait 390x844 and landscape 844x390) with a stub MRAID object. Beyond the blocking gates there are informational checks (strict 3:1 contrast, text overflow, three extra screen sizes, colour-vision simulation).

**Why.** Ad networks run playables in a real WebView; a simulated DOM misses layout, audio and touch behaviour. The approach found real defects: a white CTA border made the contrast gate measure white on white; a stricter audio gate found music starting before the first touch.

**Consequences.** Slow tests (about 25 minutes in parallel). MRAID is checked against a stub, not a real ad SDK. Informational checks do not block publishing but count in the strict result, so every example game must pass them. Safe-area (notch) behaviour is not tested because the pages do not use `viewport-fit=cover`.
