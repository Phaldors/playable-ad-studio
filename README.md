# Playable Ad Studio

By **Yusuf Arda Kuş**. A local pipeline that turns a brand brief into playable mobile-game ads, tests them in a real browser, flags problems with deterministic gates and a vision-language judge, and puts them in front of a human reviewer. No cloud API, no API keys: the LLMs run through [Ollama](https://ollama.com).

> **Status: working prototype** (about a week of work, 3–9 Nov 2026). See [How it was built](#how-it-was-built). Written write-up: [docs/ARTICLE.md](docs/ARTICLE.md).

**▶ Demo video: [youtu.be/mKJ4rbipLt0](https://youtu.be/mKJ4rbipLt0)**: brief in, playable ads out, tested in a real browser, approved by a human.

![The 15 example games, first frame of each](docs/img/games.jpg)

*The 15 example games (fictional brands, first frame each; royal look with built-in mascots and scenes).*

| | | |
| --- | --- | --- |
| **15** game templates, hand-written and gate-tested | **21** checks in real Chrome (17 gates + playability + 3 informational; G11 is checked by hand) | **800+** tests, every game exercised in a browser |
| **Local FLUX.2 AI Studio** (2D painterly tiles, boosters, reactive mascots, scenes + contrast gate) | **6 ad-network export** (AppLovin, Unity, IronSource, Meta, Google, Mintegral) + Live No-Code Tweaker | **SQL Analytics**, **RL Q-Learning Simulator** & **Hybrid RRF RAG** — **0** cloud calls |

### Flagship Playable Ads (Local FLUX.2 2D Art + RL Balanced)

Real unedited renders from the pipeline (single-file offline HTML playables with local FLUX.2 2D assets, reactive mascots, Visual Objective HUDs, and RL Q-Learning balance verification):

<table>
<tr>
<td align="center"><img src="docs/img/flagship_match3.jpg" width="210"><br><sub><b>Match-3 (Gem Rush)</b>: 2D AI gems, 4 boosters, 2-HP crates, Visual HUD &amp; RL balance</sub></td>
<td align="center"><img src="docs/img/flagship_block_blast.jpg" width="210"><br><sub><b>Block Blast</b>: glossy 2D puzzle pieces, line laser VFX, Fly-to-HUD &amp; RL balance</sub></td>
<td align="center"><img src="docs/img/flagship_bottle_sort.jpg" width="210"><br><sub><b>Bottle Sort (Magic Sort)</b>: AI alchemist owl mascot, completion beam, Undo &amp; RL balance</sub></td>
<td align="center"><img src="docs/img/flagship_merge_up.jpg" width="210"><br><sub><b>Merge Up (Cozy Bakery)</b>: FLUX.2 2D pastries, shockwave VFX, progress HUD &amp; RL balance</sub></td>
</tr>
</table>

## What it does

```
brief.json ─► orchestrator (LangGraph + local LLM) ─► config JSON (validated)
                │ validate / repair (max 2) / contrast tool / auto-fix
                ▼
        game template + config ─► single-file HTML playable (offline)
                ▼
   gates G1–G17 + checks G18–G20 (headless Chrome, portrait + landscape)
                ▼
   review prep: forbidden-phrase warnings, VLM "does the hook match the game" flagger
                ▼
   studio UI: human accepts / revises / rejects ─► revision loop (≤3 rounds) ─► new variant
```

![Architecture](docs/architecture.svg)

### Studio Capabilities
- **Local Multimodal AI Asset Studio (`studio/artgen.py`, `#ai` tab):** Generates 2D painterly tiles, 4 Match-3 boosters (`row/col/bomb/color`), reactive mascots (`idle/happy/sad`), and full-bleed backgrounds locally with `mflux` / `FLUX.2-klein-base-4B`, gated by alpha-edge quality and per-sprite WCAG contrast checks.
- **Flagship 4-Game Feel (`match3`, `block_blast`, `bottle_sort`, `merge_up`):** Scripted opening 4-match rocket setup, booster combos, laser beams & shockwaves, dynamic `5×5 / 6×6` grid + 2-HP wooden crates, Visual Objective HUDs, Fly-to-HUD particles, low-move near-miss pulse + sad mascot, and 4 procedural theme music loops (`royal_harp`, `cozy_ukulele`, `dungeon_tension`, `arcade_rush`).
- **Playable-to-Video Ad Generator (`studio/videogen.py`, `/api/run/<run>/video`):** One-click headless Chrome CDP 2× screencast + smart gameplay auto-player (`bestMove` / `bestPlace` / solver) + synthesized AAC soundtrack (4 themes) + optional social Hook Banner + `ffmpeg` H.264 (`yuv420p`, `+faststart`) MP4 export in **9:16 Portrait**, **1:1 Square**, and **16:9 Landscape** with inline Studio preview.
- **6-Network Ad Export Packager (`studio/export.py`):** One-click SDK wrapping + static compliance report (`PASS/WARN/FAIL`) for **AppLovin MAX**, **Unity Ads**, **IronSource / LevelPlay**, **Meta**, **Google Ads**, and **Mintegral** (single HTML or ZIP + `COMPLIANCE_REPORT.md`).
- **Live No-Code Polish Tweaker (`/api/tweak/render`):** Instant (<50 ms, 0 LLM calls) editing of title, hook, CTA, colors, style, mascot, music theme, and game difficulty params with live phone preview and direct network export.
- **SQL Warehouse & UA Creative Attribution (`studio/analytics.py`, `#ana` tab):** In-memory SQLite analytical warehouse (`runs`, `variants`, `decisions` + Star Schema `dim_creatives`, `dim_networks`, `fact_ad_events`) with SQL CTE + window-function KPIs, Vision Judge vs. Human agreement (`Precision / Recall / F1`), IPM / CTR / CPI / D7 ROAS rollup, Monte Carlo **Bayesian Beta-Binomial A/B Winner** promotion to RAG, and a safe read-only SQL explorer.
- **Multi-Game RL Gameplay Difficulty Simulator (`studio/sim_agent.py`):** Tabular TD Q-Learning vs. Greedy vs. Random gameplay simulation across **Match-3**, **Block Blast**, **Bottle Sort**, and **Merge Up** measuring Win Rate %, Near-Miss conversion tension, and difficulty balance — interactive in `#ana` and automatically attached to `/review` cards.
- **Hybrid RRF RAG Creative Memory (`studio/rag.py`):** Indexes human-approved creatives and promoted **Bayesian UA Winners** using TF-IDF + optional local Ollama dense embeddings fused via Reciprocal Rank Fusion (`k=60`) and injects top winning examples into new LLM briefs.

<table>
<tr>
<td align="center"><img src="docs/img/studio_dark_runs.jpg" width="420"><br><sub><b>Studio Runs &amp; Distribution</b>: Preview, Live Tweaker, 6-Network Ad Export, 9:16 Video Ad MP4, and HITL Review</sub></td>
<td align="center"><img src="docs/img/studio_ai_assets.jpg" width="420"><br><sub><b>Local FLUX.2 AI Asset Studio</b>: 2D painterly tiles, boosters, reactive mascots, and scenes — zero cloud calls</sub></td>
</tr>
<tr>
<td colspan="2" align="center"><img src="docs/img/studio_analytics_rl.jpg" width="840"><br><sub><b>SQL Warehouse, UA Bayesian Attribution &amp; Multi-Game RL Simulator</b>: Star-Schema IPM/ROAS rollup, Bayesian winner promotion to RAG, and 4-genre Q-Learning balance testing</sub></td>
</tr>
</table>

**The key decision: the LLM never writes game code.** When models were asked to write the whole playable, the best one passed every gate on 6 of 10 briefs (2 of 10 under a strict 3:1 contrast rule). So the games are 15 hand-written, gate-tested templates, and the LLM only fills a validated config (theme, texts, difficulty, music options). Details and the evidence are in the article.

## Results, with their limits

| What | Result | Limit |
| --- | --- | --- |
| LLM writes the whole game (spike 003) | best model passes all gates 6/10, strict contrast 2/10 | 10 briefs, one generation each |
| LLM fills a validated config (spike 004) | 5% valid on the first try, **20/20 after ≤2 repairs** (gemma4:26b, ~7 s/brief) | 20 briefs, one run |
| VLM judge on real playable frames (spike 006) | **77%** of injected defects caught, 100% of good frames accepted; overlay only 7% | defects injected with CSS |
| VLM judge vs my labels, semantic questions (spike 007) | cannot replace a human (kappa ≈ 0 on most questions) | one labeller (me), n=42 |
| Orchestrator, 3 local models (exp. 011) | gemma4:26b valid after ≤ 2 repairs on 20/20 briefs vs qwen3:30b-a3b 14/20 and gpt-oss:20b 7/9 (15–20× slower) | 9–20 briefs per model, one run each; gpt-oss mostly failed on my token cap, not necessarily on ability |
| Orchestrator in 4 languages (exp. 011) | valid after ≤ 2 repairs in 78 of 80 runs; first-try validity 55–75% in every language, no language effect detectable | 20 briefs per language, one run each, one model, texts not reviewed by native speakers |
| Hook-vs-game flagger, pre-registered hold-out (spike 007) | 5/6 problem ads flagged, 1 false alarm in 12, binary kappa 0.75 | only 18 items, wide intervals |

## Quality gates (honest status)

17 blocking gates plus informational checks (strict 3:1 contrast, text overflow G18, three extra screen sizes G19, colour-vision simulation G20) run in headless Chrome: file size, single file (no external requests), `mraid.open` on the CTA, clean load, CTA in the first frame, contrast, CTA size, not covered, orientation, no store opening on the first tap, timer after the first interaction, silence before the first interaction, WebGL fallback, load time, touch drag, exactly one `mraid.open`, config validity, plus a playability gate.

- **15 of 17 are fully automated.** G11 is checked by hand; G13 applies only to WebGL games (ours do not use WebGL).
- Validated with 10 deliberately broken fixtures. Two thresholds (G6 contrast, playability) were tuned after seeing pilot results.
- **MRAID is tested against a stub I wrote, not a real ad network SDK**, and the store link in `studio/sdk.py` is a placeholder. Treat the output as "MRAID-shaped and offline", not production-ready.

## Look and art (all our own code)

- **Mascots:** seven characters × four moods, rendered from procedural 3D models with Three.js (`scripts/mascots3d/`, no AI model, no third-party art) into small WebP sprites. Three looks: flat cel-shaded (chunky), soft with a navy outline and white sticker border (jelly), soft with a dark violet outline (polished / "royal"). Only the chosen character's three sprites (about 60 KB) go into a playable; the SVG drawings remain the fallback.
- **Backgrounds:** seven painted-layer SVG scenes (candy, space, forest, ocean, desert, castle, city), day or night from the theme, with a soft plate behind the CTA so the button always separates from the scene (found by gate G6 when the scenes first used fixed palettes: 19 of 45 configurations failed before the plate, 0 after).
- **Icons:** 78 drawn SVG icons with painted depth (offset shading layers, bounce light, coloured outline). Honest limit: they are good for a prototype, not artist-grade.
- **Styles:** polished ("royal": gold-framed panels, jewel tiles), jelly (sky blue, white frames) and chunky (thick dark outlines).

![One game, three styles](docs/img/styles.jpg)

![The seven background scenes](docs/img/scenes.jpg)

![Mascots: seven characters, four moods each (royal set)](docs/img/mascots.png)

![The 78 drawn icons](docs/img/icons.jpg)

*Everything above is generated by scripts in this repository: `scripts/readme_media.py`, `scripts/readme_media_more.py`, `scripts/mascots3d/render.py`.*

## The games (15)

Tap & pop, Memory, Catch, Sort, Runner, Drag & drop, Match-3 (boosters, ice), Tube sort, Pin Rescue, Parking Jam, Merge Garden, Block Blast, Odd One Out, Gate Rush (pick the better gate), Draw Shield (draw lines to protect a hero). Newer templates set their difficulty by simulation (random-play win rate, solver optimum); difficulty was **not** tested with human players. Three visual styles (`polished`, `chunky`, `jelly`; jelly derives its palette from the theme colour), generated music and sound sets, a shared "juice" layer (tutorial hand, combos), and artist asset packs that replace the built-in art. New games plug in as extensions: [docs/ADDING_A_MODULE.md](docs/ADDING_A_MODULE.md).

## Tools around the pipeline

- **Why did it fail?** The report explains each failed gate in plain language (likely cause + fix) from a rule table: `studio/explain.py`. Rules, not guesses.
- **Single-axis A/B package:** `python -m studio.ab runs/<run> [--check]` writes a zip with `control.html` plus one file per axis (palette, CTA, hook, ...), each differing from the control in exactly one thing, with hypotheses and optional gate results. Traffic split and analysis stay with the ad network.
- **Brand kit import:** `python -m studio.pipeline brief.json --brand-kit kit.json` takes colours, forbidden phrases, font and language; colours are kept unless contrast rules force a change (the change is reported), and the palette axis stays locked. No logo import (use an asset pack).
- **Studio UI:** the Create form has a language menu and brand-colour pickers (kept unless contrast rules force a change; the change is shown), and every run card has an **A/B package** download (no gate check there; use `--check` on the CLI for that).
- **A/B results:** `python -m studio.abresults results.csv --manifest <ab>/manifest.json` compares each arm with the control (two-proportion z-test, Bonferroni-adjusted, Wilson intervals). With fewer than 1,000 impressions or 20 successes per arm it refuses to give a verdict ("insufficient sample"), and it prints how many impressions you would need for a 10% lift.
- **Logo in the brand kit:** `"logo"`, `"owner"` and `"rights_confirmed": true` put the logo into its own asset pack (shown on the end screen); without the explicit rights statement the logo is refused.
- **Performance probe (advisory, not a gate):** `python -m studio.perf file.html` measures frame times and long tasks with the CPU slowed 4x in desktop Chrome. It approximates a weaker phone and does not replace a real-device test.
- **Reproduce:** `python scripts/reproduce.py [fast|browser|all]` re-runs the offline tests, the experiment-010 dataset/training and the parallel browser tests, and writes `reproduce_report.md` with pass/fail/skipped per step.
- **Viewability:** the game starts when the ad is viewable and pauses (timers, animation frames, clocks, CSS animations, audio) when it is not, as Unity's published spec asks. Tested with the stub's `viewableChange` events on all 15 games, not with a real ad SDK.
- **Duration estimate (data, see [docs/DURATION.md](docs/DURATION.md)):** `python -m studio.duration` prints how long each game takes a fast (0.6 s/action) and a typical (1.0 s/action) player, from the config and the templates' pacing constants. It is a *model*: on three games a real bot matched it within ~10% (it checks the game's forced waits, not human speed). With these assumptions 9 of the 15 example games exceed 10 s even for a fast player; the 10 s line is a second-hand industry observation, not a verified rule, and I deliberately did not shorten any game.
- **Languages:** `--language tr|es|de` makes the LLM write hook/win in that language and swaps the hook/CTA variants for translated ones (hand-written tables; Turkish switches to a font that has the letters). **Limit:** in-game system strings ("Nice!", "Out of moves!") are still English.
- **Store URL and end card:** `--store-url` (or the Create form) sets the address the CTA opens (https, `market://` or `itms-apps://`; anything else is rejected); without it the build uses a placeholder and the report and the network profiles say so. The end screen shows the game's own icon and name under the CTA (`juice.endcard`).
- **Animated art packs:** an image uploaded with tags `frames6` and `fps10` (or a file name like `item__frames6__fps10.png`) is a horizontal sprite strip; frames play only after the first touch and stop under `prefers-reduced-motion`. Frames should have the aspect ratio of the slot they fill.
- **Rewards:** a coin counter (+10 per point) and a one-time "Halfway!" (`juice.rewards`).
- **Game feel:** combo impact, "Almost there!", win stars, vibration after the first tap (`juice.haptics`), mascot reactions.

## Quick start

Requirements: Python 3.12, Google Chrome, Ollama with `gemma4:26b` (orchestrator) and `qwen3-vl:32b-instruct` (review judge).

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python review/server.py 8767        # studio UI: http://localhost:8767
```

One-shot pipeline from the command line (brief → variants → gates → review prep → report):

```bash
.venv/bin/python -m studio.pipeline examples/gem_crush.json --variants 4
```

Apply a reviewer's revision requests: `.venv/bin/python -m studio.revise runs/<run>`. Tests (790; every game is exercised in a real browser, so the sequential run takes well over an hour; with 8 parallel workers the full suite took ~42 minutes on an 18-core Mac, last measured 2026-11-13):

```bash
.venv/bin/python -m pytest tests -q -n 8 --timeout=1800   # parallel (pytest-xdist); the per-module "15 variants" gate sweeps take ~4 minutes each, so do not use a short timeout
```

Verified: in a fresh virtual environment, `pip install -r requirements.txt` resolves and the offline tests (`test_config`, `test_orchestrator`, `test_revise`, 49 tests) pass, and `python -m studio.pipeline --help` runs. The browser-based tests and the live pipeline also need Chrome and Ollama and were not re-run on a clean machine.

## Repository map

- `studio/`: config schema, game templates (`modules/`, `ext_modules/`), gates, orchestrator, revision loop, pipeline
- `review/`: studio server and UI (create, runs, assets, human review)
- `experiments/`: numbered spikes with raw results (VLM judge, code generation, orchestrator, golden set, playtest agent, style LoRA)
- `docs/`: architecture decisions, article, security notes, duration data, module guide
- `scripts/`: gallery, test asset pack, demo video builder
- `tests/`: gates, game logic, orchestrator with a fake LLM, studio server

## Project documents

[Architecture decisions](docs/decisions/README.md) · [Security notes](docs/SECURITY.md) · [Changelog](CHANGELOG.md) · [Third-party components](THIRD_PARTY.md) · [Duration data](docs/DURATION.md) · [Adding a game module](docs/ADDING_A_MODULE.md)

**Licence:** none chosen yet; until the author picks one, all rights are reserved. Third-party components keep their own licences (see THIRD_PARTY.md).

## How it was built

The experiment write-ups in `experiments/` say where each number comes from and how small the samples are.

## Principles

Only my own and CC0 material; no real company's ads or art are scraped, shared or used for training. Benchmarks here are synthetic and labelled as such. All game names are fictional.
