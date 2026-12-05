# Changelog

Format follows [Keep a Changelog](https://keepachangelog.com). The project is a working prototype built over about six days (3-8 November 2026); see the README ("How it was built").

## [Unreleased] - 2026-12-05

### Added
- **Fix Assets (asset repair):** one-click repair of sprites and 3D models in an asset pack, with before/after, restore and a check against the real ad's gates (automatic undo if a gate gets worse). Regeneration with local FLUX for sprites that cannot be repaired (cut off or opaque): edit model, style LoRA, hue correction, candidates scored by similarity to the original, and a choose-from-candidates step when the result is clean but not clearly the same sprite. Shared slot table and `Assets.fit3d` / `Assets.fitShadow` for 3D, texture downscaling, optional mesh simplification (`pip install .[mesh]`), shared FLUX worker (`studio/flux_worker.py`), upload warnings, VLM QA link.
- Weekly and manual browser CI job (`.github/workflows/ci.yml`), clean-install check script.

### Fixed
- The straight-edge check for a copied cut rejected objects that are flat by nature (a cube, a gem's top); it now also needs the candidate to be no longer than the cut original.

### Known limits (this round)
- Cut-off regeneration was measured on 36 real sprites in two samples (23 of 24 whole in the independent one); a 50% cut can change the outline. Mesh simplification was tried only on a synthetic model. Contrast uses one colour or the pack's backdrop, not real gameplay frames. The first browser CI run had not finished when this was written.

## [Unreleased] - 2026-11-09

### Added
- **Mascots:** seven characters × four moods, rendered from procedural Three.js models into WebP sprites (`scripts/mascots3d/`); three looks (flat cel-shaded for chunky, soft + navy outline + white sticker border for jelly, soft + violet outline for polished). Only the chosen character's three sprites go into a playable (~60 KB); the SVG drawings stay as fallback.
- **Scenes:** the seven background scenes were repainted (sky gradients, rim-lit layered ridges, clouds, sun/moon glow, props; day or night from the theme). A soft plate behind the CTA (dark under a light button, white under a dark one) keeps the contrast gate green; it fades when the game ends.
- **Royal look (polished):** gold-framed HUD, boards and slots, gold outer ring on the CTA; cartoon styling for Runner/Sort/Drag&Drop/Tap Score in chunky.
- **Icons:** all 78 drawn icons are painted with depth (offset shade layers, bounce light, coloured outline); bike, runner, rock, plane, helicopter and frog redrawn.
- **README showcase and videos:** play-through GIFs, style/scene/mascot/icon pictures (`scripts/readme_media.py`, `scripts/readme_media_more.py`), corrected counts (21 checks: 17 gates, playability, 3 informational; G11 by hand); demo cards (15 games, G18-G20 and the colour-vision limit, "Own art") and a 46 s LinkedIn cut (`scripts/demo_linkedin.py`).

### Fixed
- Match-3 tiles were not tappable with an artist asset pack: pack tiles carried the sprite-strip class `.spr` (pointer-events:none). Found by the playability gate while re-recording the demo; regression test added (fails on the old code).
- Fixed scene palettes first broke gate G6 on 19 of 45 configurations (button too close to the painted ground); fixed with the CTA plate (0 of 45).
- The CTA plate stayed behind as a dark patch after the game ended (found in a README GIF).

### Known limits (this round)
- Icons and mascots are good for a prototype, not artist-grade; the style choices (royal, jelly) are taste, not user-tested.
- The full test suite takes about 40 minutes with 12 workers; there is no fast smoke subset and no screenshot-diff test (visual regressions were caught by the gates only).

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
