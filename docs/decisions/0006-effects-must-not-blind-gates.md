# 0006: Visual effects must not blind the playability gate

**Status:** accepted (2026-11-08). **Evidence:** `tests/test_juice_polish.py` (`test_repeated_taps_do_not_rewrite_body_attributes`), `tests/test_render_gates.py::test_gates_catch_dead_catch`.

**Context.** The playability gate (`Gp`) decides whether a game "reacts" to touch by counting DOM mutations and pixel changes after taps. Two decorative features made dead games look alive: a background that shifted on every tap, and a class re-added to `<body>` on every tap (re-adding an existing class still queues a mutation record).

**Decision.** Effects must reflect the game's own state; anything triggered by a raw tap must change nothing a tap alone could not already change. The parallax effect was removed; the class is added only once. A regression test fails against the old behaviour.

**Consequences.** Less decoration, but the gate keeps its meaning. Rule of thumb for new effects: run the "dead game" fixtures before keeping them.
