# Changelog

Format follows [Keep a Changelog](https://keepachangelog.com). The project is a working prototype built over about six days (3-8 November 2026) together with an AI coding assistant; see the README ("How it was built").

## [0.1.0] - 2026-11-08

### Added
- **Pipeline:** brief → LangGraph orchestrator with a local LLM → validated config → single-file HTML → gates → review prep → human review and revision loop (`studio.pipeline`, `studio.revise`, studio UI on port 8767). `--resume` continues review preparation after a crash.
- **15 game templates:** tap & pop, memory, catch, sort, runner, drag & drop, match-3, tube sort, pin rescue, parking jam, merge garden, block blast, odd one out, gate rush, draw shield. Three visual styles, seven scenes, generated music and sound.
- **Gates:** G1-G17 in headless Chrome (portrait and landscape) plus informational checks: strict 3:1 contrast, text overflow (G18), three extra screen sizes (G19), colour-vision simulation (G20).
- **Studio tools:** plain-language failure explanations, single-axis A/B packages, A/B result analysis (refuses verdicts on small samples), brand-kit import (colours, forbidden phrases, font, language, logo with an explicit rights statement), network profiles (AppLovin and Unity from official pages; others reported as unverified), performance probe (advisory), duration model, human-decision report, `store_url`.
- **Languages:** Turkish, Spanish, German for hooks, CTAs and in-game strings (written by me, not reviewed by native speakers).
- **Viewability (Unity's published requirement):** the game starts only when MRAID is ready and the ad is viewable, and pauses when it is not (a virtual clock freezes timers, animation frames, `performance.now`, `Date.now`, CSS animations and Web Audio; no time jump on resume). Tested on all 15 games with the stub's `viewableChange` events, not with a real ad SDK.
- **Art packs:** artist asset packs, animated sprite strips (frames play after the first touch, reduced-motion aware).
- **Experiments:** 001-011 (code generation, VLM judge, golden set, orchestrator, difficulty predictor, multilingual orchestrator and model comparison).
- **Engineering:** 679 tests (parallel run about 25 minutes), `pyproject.toml`, ruff, GitHub Actions workflow (fast job on every push; browser job manual/weekly; not yet run on GitHub), `scripts/reproduce.py`, architecture decision records, security notes.

### Fixed during the final review (selection)
- Local studio server: `Host`/`Origin` checks (CSRF, DNS rebinding); sandboxed previews without same-origin access.
- A decorative effect that made dead games look playable (twice); G19 found a real overflow in a new game.
- Eleven findings from a code review of the newest tools (language global state race, per-letter forbidden rules, orphan logo packs, sample-size and statistics edge cases, and others).

### Language of the code base
Module docstrings, command-line help and the default report language are English. Inline code comments, log tags such as `[modül]`, many test names, the gate keys (e.g. `G6_kontrast`) and some documents (study guide, plan, contract) are still Turkish; the log tags and gate keys are parsed by the UI and by recorded results, so they were not renamed.

### Known limits
- MRAID is tested against a stub, not a real ad SDK; no ad-network preview tool has been run.
- No real-device testing (touch, haptics, drawing, performance).
- Difficulty is simulated with bots, not tested with players; durations are model estimates (9 of 15 games exceed 10 s for a fast player under the model's assumptions).
- The judge evaluation has one labeller and small samples; the 7-day test-retest is pending.
- No licence has been chosen yet (all rights reserved by default).
