# Playable Ad Studio

By **Yusuf Arda Kuş**. A local tool that turns one playable-ad idea into many checked variants: pick a game template, choose what should vary, and every variant is tested in a real browser, flagged by deterministic gates and a vision-language judge, then approved by a person. A short brief can drive it too, through a local LLM ([Ollama](https://ollama.com)). No cloud API, no API keys.

<p align="center"><img src="docs/img/studio_v3_run.jpg" width="800" alt="Run page: seven variants of Gem Rush with gate results, approve and reject buttons and a live preview"></p>

> **Status: active end-to-end showcase** (Nov–Dec 2026). See [How it was built](#how-it-was-built) and [docs/ARTICLE.md](docs/ARTICLE.md).

**▶ 1080p Showcase Video: [youtu.be/S5SolqEbBIk](https://youtu.be/S5SolqEbBIk)** · Local rebuild: `python scripts/build_showcase_1080p.py`

**🎮 Play the demos in your browser (no install): [phaldors.github.io/playable-ad-studio/play](https://phaldors.github.io/playable-ad-studio/play/)** · Match-3, Block Blast, Bottle Sort, Merge Up; rebuild with `python scripts/build_pages.py`

## Start here

Playable ads are the short interactive ads that mobile games run to get installs. A user-acquisition (UA) or creative team needs many variants of one idea, fast, and every variant has to be checked before money goes behind it.

**Main path, from a template (no LLM needed):** pick one of the 16 hand-written game templates, choose what should vary (hook, CTA text, palette, style, scene, character, difficulty; up to 30 variants) and generate. Every variant is checked in real Chrome (29 variants took 139 s with parallel checks on an 18-core Mac), a person approves, and **Export approved** gives one zip with all approved variants for six ad networks plus a report. Decisions are written to a hash-chained log, so a later edit is detectable.

**Second path, from a brief:** a local LLM (through Ollama) turns a short brief into a validated config; the same templates, gates and review follow.

**Third path, from one sentence:** write a theme and local models draw the art for the Cannon Smash template ([Theme to ad](#theme-to-ad)).

**What this is not** (details in [Results, with their limits](#results-with-their-limits) and [Quality gates](#quality-gates-honest-status)):
- Not tested in a real ad network: MRAID is checked against a stub I wrote.
- No real campaign data. The Data lab part uses generated sample data.
- The variants differ in text, colour and difficulty, not in game idea.
- One local user: the decision log shows changes but there is no login or roles.
- The "5x faster than by hand" idea has not been measured.


## Quick start

Requirements: Python 3.12, Google Chrome, Ollama with `gemma4:26b` (orchestrator) and `qwen3-vl:32b-instruct` (review judge). What needs which hardware, and what was measured where: [docs/HARDWARE.md](docs/HARDWARE.md).

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m studio.doctor                    # checks Python, packages, Chrome, Ollama and tells how to fix what is missing
.venv/bin/python review/server.py 8767        # studio UI: http://localhost:8767
```

Optional: `docker compose up --build` starts the studio (`:8767`) and n8n (`:5678`), both published on the host's loopback only (the studio has no login); the container reaches Ollama on the host through `host.docker.internal:11434`. Ollama itself is not containerised. Verified on 2026-12-05 on Apple Silicon (arm64): both containers start, the studio and n8n answer on the host, n8n reaches the studio as `studio:8767`, and a generated playable passes all gates inside the container (the container uses Playwright's Chromium in place of Google Chrome, which has no Linux arm64 build). The earlier Docker setup did not build at all (its base image shipped Python 3.10); it was repaired as part of this check. The n8n flow itself (importing the generated workflow and running it end to end) and a Docker run on x86-64 were not tested.

One-shot pipeline from the command line (brief → variants → gates → review prep → report):

```bash
.venv/bin/python -m studio.pipeline examples/gem_crush.json --variants 4
```

Apply a reviewer's revision requests: `.venv/bin/python -m studio.revise runs/<run>`. Tests (1,170 collected on 2026-12-06, including two local-only game modules that are not in the repository; every game is exercised in a real browser and each gate check is mostly fixed waiting, so the sequential run takes well over an hour). Parallel runs on an 18-core Mac: 16 workers on 2026-12-05 took 8 minutes 22 seconds with all 1,160 passing; on 2026-12-06 a 12-worker run (with other Chrome processes busy in the background) took 10 minutes 26 seconds with 1,132 passing and 38 failing on gate time-outs (37 in `test_render_gates.py`, 1 in `test_artgen.py`), and the same two files passed in full (307 of 307) when run alone with 3 workers. If gate tests fail with `G4_yukleniyor_hatasiz`, it is load: lower the worker count or close other browsers:

```bash
.venv/bin/python -m pytest tests -q -n 8 --dist=worksteal -m "not slow" --timeout=1800   # fast tier, for daily work: 903 tests in about 4 min (2026-12-08)
.venv/bin/python -m pytest tests -q -n 8 --timeout=1800                                  # everything, before a push: 1,273 tests, all passed in 18 min 36 s (2026-12-08)
```

The fast tier skips the full variant matrix and two heavy browser files (marker `slow`, see `tests/conftest.py`). Gate checks run in real time, so a heavily loaded machine can fail them: the fast tier failed 8 variant tests in one of four runs on 2026-12-08; rerun before trusting such a failure.

Verified on 2026-12-05 from a clean clone of the repository (fresh Python 3.12 virtual environment, `pip install -r requirements.txt`): `python -m studio.pipeline --help` runs and the whole suite passes in a real browser (1,032 passed, 1 skipped, 0 failed, 7 minutes 33 seconds with 16 workers). Repeat it with `scripts/clean_install_check.sh` (offline tests, about a minute) or `scripts/clean_install_check.sh --full`. The live pipeline also needs Ollama and was not part of this check.

## What it does

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/architecture-dark.svg">
  <img alt="Architecture: brief to orchestrator to validated config to game template to single-file HTML, then gates, VLM flagger, human review and revision loop; Studio v2 tools sit on top of the same configs" src="docs/architecture.svg">
</picture>

1. A brief goes to a LangGraph orchestrator; the local LLM fills a **config**, never game code. The config is validated and repaired (at most 2 rounds).
2. A hand-written game template plus the config becomes a single-file offline HTML playable.
3. Gates run in headless Chrome (portrait and landscape). A VLM judge only flags; it never blocks.
4. A human accepts, revises or rejects in the Studio UI. Revisions loop at most 3 times, and every new variant passes the gates again.

## Theme to ad

<p align="center"><img src="docs/img/theme_to_ad.jpg" width="520" alt="The same Cannon Smash template with two art packs: a daytime meadow and a space base on a snowy mountain"></p>

One box on the Create page, or `python -m studio.themeflow request.json` with `{"theme": "..."}` in any language:

1. **Plan:** a local LLM turns the sentence into picture descriptions and ad texts. It never writes game code.
2. **Art:** FLUX.2 klein draws 16 pictures, the sprites with a style LoRA trained on this project's own sprites. A sprite that fails the quality gate is redrawn.
3. **Art critic:** a local vision model checks every sprite against what it had to show. A rejected one gets its description rewritten and is redrawn; the new picture is used only if the critic accepts it, otherwise it is flagged for the person.
4. **Variants and gates:** the pictures become an asset pack, the template is rendered in four variants and checked in real Chrome.
5. **Repair agent:** a variant that fails is patched and checked again. A person approves.

Measured on an 18-core Apple Silicon Mac, one run each: 9 min 9 s without the critic, 14 min 37 s with it. Two themes have been tried end to end; this is not a success rate.

<p align="center"><img src="docs/img/art_critic_faces.jpg" width="640" alt="Top row: block faces with a stray letter A above the skull. Bottom row: the same blocks redrawn without it"></p>

The picture above is a real fault that passed every automatic gate: a stray "A" on all six blocks (an article from the plan ended up inside the image prompt). The critic caught all six and the redraws are clean. It is weak where the image model cannot draw the thing at all: coloured jar fillings keep coming out as candies, and retrying costs minutes without fixing it ([experiment 013](experiments/013-art-critic/)).

## Measuring the model parts

`python -m studio.evals` scores every model-dependent part and exits with an error when one drops below its recorded reference (`--live` asks the models again). Weak results stay in the table on purpose ([details](experiments/evals/)):

| Part | Result | n |
| --- | --- | --- |
| Art critic | accepts 91% of good sprites, catches 100% of wrong ones | 45 |
| Repair agent on planted single faults | 14/14, after fixing a tool bug this set found | 14 |
| Vision QA on whole screens | flags only 50% of broken screens | 60 broken, 48 clean |
| Ad judge against human labels | no better than always giving the most common answer on 4 of 5 questions | 42 |
| Style metric for the LoRA | AUC 0.57, close to chance | 32 |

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

**The key decision: the LLM never writes game code.** When models were asked to write the whole playable, the best one passed every gate on 6 of 10 briefs (2 of 10 under a strict 3:1 contrast rule). So the games are 16 hand-written, gate-tested templates, and the LLM only fills a validated config (theme, texts, difficulty, music options). Details and the evidence are in the article.

## Quality gates (honest status)

17 blocking gates plus informational checks (strict 3:1 contrast, text overflow G18, three extra screen sizes G19, colour-vision simulation G20) run in headless Chrome: file size, single file (no external requests), `mraid.open` on the CTA, clean load, CTA in the first frame, contrast, CTA size, not covered, orientation, no store opening on the first tap, timer after the first interaction, silence before the first interaction, WebGL fallback, load time, touch drag, exactly one `mraid.open`, config validity, plus a playability gate.

- **15 of 17 are fully automated.** G11 is checked by hand; G13 (WebGL fallback) only looks for a `try`/`catch` in the file, which proves little: Cannon Smash, the one WebGL game, has its fallback tested in a browser with WebGL turned off (`tests/test_cannon_smash.py`).
- Validated with 10 deliberately broken fixtures. Two thresholds (G6 contrast, playability) were tuned after seeing pilot results.
- **MRAID is tested against a stub I wrote, not a real ad network SDK**, and the store link in `studio/sdk.py` is a placeholder. Treat the output as "MRAID-shaped and offline", not production-ready.

## Repository map

- `studio/`: config schema, game templates (`modules/`, `ext_modules/`), gates, orchestrator, revision loop, pipeline
- `review/`: studio server and UI (Create, Studio run page, assets, human review)
- `warehouse_dbt/`: data lab side project (dbt + BigQuery/DuckDB on synthetic attribution data)
- `Dockerfile`, `docker-compose.yml`: studio + n8n containers
- `experiments/`: numbered spikes with raw results (VLM judge, code generation, orchestrator, golden set, playtest agent, style LoRA, art critic) and `evals/`, the references for `python -m studio.evals`
- `docs/`: architecture decisions, article, security notes, duration data, module guide
- `scripts/`: gallery, test asset pack, demo video builder, architecture diagram generator
- `tests/`: gates, game logic, orchestrator with a fake LLM, studio server

## Project documents

[Roadmap](ROADMAP.md) · [Architecture decisions](docs/decisions/README.md) · [Security notes](docs/SECURITY.md) · [Changelog](CHANGELOG.md) · [Third-party components](THIRD_PARTY.md) · [Duration data](docs/DURATION.md) · [Adding a game module](docs/ADDING_A_MODULE.md)

**Licence:** none, on purpose: all rights are reserved. Third-party components keep their own licences (see THIRD_PARTY.md).

## How it was built

The experiment write-ups in `experiments/` say where each number comes from and how small the samples are.

## Principles

Only my own and CC0 material; no real company's ads or art are scraped, shared or used for training. Benchmarks here are synthetic and labelled as such. All game names are fictional.

---

# Reference: everything else

The sections below describe the individual features in detail. They are kept as written; the part above is the short version.

### Flagship Playable Ads (Local FLUX.2 2D Art + RL Balanced)

Real unedited renders from the pipeline (single-file offline HTML5 playables with local FLUX.2 2D assets, reactive AI mascots, Visual Objective HUDs, and RL Q-Learning balance verification):

<table>
<tr>
<td align="center"><img src="docs/img/flagship_match3.jpg" width="210"><br><sub><b>Match-3 (Gem Rush)</b>: 2D AI gems, 4 boosters, 2-HP crates, Visual HUD &amp; RL balance</sub></td>
<td align="center"><img src="docs/img/flagship_block_blast.jpg" width="210"><br><sub><b>Block Blast</b>: glossy 2D puzzle pieces, line laser VFX, Fly-to-HUD &amp; RL balance</sub></td>
<td align="center"><img src="docs/img/flagship_bottle_sort.jpg" width="210"><br><sub><b>Bottle Sort (Magic Sort)</b>: AI alchemist owl mascot, completion beam, Undo &amp; RL balance</sub></td>
<td align="center"><img src="docs/img/flagship_merge_up.jpg" width="210"><br><sub><b>Merge Up (Cozy Bakery)</b>: FLUX.2 2D pastries, shockwave VFX, progress HUD &amp; RL balance</sub></td>
</tr>
</table>

| | | |
| --- | --- | --- |
| **16** game templates, hand-written and gate-tested | **21** checks in real Chrome (17 gates + playability + 3 informational; G11 is checked by hand) | **800+** tests, every game exercised in a browser |
| **Local FLUX.2 AI Studio** (2D painterly tiles, boosters, 7+ reactive AI mascots, scenes + contrast gate) | **6 ad-network export** (AppLovin, Unity, IronSource, Meta, Google, Mintegral) + **9:16 MP4 Video Ad Generator** | **SQL Star Schema + CSV ingestion** (synthetic by default), **4-Game RL Q-Learning** &amp; **Hybrid RRF RAG** — **0** cloud calls in the core pipeline |

![Fifteen example games, first frame of each](docs/img/games.jpg)

*Fifteen of the playable ad templates rendered with built-in 2D AI mascots, scenes, and quality gates.*

### Studio Capabilities
- **Local Multimodal AI Asset Studio (`studio/artgen.py`, `#ai` tab):** Generates 2D painterly tiles, 4 Match-3 boosters (`row/col/bomb/color`), reactive mascots (`idle/happy/sad`), and full-bleed backgrounds locally with `mflux` / `FLUX.2-klein-base-4B`, gated by alpha-edge quality and per-sprite WCAG contrast checks.
- **Flagship 4-Game Feel (`match3`, `block_blast`, `bottle_sort`, `merge_up`):** Scripted opening 4-match rocket setup, booster combos, laser beams & shockwaves, dynamic `5×5 / 6×6` grid + 2-HP wooden crates, Visual Objective HUDs, Fly-to-HUD particles, low-move near-miss pulse + sad mascot, and 4 procedural theme music loops (`royal_harp`, `cozy_ukulele`, `dungeon_tension`, `arcade_rush`).
- **Playable-to-Video Ad Generator (`studio/videogen.py`, `/api/run/<run>/video`):** One-click headless Chrome CDP 2× screencast + smart gameplay auto-player (`bestMove` / `bestPlace` / solver) + synthesized AAC soundtrack (4 themes) + optional social Hook Banner + `ffmpeg` H.264 (`yuv420p`, `+faststart`) MP4 export in **9:16 Portrait**, **1:1 Square**, and **16:9 Landscape** with inline Studio preview.
- **6-Network Ad Export Packager (`studio/export.py`):** One-click wrapper per network plus a static compliance report (`PASS/WARN/FAIL`) for **AppLovin MAX**, **Unity Ads**, **IronSource / LevelPlay**, **Meta**, **Google Ads**, and **Mintegral** (single HTML or ZIP + `COMPLIANCE_REPORT.md`). The wrappers are checked against stubs, not against the real network SDKs.
- **Run page (`#run/<id>`):** the Studio tab lists every production with a first-frame thumbnail; opening one shows a grid of its variants (thumbnail, gate result, what differs from the base, approve and reject on each card), filter chips (all, passed, failed, not checked, approved, undecided) with counts, an inspector with a live preview, and an **Export approved (N)** button. A/B Compare, Video Ad and QA Report are buttons on the page. Thumbnails are made once per variant in the background and cached in the run folder. **Create** shows each template with a preview image.
- **Edit panel (`review/home.html`, `review/server.py`):** **Edit this variant** on the run page opens a panel inside the page (no modal): a phone preview (`9:16 · 16:9 · 3:4 · 4:3`), live parameter sliders, an A/B compare of two variants, approve/reject with a note, `Save as new variant` / `Overwrite`, and one export menu (all 6 networks + RL report as a ZIP, or a single network).
- **Local AI & QA card (`/api/tweak/qa`, `/vlm-qa`, `/vlm-fix`, `/ai-hooks`):** runs entirely on local Ollama. `Gate QA` runs the headless-Chrome gate suite on the current config and reports every sub-check (36 results across portrait and landscape). `VLM Visual QA` takes a 9:16 and a 16:9 screenshot and asks the local vision model (`gemma4:26b`, fallback `qwen3-vl`) for a 0-100 score, `PASS/WARN/FAIL` and findings. `Auto-Fix with AI` applies schema-validated hook/CTA/style/parameter fixes from those findings, and `4 UA Hooks` writes four hook angles (curiosity, challenge, urgency, satisfaction) in EN/TR/ES/DE. **The VLM score is advisory: its accuracy on this task has not been measured** (only the injected-defect judge and the hook-match flagger were, see the results table).
- **RL Auto-Balance (`/api/tweak/rl-balance`):** the Q-Learning simulator re-runs as the sliders move and `Easy / Sweet Spot / Hard` presets search the parameters for a target win rate. The simulator's states and actions are hand-chosen abstractions and are not calibrated against human players.
- **Fix Assets (`/api/pack/<id>/fix-scan`, `fix-apply`, `asset/<id>/restore`):** measures every 2D sprite in the selected asset pack with plain image maths (no model) and repairs what it can: detached shadows and loose specks, off-centre or badly framed sprites, and low contrast against the ad's background. Each repair is re-measured and offered only if it reduces the number of problems; you see before and after, choose which to apply, and the original is kept for one-click restore. Sprites that need new pixels (cut off, opaque) are listed, not touched. Changing a pack changes its hash, so earlier ads built from it fail the G17 check until regenerated. Checked on the repository's own packs: no false alarms on 5 of 9 packs; the findings elsewhere were detached grey shadows, decorative sparkles and low-contrast tiles. Sprites it cannot repair can be regenerated in place with local FLUX: a shadow-free prompt, fresh seeds, up to 3 attempts, and the new image replaces the old one only if it passes every check (tried on a real pack: an opaque placeholder became a clean transparent sprite on the first attempt, about 40 seconds). For 3D models (.glb) it reads each model's size (it agrees with three.js on the demo pack) and reports how the game fits it into its slot. The slot table (`SLOTS_3D` in `studio/assets.py`) is shared: it is embedded in the ad's pack data, and any 3D module can call `Assets.fit3d(THREE, root, role)` to fit a model by width, depth and height, and `Assets.fitShadow(THREE, light, scene)` to fit the sun's shadow frustum to what casts and receives shadows (on a local demo game the shadow texel went from 0.0195 to 0.0111 world units). The VLM Visual QA result also runs this measured scan next to it and links to the repair panel, because the VLM misses most sprite defects. One click on **Repair automatically** repairs what can be repaired, regenerates what cannot (cut-off or opaque sprites) with local FLUX and shows a progress bar; every original is kept and **Restore original** is in the Details panel. Details of how it was tuned and where it stops:
  - **Checked in the real ad.** With a Tweaker config, the repair is applied, the real ad's gates run before and after (about 30 s each), and the repair is undone exactly if a gate that passed before now fails.
  - **Calibrated on 83 sprites in 10 real packs.** The first version flagged a character's hand-made yellow sparkles as dust; a loose piece that is bright and coloured (saturation 0.3 or more) is now kept, grey or white pieces and dark shadow remnants are removed. A pure white sparkle cannot be told from a white speck.
  - **Regeneration looks at the original picture** and uses the style LoRA that goes with the style (`~/pa_lora/jelly.safetensors` for `jelly2d`). A cut-off sprite goes to the FLUX.2 edit model (`mflux-generate-flux2-edit` with the base model already on disk), told to complete the missing part and keep the reference's style, colours and outline; the result's colours are pulled back to the original's mean colour, and a result that still ends in a straight line on the cut side is rejected. Other flawed sprites use img2img from the original (0.6, then 0.4), and the last attempt is text only. On an apple and a plum from a real jelly pack, both came out whole on the first attempt with the same shape, colours, highlight and outline; that was two sprites. A larger check then cut 35% off one side of 12 real sprites from 6 packs (royal and jelly styles; characters and tiles; each side three times) and ran the real pipeline: 10 of 12 came out whole on the first run; of the two failures one was a cube that the straight-edge check wrongly rejected (its edges are flat by nature; now a straight edge counts as a copied cut only if the opposite side is not straight too) and one stopped with an error that was not recorded. Rerun with the fix, both passed on the first try, so 12 of 12 in the end, though that rerun is the sample the fix was made on and the unrecorded error was not reproduced. 9 of the 12 passed on the first seed and the other 3 on the second. The result is compared with the original: the silhouette overlap on the visible part and the colour distance give a similarity (0 to 1); the valid candidates found were between 0.83 and 1.0, and against the full original the finished sprites scored 0.75 to 0.96. Of up to three attempts the valid one closest to the original is installed (the search ends early at 0.85). Opaque sprites go to the edit model too ("remove the background, keep the object exactly"). The model stays loaded between images of one run (`studio/flux_worker.py`, a JSON-lines worker in the mflux environment; `PA_FLUX_WORKER=0` or any failure falls back to one process per image): about 50 seconds per sprite with an unloaded model, less for the next ones. The style that filled a pack is stored in its record and used for regenerating its sprites. A second check used 24 other sprites from the same 6 packs, with 20%, 35% and 50% cut off (about 50 seconds per sprite on a warm model, longer when it needs more than one attempt): 23 of 24 came out whole (14 on the first seed, 9 on the second or third; one cactus only through the text-only last resort), mean similarity to the full original 0.86 (range 0.72 to 0.94), and one failed: a gem whose flat top is natural was rejected by the straight-edge check three times. The check now also requires that the candidate is no longer than the cut original along the cut direction (a copied cut adds nothing; the gem's candidates were 1.7 to 1.9 times longer), and the gem then passed, but with a colour drift towards cyan, so the repaired sprite is whole and the same shape class, not an exact copy. A cut of 50% leaves little to copy: a star came out with similarity 0.59 and a different outline. A third check, on 32 sprites that had not been used for tuning or for either earlier check (13 from a pack of a different style, 7 in the 3D look with its own LoRA; 11, 10 and 11 sprites with 20%, 35% and 50% cut off), run after all the fixes above and with the error message recorded: 31 were installed straight away (25 on the first seed), the 32nd (50% cut off) produced three clean candidates of similarity 0.56 to 0.63 and was parked for the user's choice instead of installed, and none failed with an error. Installed results scored 0.83 on average against the full original (0.58 to 0.97), about 49 seconds per sprite. Looking at the pictures changed the picture of those numbers. 54 of the installed results from the two independent checks were rated by eye by one reviewer as good (22, same sprite and style), acceptable (22, same object but flatter or with details lost) or poor (10, 18%: a different object, artefacts, or the cut copied). The similarity score does not tell them apart (mean 0.92 for both good and poor), and neither did colour distance, outline darkness, detail or colour histogram: the ranges overlap completely. The only measurable defect was a copied cut, so a candidate is now also rejected when it is no longer than the cut original along the cut direction (below 1.12), or when it is straight on the cut side and shorter than 1.5 times that length; on 12 re-run sprites this removed the bomb and owl copies (the crate got no valid candidate, so its original stays). Over-completion (a head turned into a whole body, a different armour colour) is not caught by any check. Because of that, **a cut-off sprite is never installed automatically**: up to two valid candidates are shown beside the original and you pick one, ask for new ones (**Try again**) or keep the original; only unrepairable sprites that are not cut off (opaque ones) can still be installed without asking when the result is similar enough (0.75). The text-only last resort is no longer used for cut-off sprites: it ignored the picture and produced an unrelated character in 2 of 56 cases. An edit result below 0.5 similarity is not installed (the text-only last resort is exempt), and a clean result below 0.75 is not installed silently either: the candidates (up to three) are parked next to the pack and the panel shows them beside the original with **Use this** and **Keep the original**; nothing changes until you choose (`/api/pack/<id>/pending`, `asset/<id>/accept`, `asset/<id>/discard`). The dominant hue of a result that drifted is rotated back towards the original's (up to 40 degrees; a different colour is left alone). The edit model runs 12 steps instead of 30: on 10 of the sprites above both settings completed all 10 with the same mean similarity to the full original (0.88 and 0.88) in 41% less time (335 s against 573 s in total). Opaque sprites (a real sprite flattened onto a coloured square) were tried on 4 real sprites: 4 of 4 came out transparent with the object kept (similarity 0.84 to 0.99 against the original). The worker is now one shared server (unix socket in /tmp, started on demand, gone after 10 minutes without a request), so the model stays loaded between jobs, not only inside one. With no colour given, contrast is judged against the mean colour of the pack's own background picture. Heavy 3D models (over 20,000 triangles) are simplified when the optional `meshoptimizer` package is installed (`pip install .[mesh]`): triangles are reduced to about the budget, unused vertices and orphaned data are dropped so the file really shrinks, and the result is checked for a valid glTF structure; on a synthetic textured sphere of 51,000 triangles it came out under 20,000 and under 60% of the size with the same silhouette. Only positions steer the error (the package's attribute-aware call is broken), so a very strong reduction can stretch a texture along UV seams, and it was tried on one real textured model, the Khronos sample DamagedHelmet (15,452 triangles, so under the 20,000 limit; the limit was lowered for the test): at 8,000 triangles the vertex count went from 14,556 to 8,860, the dimensions and texture coordinates were kept and the mean gap between the old vertices and the nearest kept ones was 0.24% of the model's diagonal (a rough measure, not a surface distance); at 4,000 the mean gap was 0.67% and the height changed from 1.802 to 1.777. Most of the saving came from the textures, not the geometry (5 textures of 2048 px scaled to 1024 px took the file from 3.77 MB to 1.24 MB, simplification alone saved 0.2 MB). It was not loaded in three.js. Without the package heavy models are only reported. Not done: judging contrast on real gameplay frames instead of one colour (a repair is at least checked against the real ad's gates), regenerating animated sprite strips, the first weekly CI run, n8n end to end, and Docker on x86. Plain img2img kept the cut edge, and text only changed the style completely.
  - **Pack consistency:** a sprite much smaller or larger than the other sprites of its role (4 or more peers) is brought to their size. **3D:** textures over 1024 px are downscaled, models are baked to their slot. Not done: mesh simplification for models with too many triangles (needs a mesh decimator; they are only reported), and contrast measured against the real scene behind each sprite (the real-ad gate check after the repair covers the outcome instead).
  - **Upload warning:** a flawed sprite or model is flagged right in the upload row.
- **n8n pipeline and Docker (`/api/tweak/n8n-workflow`, `docker-compose.yml`):** generates an importable 10-node n8n workflow (webhook → RL balance → gate QA → VLM QA → save variant + export, or auto-fix on failure) that calls the studio's local endpoints. `docker-compose.yml` starts the studio and n8n side by side; the Docker setup is not exercised in CI (verified by hand on 2026-12-05, see below).
- **3D `.glb` and audio packs (`studio/assets.py`):** asset packs can carry `.glb` models (magic-byte check, 2.5 MB cap, sandboxed turntable preview) and uploaded music.
- **Live No-Code Polish Tweaker (`/api/tweak/render`):** Instant editing (0 LLM calls; server-side render measured at a median of 5 ms, max 14 ms over 25 requests on one Mac) of title, hook, CTA, colors, style, mascot, music theme, and game difficulty params with live phone preview, a palette contrast readout and direct network export.
- **Hybrid RRF RAG Creative Memory (`studio/rag.py`):** Indexes human-approved creatives and promoted **Bayesian UA Winners** using TF-IDF + optional local Ollama dense embeddings fused via Reciprocal Rank Fusion (`k=60`) and injects top winning examples into new LLM briefs. A UA winner is promoted only with at least 1,000 impressions, 20 installs and P(beat baseline) of 65% or more; otherwise nothing is promoted. The effect of the memory on output quality has not been measured.

<table>
<tr>
<td align="center"><img src="docs/img/studio_v3_create.jpg" width="420"><br><sub><b>Create</b>: pick a template (each with a preview), choose what should vary, get up to 30 variants that all go through the gates</sub></td>
<td align="center"><img src="docs/img/studio_v3_run.jpg" width="420"><br><sub><b>Run page</b>: variant grid with gate results, filters, approve/reject, live preview and Export approved</sub></td>
</tr>
<tr>
<td align="center"><img src="docs/img/studio_v3_ai_art.jpg" width="420"><br><sub><b>Local FLUX.2 AI Asset Studio</b>: 2D painterly tiles, boosters, reactive mascots, and scenes, with zero cloud calls</sub></td>
<td align="center"><img src="docs/img/studio_v3_insights.jpg" width="420"><br><sub><b>Insights</b>: the automatic gates pass 90% of the variants but humans accept 18% (22 decisions, one reviewer), so passing the gates does not mean a variant is good. The synthetic UA tables sit behind a separate &ldquo;Data lab&rdquo; section.</sub></td>
</tr>
</table>

## Look and art (local FLUX.2 2D AI + procedural fallbacks)

- **2D AI Mascots (`studio/assets/mascots/`):** seven built-in characters (`fox`, `cat`, `bear`, `knight`, `robot`, `alien`, `blob`) × three reactive moods (`idle`, `happy`, `sad`), generated locally with `FLUX.2-klein-base-4B` into compact transparent WebP sprites (~12–15 KB each) with three style finishes: `polished/royal` (rich 2D painterly), `jelly` (white sticker outline), and `chunky` (bold ink outline). Only the chosen mascot's three sprites go into a playable; SVG drawings remain the fallback.
- **Custom AI Asset Packs (`#ai` tab):** artists or users can generate themed 2D tiles, boosters, custom mascots (such as the Magic Sort Alchemist Owl), and full-bleed 2D backgrounds locally with automatic alpha-edge and WCAG contrast gating.
- **Backgrounds:** seven painted-layer SVG fallback scenes (candy, space, forest, ocean, desert, castle, city) plus full-bleed 2D AI scenes from asset packs, with a soft plate behind the CTA so the button always separates from the background.
- **Icons:** 78 drawn SVG icons with painted depth (fallback when no AI tile pack is attached).

![2D AI Mascots: seven characters, three reactive moods each](docs/img/mascots.png)

![One game, three styles](docs/img/styles.jpg)

![The seven background scenes](docs/img/scenes.jpg)

![The 78 drawn icons](docs/img/icons.jpg)

## The games (16)

Tap & pop, Memory, Catch, Sort, Runner, Drag & drop, Match-3 (boosters, ice), Tube sort, Pin Rescue, Parking Jam, Merge Garden, Block Blast, Odd One Out, Gate Rush (pick the better gate), Draw Shield (draw lines to protect a hero), Cannon Smash (3D: aim a cannon and knock down block towers; Three.js and Matter.js). Newer templates set their difficulty by simulation (random-play win rate, solver optimum); difficulty was **not** tested with human players. Three visual styles (`polished`, `chunky`, `jelly`; jelly derives its palette from the theme colour), generated music and sound sets, a shared "juice" layer (tutorial hand, combos), and artist asset packs that replace the built-in art. New games plug in as extensions: [docs/ADDING_A_MODULE.md](docs/ADDING_A_MODULE.md).

## Tools around the pipeline

- **Why did it fail?** The report explains each failed gate in plain language (likely cause + fix) from a rule table: `studio/explain.py`. Rules, not guesses.
- **Single-axis A/B package:** `python -m studio.ab runs/<run> [--check]` writes a zip with `control.html` plus one file per axis (palette, CTA, hook, ...), each differing from the control in exactly one thing, with hypotheses and optional gate results. Traffic split and analysis stay with the ad network.
- **Brand kit import:** `python -m studio.pipeline brief.json --brand-kit kit.json` takes colours, forbidden phrases, font and language; colours are kept unless contrast rules force a change (the change is reported), and the palette axis stays locked. No logo import (use an asset pack).
- **Studio UI:** the Create form has a language menu and brand-colour pickers (kept unless contrast rules force a change; the change is shown), and every run card has an **A/B package** download under the `⋯` menu (no gate check there; use `--check` on the CLI for that).
- **A/B results:** `python -m studio.abresults results.csv --manifest <ab>/manifest.json` compares each arm with the control (two-proportion z-test, Bonferroni-adjusted, Wilson intervals). With fewer than 1,000 impressions or 20 successes per arm it refuses to give a verdict ("insufficient sample"), and it prints how many impressions you would need for a 10% lift.
- **Logo in the brand kit:** `"logo"`, `"owner"` and `"rights_confirmed": true` put the logo into its own asset pack (shown on the end screen); without the explicit rights statement the logo is refused.
- **Performance probe (advisory, not a gate):** `python -m studio.perf file.html` measures frame times and long tasks with the CPU slowed 4x in desktop Chrome. It approximates a weaker phone and does not replace a real-device test.
- **Reproduce:** `python scripts/reproduce.py [fast|browser|all]` re-runs the offline tests, the experiment-010 dataset/training and the parallel browser tests, and writes `reproduce_report.md` with pass/fail/skipped per step.
- **Viewability:** the game starts when the ad is viewable and pauses (timers, animation frames, clocks, CSS animations, audio) when it is not, as Unity's published spec asks. Tested with the stub's `viewableChange` events on all 16 games, not with a real ad SDK.
- **Duration estimate (data, see [docs/DURATION.md](docs/DURATION.md)):** `python -m studio.duration` prints how long each game takes a fast (0.6 s/action) and a typical (1.0 s/action) player, from the config and the templates' pacing constants. It is a *model*: on three games a real bot matched it within ~10% (it checks the game's forced waits, not human speed). With these assumptions 9 of the 15 example games exceed 10 s even for a fast player; the 10 s line is a second-hand industry observation, not a verified rule, and I deliberately did not shorten any game.
- **Languages (`EN / TR / ES / DE`):** `--language tr|es|de` makes the LLM write title/hook/win in that language, swaps hook/CTA variants, and localizes all in-game system strings (`studio/modules/i18n.js`, verified by `tests/test_i18n.py`).
- **Store URL and end card:** `--store-url` (or the Create form) sets the address the CTA opens (https, `market://` or `itms-apps://`; anything else is rejected); without it the build uses a placeholder and the report and the network profiles say so. The end screen shows the game's own icon and name under the CTA (`juice.endcard`).
- **Animated art packs:** an image uploaded with tags `frames6` and `fps10` (or a file name like `item__frames6__fps10.png`) is a horizontal sprite strip; frames play only after the first touch and stop under `prefers-reduced-motion`. Frames should have the aspect ratio of the slot they fill.
- **Rewards:** a coin counter (+10 per point) and a one-time "Halfway!" (`juice.rewards`).
- **Game feel:** combo impact, "Almost there!", win stars, vibration after the first tap (`juice.haptics`), mascot reactions.

## Data lab (side project, synthetic data)

Not part of the main flow above (brief or template, variants, gates, human decision, export). These three pieces study how such a studio could be measured. They run on **generated or uploaded sample data**: no real ad network, MMP or campaign is connected, so none of their numbers describe real campaign performance.

- **SQL Warehouse & UA Creative Attribution (`studio/analytics.py`, Insights tab, "Data lab" section):** In-memory SQLite analytical warehouse (`runs`, `variants`, `decisions` + Star Schema `dim_creatives`, `dim_networks`, `fact_ad_events`) with SQL CTE + window-function KPIs, Vision Judge vs. Human agreement (`Precision / Recall / F1`), IPM / CTR / CPI / D7 ROAS rollup, Monte Carlo **Bayesian Beta-Binomial A/B Winner** promotion to RAG, and a safe read-only SQL explorer. Attribution rows come from an uploaded MMP/BigQuery-style CSV or, by default, a generated sample: no real ad-network data is connected.
- **dbt + BigQuery UA Warehouse ([`warehouse_dbt/`](warehouse_dbt/README.md)):** Layered dbt analytics project (`staging` → `intermediate` → `marts`, 7 models) mirroring the studio's Star Schema with 7-day rolling IPM windows, BigQuery `event_date` partitioning & `[network_id, module]` clustering, and **42 automated schema & singular data-quality tests** (`unique`, `not_null`, `relationships`, funnel monotonicity, ROAS consistency) verified on both local DuckDB (CI) and Google BigQuery Sandbox (synthetic attribution data).
- **Multi-Game RL Gameplay Difficulty Simulator (`studio/sim_agent.py`):** Tabular TD Q-Learning vs. Greedy vs. Random gameplay simulation across **Match-3**, **Block Blast**, **Bottle Sort**, and **Merge Up** measuring Win Rate %, Near-Miss conversion tension, and difficulty balance — interactive in the Insights tab and automatically attached to `/review` cards.
