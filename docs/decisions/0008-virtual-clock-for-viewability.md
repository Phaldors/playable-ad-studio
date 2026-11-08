# 0008: A virtual clock pauses the whole game when the ad is not viewable

**Status:** accepted (2026-11-09). **Evidence:** `studio/sdk.py`, `tests/test_viewability.py`, `studio/profiles.py` (Unity profile).

**Context.** Unity's published playable spec says the ad should start only when MRAID reports it ready *and* viewable, and pause when it is not. None of the 15 games implemented this: they started on load and kept running while hidden. The game code uses timers, animation frames and clocks in dozens of places.

**Decision.** The shared SDK block (injected first) wraps `setTimeout`, `setInterval`, `requestAnimationFrame`, `performance.now`, `Date.now` and `AudioContext` into a virtual clock that freezes on `viewableChange(false)` and continues without a time jump on `true`; CSS animations are paused by a body class. The game module is wrapped in `AD.onReady`, which runs only when MRAID is ready and viewable. Games stay unchanged.

**Why not change each game.** Fifteen games and a template system would each need their own pause logic and tests; one tested layer covers all of them, including future games.

**Consequences.** Behaviour is transparent when the ad is visible (tested). Timers created from strings are passed through unwrapped. CSS transitions (as opposed to animations) are not paused. This is verified with the stub's `viewableChange` events on all 15 games; a real ad SDK's behaviour is not verified.
