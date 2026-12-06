# Changelog

Format follows [Keep a Changelog](https://keepachangelog.com). The project is a working prototype built over about six days (3-8 November 2026); see the README ("How it was built").

## [Unreleased] - 2026-12-05

### Added
- **Fix Assets (asset repair):** one-click repair of sprites and 3D models in an asset pack, with before/after, restore and a check against the real ad's gates (automatic undo if a gate gets worse). Regeneration with local FLUX for sprites that cannot be repaired (cut off or opaque): edit model, style LoRA, hue correction, candidates scored by similarity to the original, and a choose-from-candidates step when the result is clean but not clearly the same sprite. Shared slot table and `Assets.fit3d` / `Assets.fitShadow` for 3D, texture downscaling, optional mesh simplification (`pip install .[mesh]`), shared FLUX worker (`studio/flux_worker.py`), upload warnings, VLM QA link.
- Weekly and manual browser CI job (`.github/workflows/ci.yml`), clean-install check script.

### Added (first run and edit panel)
- Runs tab: when there are no productions it offers **Load a sample project**, which starts a normal template run (no model needed) so Studio, Insights and the review flow have something to show.
- Edit panel: labels, buttons, placeholders, tooltips and hints are translated in Turkish mode (a lookup table applied to the panel and to texts it sets later; data names such as pack, scene and style values stay as they are).

### Changed (code structure and type)
- `review/home.html` is split: markup stays in `home.html`, styles moved to `review/static/home.css`, the script to `review/static/home.js`. The server serves them from a fixed list (`UI_STATIC`), not from a path in the request. Tests that read the page now use a `home_source` fixture; the JavaScript syntax check parses `home.js` directly.
- UI font: Inter (SIL OFL 1.1), subset to Latin + Turkish (30 KB, weights 400-700), served from `review/fonts/inter.woff2` with the system font as fallback; numbers in tables and chips use tabular figures. Rebuild with `scripts/build_ui_font.py`; licence recorded in `THIRD_PARTY.md`.

### Changed (README pictures)
- The four Studio pictures (`docs/img/studio_v3_*.jpg`) are regenerated in the current light theme from the real runs, with the Insights tables loaded; `scripts/studio_shots.py` makes them again (`python scripts/studio_shots.py [url] [run-id]`). The numbers in the Insights caption (90.4% gate pass, 18.2% accepted, 22 decisions) still match the data shown.

### Fixed
- Edit panel: the `goal` slider used the match3 score range (90-600), so a `tap_score` goal of 14 jumped to 90 and the render failed with "Input should be less than or equal to 50". Values outside a slider's range now get a plain number field.

### Added (run page)
- Studio: opening a production now shows a full page (`#run/<id>`, survives reload) instead of a modal: card grid with first-frame thumbnails (made once per variant in the background, cached under `runs/<run>/thumbs/`), filter chips with counts (all, passed, failed, not checked, approved, undecided), approve and reject on every card, an inspector with a live preview, what differs from the base, the gate result and the decision, and an "Export approved (N)" button. A/B Compare, Video and QA Report stay as buttons on the page; Edit opens the existing tweaker. The preview is removed when you leave the page, so a playing game stops making sound.

### Changed (interface)
- Visual pass: one type scale (11/12/13/14/16/18/20/22/24 px) and four corner radii instead of ~17 sizes and ~16 radii; a warm paper light theme and a neutral grey dark theme with a single terracotta accent (no more default blue, gradients or glow); accent kept for primary actions and selection. Header, Create, Studio cards, Assets and Insights lost redundant text and loud controls; Edit panel shows one back link; small-screen fixes (AI Art prompt row, Create columns, template tiles in 3 columns).
- Fixed: the page fires ~20 requests on load and the server's listen backlog was 5, so some got connection resets and the Studio list stayed on a loading skeleton. Backlog is now 128 and GET requests retry twice.
- Assets and AI Art use the same design language as Create and the run page: packs show a cover thumbnail (`/api/packs` now returns `cover`), numbered steps, role badges on assets, role help is collapsed and translated, AI Art has two columns (steps left, queue and gallery right) with a sticky Generate bar.
- The edit panel keeps gameplay sliders and RL auto-balance in one closed "Details" group. Leaving the panel with unsaved changes (Back, another tab, the browser's back button, switching variant inside the panel, closing the page) asks first; an untouched panel closes without a question.
- A/B Compare opens with both phones stopped; tapping one plays it and the other stops, so two games never play sound together. (A stopped game restarts when played again: a playable has no pause call.)
- Small screens: no horizontal overflow on any screen at 375 px (two-column pages stack, the menu scrolls, wide tables scroll, Compare shows the phones one under the other). Tablet and desktop widths were checked too.
- Edit is a panel inside the run page instead of the Project Studio modal: it opens on the selected variant, keeps all controls (content, look and sound, gameplay sliders, RL auto-balance, QA, save as new variant), and Back returns to the grid with the new variant listed. Leaving the page stops the preview and pending timers. A request cut off by a reload is no longer reported as an error.
- No emoji anywhere in the interface: plain labels, plain status marks, one SVG icon for the theme toggle.
- The Studio list shows a first-frame thumbnail on every production card; missing ones are generated in the background, one run at a time.
- Modal content stays inside the viewport (the Project Studio modal cut off its buttons at 1024 px); A/B Compare's Back button returns to the run page.

### Added (brand colours in template mode)
- Create, "From a template": a "Use brand colours" switch with three colour pickers (primary, accent, CTA). The colours go through the same contrast fixing as the brief path (`studio/brandkit.py`), the base variant `v00` and every other variant carry them, and the palette axis is switched off while it is on (it would replace the brand colours). A note says when a colour had to be adjusted. Still brief-path only: forbidden phrases, font and logo from a brand-kit file.

### Added (hardware notes)
- `docs/HARDWARE.md`: what each feature needs (Chrome only for the template path; Ollama and models for the brief path; Apple silicon and `mflux` for FLUX art; `ffmpeg` for video), what was measured on the one Mac used, and what was not tested. `studio.doctor` also checks `ffmpeg` (optional).

### Added (first-run check)
- `python -m studio.doctor`: one screen that says what works and what is missing, with the fix for each (Python 3.12, packages, Chrome launch, writable `runs/`; Ollama and its two models only as optional, because the template path does not need them). Exit code 1 only when a required item is missing. `--no-chrome` skips the browser launch.

### Changed (README, shorter front page)
- New "Start here" section (what it is for, the template path, the brief path, what it is not) right after the title; Quick start, pipeline, results, gate status and repository map follow. Everything else moved unchanged under "Reference: everything else". Only the licence line was reworded (none, on purpose). Nothing was deleted.

### Changed (README, data lab)
- The SQL warehouse, dbt/BigQuery and RL simulator bullets moved out of "Studio Capabilities" into their own "Data lab (side project, synthetic data)" section with a note that no real campaign data is connected. Nothing was deleted.

### Added (tamper-evident decision log)
- `decisions.jsonl` lines are hash-chained (`studio/ledger.py`); `python -m studio.ledger runs/<run>` and `GET /api/run/<id>/ledger` report the first changed, removed or reordered line. Identity and roles are not part of this.

### Fixed (tests)
- Two browser tests opened the brief form, which is hidden now that Create starts in template mode; they switch to "From a brief" first.

### Added (batch export of approved variants)
- "Export approved (N)" in Project Studio and `GET /api/run/<id>/export-approved`: one zip, all approved variants, six networks, with an export report.

### Fixed
- Approve / Reject in Project Studio and "Pick Winner" in A/B Compare always failed with an error: `review/server.py` used `time` without importing it. Found by the new batch-export test.

### Changed (template runs, parallel gate checks)
- Gate checks of a template run now run in parallel (one Chrome per worker, up to 6; `--workers N` on the command line). 29 variants: 139 s instead of about 14 min. The time estimate in Create follows the worker count.

### Added (template runs, Create mode)
- Create now opens in "From a template" mode: template cards, base fields, a matrix of up to 7 axes (hook, CTA, palette, style, scene, character, difficulty), live count and time estimate, optional "Skip gate checks". The brief form is still there under "From a brief". Subtitle updated.

### Added (template runs, first part)
- `studio/templaterun.py`: a template plus a variant matrix (hooks, CTAs, palettes, style, scene, character, difficulty) gives up to 30 variants without a brief or a model; same `manifest.json` shape, so the Studio, A/B and export work on it. Checked with real gates: 3 variants in 88 s. Reachable through `/api/template-plan`, `/api/template-run` and `/api/template-pools` and the job queue; the Create switch is still to come.

### Fixed
- A variant saved from the Tweaker was recorded as having passed the gates without being checked; it is now recorded as not checked (shown with `?`).

### Changed
- **Interface clarity (product review):** production cards say "gates ✓" and "awaiting human review" instead of "PASS"; cards show their date; demo and test runs are hidden by default (a checkbox shows them); "36-gate" wording is now "21 automatic checks"; Turkish gate keys show an English label; Insights opens with a plain "how to read this" note; required Create fields are marked; the Studio form groups content and look-and-sound fields; packs in the Assets list show a "to fix" badge when Fix Assets has work to do.
- **Small interface fixes:** the Project Studio no longer scrolls sideways in narrow windows (checked at 800 and 500 px); the gameplay sliders have their own group; Create shows a warning when Ollama is off or a model is missing; an "Try an example" button fills a ready brief and moves to Generate; keyboard use: cards open with Enter or Space, focus rings are visible, the main navigation marks the current page, and form fields without a label got one.
- A cut-off sprite is never installed automatically any more: after rating 54 regenerated sprites by eye (18% poor, no measure told them apart) the panel shows up to two candidates beside the original with Use this / Try again / Keep the original. The text-only last resort is dropped for cut-off sprites; candidates that copy the cut are rejected by a completion rule.

### Fixed
- The straight-edge check for a copied cut rejected objects that are flat by nature (a cube, a gem's top); it now also needs the candidate to be no longer than the cut original.

### Known limits (this round)
- Cut-off regeneration was measured on 68 real sprites in three samples (23 of 24 and 31 of 32 whole in the two independent ones, the other one parked for a choice); a 50% cut can change the outline. Mesh simplification was tried on a synthetic model and one real model (DamagedHelmet, with the limit lowered); not seen in three.js. Contrast uses one colour or the pack's backdrop, not real gameplay frames. The first browser CI run (manual dispatch) passed in 30 minutes.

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
