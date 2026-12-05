# Roadmap

Last updated: 2026-12-04. This is a plan, not a promise: items move when the evidence says they should. Each item has an exit criterion, and a claim only goes into the README after it has been measured.

## Principles

1. **The LLM never writes game code.** It fills a validated config; games are hand-written templates.
2. **Deterministic gates are the only blocking checks.** The vision-language judge and the RL simulator are advisory.
3. **Measure before claiming.** Criteria are written down before a run (see experiments 007 and 012), and a missed criterion is reported as missed.
4. **Everything runs locally.** No cloud API, no per-ad cost, creatives never leave the machine.

## Where it stands (2026-12-04)

| Area | State | Known limit |
| --- | --- | --- |
| Pipeline: brief to validated config to single-file playable | Working, 15 templates, 21 automated checks in headless Chrome | Difficulty is simulated, not human-tested |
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
| Docker verification | **Mostly done 2026-12-05.** The old setup did not build (Python 3.10 base image), the studio listened on loopback only inside the container, and n8n could not reach it. All three are fixed; both containers start and a generated ad passes the gates inside the container (arm64). Remaining: import the generated workflow into n8n and run it end to end, and try x86-64 (for example in CI) |
| Shorten the full suite | **Done 2026-12-05.** The full run took about 61 minutes with 8 workers. Each gate check is mostly fixed waiting (about 29 s per variant), so workers sat idle and the 17 per-game sweeps bunched up at the end. The sweeps are now one test per variant and the documented command uses 16 workers: 1,057 tests pass in 8 minutes 17 seconds (16 fail, all in a local-only game module). Exit criterion was 35 minutes or less |
| Weekly full-suite CI | A scheduled workflow runs the browser tests (the fast job stays on every push); failures are visible on the repository |

## Milestone 2: Measure better

Goal: replace each "simulated" or "advisory" caveat with a number.

| Item | Exit criterion |
| --- | --- |
| VLM QA v2 (experiment 013) | Try a cropped button check, specific per-question prompts, and a prompt without the score hint. Re-run the same 108 items plus new ones, 3 repeats each. Pre-registered target: overall recall >= 70%, each of tiny, low-contrast and covered >= 50%, false flags <= 15%, consistency >= 85%. Report the result either way |
| Human playtest of difficulty | 5 to 10 players try the four flagship games; compare measured win rate and time with the RL simulator's prediction; publish the table, including where they disagree |
| Real network check | At least one exported package passes a real network's own validator; the README says which and how |
| Automatic asset repair | Stage 1 done 2026-12-05: deterministic sprite repair (shadow, loose pieces, framing, contrast) with preview and restore. Stage 2 done 2026-12-05: sprites that cannot be repaired are regenerated in place with FLUX (shadow-free prompt, fresh seeds, accepted only if every check passes, original kept). Stage 3 done 2026-12-05: 3D models are measured and fitted into their slot by width, depth and height; follow-ups the same day: the slot table and `Assets.fit3d` / `Assets.fitShadow` live in the shared runtime (`studio/assets.py`, `studio/modules/assets.js`), tested in a real browser (`tests/test_fit3d.py`), and the VLM QA card shows the measured asset scan. Improvement round 2026-12-05: one-click repair that also regenerates with FLUX (img2img from the original plus the style LoRA, progress bar), gate verification with automatic undo, sparkle-safe fragment removal calibrated on 10 real packs, size consistency, texture downscaling, upload warnings. Open: mesh simplification and per-sprite contrast against the real scene. Exit for each stage: a test on the repository's own packs shows the repair removes the flagged problem without a new one |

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
| Split `review/home.html` | Scripts and styles in separate files; no behaviour change; UI screenshot checks pass |
| API reference | Each `/api/*` route documented with request and response examples |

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
