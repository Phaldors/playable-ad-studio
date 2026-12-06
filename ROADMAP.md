# Roadmap

Last updated: 2026-12-05. This is a plan, not a promise: items move when the evidence says they should. Each item has an exit criterion, and a claim only goes into the README after it has been measured.

## Core and primary user (decided 2026-12-05)

**Core:** pick a playable template that fits a game's genre, change text, palette and hook, produce many variants, check each one with deterministic gates, and let a human approve. The brief and the local model are optional helpers on top of this, not the entry point.

**Primary user:** a user-acquisition or creative team that needs many playable variants of a game it already has. Fix Assets, the data lab (RL, Bayesian A/B, SQL) and the video generator are supporting modules; they do not get new features until the core flow is measured.

**Not yet measured:** whether this is faster than building by hand (a baseline timing is planned), and whether a real ad network accepts the exports.

## Principles

1. **The LLM never writes game code.** It fills a validated config; games are hand-written templates.
2. **Deterministic gates are the only blocking checks.** The vision-language judge and the RL simulator are advisory.
3. **Measure before claiming.** Criteria are written down before a run (see experiments 007 and 012), and a missed criterion is reported as missed.
4. **Everything runs locally.** No cloud API, no per-ad cost, creatives never leave the machine.

## Where it stands (2026-12-05)

| Area | State | Known limit |
| --- | --- | --- |
| Pipeline: brief to validated config to single-file playable | Working, 15 templates, 21 automated checks in headless Chrome | Difficulty is simulated, not human-tested |
| Template run: template to up to 30 variants, parallel gate checks, approved-variant export | Working (no LLM). 29 variants checked in 139 s on an 18-core Mac; one zip for six networks | Variants differ in text, colour and difficulty only; speed against hand-made variants never measured (H2 dropped) |
| Decision log | Hash-chained, `python -m studio.ledger` verifies | Detects edits, not the removal of the last line; no identity or roles |
| Studio v2 (project studio, A/B compare, RL balance, local AI and QA card, n8n flow) | Working, CI green | Docker setup and the n8n flow are not exercised in CI |
| 6-network export and 9:16 video | Working against local stubs | Never validated in a real network's checker |
| VLM Visual QA | Advisory; accuracy measured in experiment 012 | Recall 50%: misses tiny, washed-out and covered buttons |
| Insights (Bayesian UA A/B, SQL, RAG memory) | Working on synthetic data | No real UA data path |
| Public demos | Four playables on GitHub Pages | Pages are rebuilt by hand with `scripts/build_pages.py` |

## Milestone 1: Trust (reliability and reproducibility)

Goal: a stranger can clone the repository, run it, and get the same result the README describes.

| Item | Exit criterion |
| --- | --- |
| Clean-clone install test | **Done 2026-12-05 (local).** `scripts/clean_install_check.sh` clones the committed state, builds a fresh virtual environment, installs `requirements.txt`, runs the CLI and the tests. The full suite passed from a clean clone (1,032 passed, 1 skipped, 0 failed), so no test depends on files outside git. Remaining: the CI fast job already does a clean install on Linux for the offline tests; the weekly full run has not been observed yet |
| Docker verification | **Mostly done 2026-12-05.** The old setup did not build (Python 3.10 base image), the studio listened on loopback only inside the container, and n8n could not reach it. All three are fixed; both containers start and a generated ad passes the gates inside the container (arm64). Remaining: import the generated workflow into n8n and run it end to end. x86-64 is untested and not planned: there is no x86 machine to try it on, and CI has no Docker job |
| Shorten the full suite | **Done 2026-12-05.** The full run took about 61 minutes with 8 workers. Each gate check is mostly fixed waiting (about 29 s per variant), so workers sat idle and the 17 per-game sweeps bunched up at the end. The sweeps are now one test per variant and the documented command uses 16 workers: 1,057 tests passed in 8 minutes 17 seconds then, and 1,160 pass in 8 minutes 22 seconds now (2026-12-05, 16 workers, 18-core Mac, 0 failed; the 16 failures from a local-only game module were fixed). Exit criterion was 35 minutes or less |
| Weekly full-suite CI | **Done 2026-12-05.** `.github/workflows/ci.yml` has a `browser` job on a Monday schedule and on manual dispatch; the fast job runs on every push. The first manual run of the browser job (4 workers, ubuntu-latest, real Chrome) passed in 30 minutes 5 seconds, the fast job in 2 minutes 9 seconds. The Monday schedule itself has not fired yet |
| CI action versions | **Done 2026-12-05.** `actions/checkout` and `actions/setup-python` were bumped from v4/v5 (Node 20, being retired) to v7 (Node 24). Done when the fast job passes with no Node 20 warning |

## Milestone 2: Measure better

Goal: replace each "simulated" or "advisory" caveat with a number.

| Item | Exit criterion |
| --- | --- |
| VLM QA v2 (experiment 013) | Try a cropped button check, specific per-question prompts, and a prompt without the score hint. Re-run the same 108 items plus new ones, 3 repeats each. Pre-registered target: overall recall >= 70%, each of tiny, low-contrast and covered >= 50%, false flags <= 15%, consistency >= 85%. Report the result either way |
| Human playtest of difficulty | 5 to 10 players try the four flagship games; compare measured win rate and time with the RL simulator's prediction; publish the table, including where they disagree |
| Real network check | At least one exported package passes a real network's own validator; the README says which and how |
| Automatic asset repair | **Done 2026-12-05, with open items.** Stage 1: deterministic sprite repair (shadow, loose pieces with sparkle protection, framing, contrast, size consistency) with preview and restore, verified against the real ad's gates with automatic undo. Stage 2: sprites that cannot be repaired are regenerated with FLUX (edit model for cut-off and opaque sprites, style LoRA, hue correction, candidates scored by similarity to the original; clean but unsure results wait for the user's choice). Stage 3: 3D models are fitted into their slot, textures downscaled, and heavy models simplified when the optional `meshoptimizer` is installed; the slot table and `Assets.fit3d` / `Assets.fitShadow` are shared and tested in a real browser. Measured on real sprites: 12 and then 24 sprites with 20% to 50% cut off (23 of 24 whole, mean similarity to the full original 0.86), 4 of 4 opaque sprites, 12 edit steps as good as 30 on 10 sprites. Open: the 24-sprite check is one sample and one failed sprite led to a fix, a third sample of 32 passed, mesh simplification was tried on a synthetic sphere and one real model with the limit lowered, contrast uses one colour or the pack's backdrop rather than real gameplay frames, animated sprite strips cannot be regenerated, and a 50% cut leaves little to copy (one star changed outline). Exit for each stage: a test on the repository's own packs shows the repair removes the flagged problem without a new one |
| Asset repair: independent re-measure | **Done 2026-12-05, and it changed the design.** 32 sprites not used for tuning or earlier checks, error message recorded: 31 installed, 1 parked, 0 errors. Rating 54 results by eye (one reviewer) found 18% poor and 41% only acceptable, and no automatic measure separated poor from good. Fix: copied cuts are rejected by a completion rule, the text-only last resort was dropped for cut-off sprites, and a cut-off sprite is never installed without the user's choice (candidates, Try again, Keep the original). Open: over-completion and style drift are caught by no check; a second reviewer, or a VLM identity check measured against these ratings, has not been tried |
| Asset repair: heavy 3D model | **Partly done 2026-12-05.** Tried on the Khronos DamagedHelmet (15,452 triangles, limit lowered to 8,000 and 4,000): dimensions and UVs kept, mean vertex gap 0.24% and 0.67% of the diagonal; textures gave most of the size saving. Not done: a model really over 20,000 triangles, and loading the result in three.js to look at the seams |
| Asset repair: contrast on real frames | Judge sprite contrast against screenshots of the running ad instead of one colour; done when a low-contrast sprite on a gradient background is flagged and a readable one is not |
| Asset repair: animated strips | Regenerate or repair a multi-frame sprite strip with consistent frames; today only static sprites can be regenerated |

## Milestone 3: Real data and brand input

Goal: the studio works on something other than its own examples.

| Item | Exit criterion |
| --- | --- |
| Real UA data import | A CSV with impressions, installs and spend per creative loads into Insights; the same Bayesian rules apply; small samples stay marked as such |
| Brand kit import | Uploading a logo and a palette produces a branded ad that passes the contrast gates without manual edits |
| Pages build in CI | The demo pages are rebuilt and gate-checked by a workflow instead of by hand |

## Milestone 4: Maintainability

Goal: the code is easy to change and explain.

| Item | Exit criterion |
| --- | --- |
| Split `review/server.py` | Request handlers grouped by area (tweak, QA, export, analytics) with the same tests passing |
| Split `review/home.html` | **Done 2026-12-07.** Page structure stays in `home.html`; styles in `review/static/home.css`, script in `review/static/home.js` (served from a fixed list, no behaviour change, no horizontal overflow at 375, 768 and 1280 px) |
| API reference | Each `/api/*` route documented with request and response examples |
| README summary | The Fix Assets section opens with a short summary (what it does, what was measured, what it cannot do) and the measurement detail moves below it |
| UI: Productions preview | **Done 2026-12-06.** Each production card shows its first-frame thumbnail; Create shows a preview per template. Both are made once, in the background, and cached |
| UI: run page | **Done 2026-12-06.** `#run/<id>` replaces the modal for review: variant grid, filters, approve/reject per card, inspector, Export approved. Edit is now a panel inside the page (selected variant, Save as new variant, Back to the grid). Assets and AI Art follow the same layout (pack thumbnails, numbered steps, role badges, sticky Generate bar). Not done: Insights keeps the old layout (emoji removed) |
| UI: Create game type | The game type is chosen in two places (list and cards); keep one, after the browser tests stop using the list |
| UI: pack owner names | Pack owner names come from the user's own data; add an option to hide them in screenshots |
| Template run: API and job | **Done 2026-12-05.** `/api/template-plan`, `/api/template-run` and `/api/template-pools` call `studio/templaterun.py`; the job queue runs it as a `template` job (a real subprocess, no Ollama needed); the run shows up in Productions. Tested end to end with gates off; the interface is the next item |
| Template run: Create mode | **Done 2026-12-05.** Create opens in "From a template" (the "From a brief" form stays one click away): pick a template, set base fields, choose matrix values or the built-in set, see the variant count and gate time live, skip gates for a preview, generate. Browser test covers it |
| Template run: parallel gates | **Done 2026-12-05.** One Chrome per worker thread (up to 6, half the CPU cores). Measured on this machine (18 cores): 7 variants 203 s one after another, 58 s parallel; 29 variants 139 s (about 2.3 min; one after another about 14 min). Target of 5 min or less met. Not measured: a machine with fewer cores |
| Template run: batch export | **Done 2026-12-05.** Project Studio has "Export approved (N)": one zip with every approved variant for all six networks (`<network>/<run>_<variant>_<network>.<ext>`) and `EXPORT_REPORT.md` (gate status, size, SDK, status per variant and network). `GET /api/run/<id>/export-approved?network=<net>` narrows it to one network. Approved means "kabul" (Review) or "onay" (Studio/A/B pick). Not done: the store URL override is not offered in this button |
| Tamper-evident decision log | **Done 2026-12-05.** Every new line in `decisions.jsonl` carries the hash of the line before it (`studio/ledger.py`). Editing, removing or reordering a recorded decision is found by `python -m studio.ledger runs/<run>` or `GET /api/run/<id>/ledger`; old lines stay valid and are covered by the first new one. Limits: removing the *last* line is not detectable, someone who rewrites the whole file and every hash is not stopped, and there is still no identity or roles (one local user) |

## Exploring (no commitment)

- More game templates and a template authoring guide for non-engineers.
- A hosted read-only demo of the Studio.
- Multi-user mode (accounts, a job queue, shared storage). Only if people who would use it ask for it.

## Not planned

- Letting the LLM generate game code. Experiment results are in [docs/ARTICLE.md](docs/ARTICLE.md).
- Using the VLM judge as a blocking check.
- Claiming network compliance without a real network's validator.

## How progress is tracked

Each item above becomes an issue or a numbered experiment with a frozen criterion. Finished items are listed in [CHANGELOG.md](CHANGELOG.md), and results go into the experiment's own README before the main README changes.
