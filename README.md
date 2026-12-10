# Playable Ad Studio

By **Yusuf Arda Kuş**. A local studio for playable ads: pick one of five developed games, then either choose what should vary or type one theme sentence, and get checked variants a person can approve and export. Every model runs on the machine; no cloud API, no API keys.

<table>
<tr>
<td align="center"><img src="docs/img/flagship_match3.jpg" width="170" alt="Royal Jewels, a match-3 playable"><br><sub><b>Royal Jewels</b> · match-3</sub></td>
<td align="center"><img src="docs/img/flagship_block_blast.jpg" width="170" alt="Sky Blocks, a block puzzle playable"><br><sub><b>Sky Blocks</b> · block puzzle</sub></td>
<td align="center"><img src="docs/img/flagship_bottle_sort.jpg" width="170" alt="Alchemist Cellar, a tube sorting playable"><br><sub><b>Alchemist Cellar</b> · tube sort</sub></td>
<td align="center"><img src="docs/img/flagship_merge_up.jpg" width="170" alt="Merge Garden, a merge playable"><br><sub><b>Merge Garden</b> · merge</sub></td>
<td align="center"><img src="docs/img/flagship_cannon_smash.jpg" width="170" alt="Cannon Smash, a 3D physics playable"><br><sub><b>Cannon Smash</b> · 3D physics</sub></td>
</tr>
</table>

**▶ Demo video: [youtu.be/f6ijQPZ8SEk](https://youtu.be/f6ijQPZ8SEk)**

**🎮 Play these five in your browser (no install): [phaldors.github.io/playable-ad-studio/play](https://phaldors.github.io/playable-ad-studio/play/)**. Each is one offline HTML file of about 1 MB, with art drawn locally by FLUX.2.

<p align="center"><img src="docs/img/finding_judge_vs_gates.gif" width="640" alt="One ad, six cases: a vision-model judge and the browser gates each miss different injected faults"></p>

**What the checks catch, measured:** on 65 injected faults the vision judge flags 39, the earlier gates 16, together 49, with 0 of 13 clean ads flagged. Details in [Measuring the model parts](#measuring-the-model-parts).

## Two ways in

Playable ads are the short interactive ads that mobile games run to get installs. A creative team needs many variants of one idea, and every variant has to be checked before money goes behind it.

1. **From a template (no model):** pick one of the five developed games, choose what should vary (hook, CTA text, palette, style, scene, character, difficulty; up to 30 variants) and generate. 29 variants took 139 s to build and check on an 18-core Mac.
2. **From one sentence:** pick a game, write a theme, and local models plan and draw the art ([Theme to ad](#theme-to-ad)).

A brief written as free text still works from the command line (`studio.pipeline`); the Create page no longer offers it, because the template and the sentence cover what it did.

Both end the same way: gates in real Chrome, a person's decision, and one zip of the approved ads for six ad networks.

**The LLM never writes game code.** When models were asked to write the whole playable, the best one passed every gate on 6 of 10 briefs (2 of 10 under a strict 3:1 contrast rule). So the games are hand-written and tested, and the model only fills a validated config.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/architecture-dark.svg">
  <img alt="Architecture: a template choice or a theme sentence becomes a validated config, then a game template and a single HTML file; gates in Chrome, a repair agent, human review and export" src="docs/architecture.svg">
</picture>

**What this is not:**
- Not tested in a real ad network: MRAID is checked against a stub I wrote.
- No real campaign data. The data lab uses generated sample data.
- Difficulty comes from bots (a careful one and a casual one), not from human players.
- Theme to ad changes tiles, sprites and backgrounds. Frames, buttons and mascots keep the built-in art.
- One local user: the decision log shows changes, but there is no login or roles.

## Theme to ad

<p align="center"><img src="docs/img/theme_to_ad.jpg" width="520" alt="The same Cannon Smash template with two art packs: a daytime meadow and a space base on a snowy mountain"></p>

One box on the Create page: pick a game, write a theme, or run `python -m studio.themeflow request.json` with `{"theme": "...", "module": "match3"}` (any language; modules: `match3`, `block_blast`, `bottle_sort`, `merge_up`, `cannon_smash`).

1. **Plan:** a local LLM turns the sentence into picture descriptions and ad texts for the chosen game. Fields that must name one thing (a gem, a block) are cut to their first item, and the slogan is capped at 26 characters so it fits the game's one-line box.
2. **Art:** FLUX.2 klein draws the pictures: a background and the sprites the game uses (five gems, six blocks, five merge levels, a bottle, or the 16 Cannon Smash pictures), the sprites by the base model (a style LoRA trained on this project's own sprites exists but is off by default because its benefit was not shown, see "Measuring the model parts"). A sprite that fails the quality gate is redrawn.
3. **Art critic:** a local vision model checks every sprite against what it had to show. A rejected one gets its description rewritten and is redrawn; the new picture is used only if the critic accepts it, otherwise it is flagged for the person.
4. **Variants and gates:** the pictures become an asset pack, the game is rendered at three difficulty levels (normal, easy, hard) and checked in real Chrome.
5. **Repair agent:** a variant that fails is patched and checked again. A person approves.

Six real runs are recorded in [`experiments/evals/theme_runs.json`](experiments/evals/theme_runs.json) (`python -m studio.evals --only theme`):

| Game | Theme typed | Pictures | Accepted first try | Run time |
| --- | --- | --- | --- | --- |
| Match-3 | pirate island at sunset (two runs) | 5 each | 1 of 5 each | 8 min |
| Block Blast | candy kingdom at night | 6 | 3 of 6 | 8 min |
| Merge Up | enchanted garden in spring | 5 | 3 of 5 | 6 min |
| Magic Sort | alchemist laboratory in a snowy mountain | 1 | 1 of 1 | 2 min |
| Cannon Smash | a space base on a snowy mountain | 14 | 9 of 14 | 15 min |

Every run ended with variants that passed the gates, but about half of the sprites were not accepted by the critic at once (50% of 36; 56% after redraws), and the ones still flagged were left for a person. The same prompt gave a very different Match-3 result on two runs: an earlier one drew five clean skull gems, these two drew plain coin-like orbs. Ad texts come out in English. One run each on an 18-core Apple Silicon Mac; this is not a success rate.

<p align="center"><img src="docs/img/art_critic_faces.jpg" width="640" alt="Top row: block faces with a stray letter A above the skull. Bottom row: the same blocks redrawn without it"></p>

A real fault that passed every automatic gate: a stray "A" on all six blocks (an article from the plan ended up inside the image prompt). The critic caught all six and the redraws are clean. It is weak where the image model cannot draw the thing at all: coloured jar fillings keep coming out as candies ([experiment 013](experiments/013-art-critic/)).

## The studio

<table>
<tr>
<td align="center"><img src="docs/img/studio_v3_create.jpg" width="420" alt="Create page with the theme box and the template cards"><br><sub><b>Create</b>: type a theme, or pick a template and what should vary</sub></td>
<td align="center"><img src="docs/img/studio_v3_run.jpg" width="420" alt="Run page with the normal, easy and hard levels of a themed Cannon Smash ad"><br><sub><b>Run page</b>: gate results, approve or reject, live preview, export</sub></td>
</tr>
<tr>
<td align="center"><img src="docs/img/studio_v3_ai_art.jpg" width="420" alt="Local image generation page with a pack of blocks and a dragon mascot"><br><sub><b>AI art</b>: sprites, mascots and scenes generated locally, with contrast checks</sub></td>
<td align="center"><img src="docs/img/studio_v3_insights.jpg" width="420" alt="Insights page comparing gate results with human decisions"><br><sub><b>Insights</b>: gates pass 98% of variants but a person accepted 21% (19 decisions, one reviewer), so passing the gates does not mean an ad is good</sub></td>
</tr>
</table>

- **Live editor:** texts, colours, mascot, music and difficulty with a phone preview and no model call; save as a new variant, compare two, export.
- **Local AI checks:** gate run on the edited ad, a vision model's opinion of two screenshots (advisory), suggested fixes and four hook angles in EN, TR, ES or DE.
- **Difficulty report:** for Match-3, Block Blast, Bottle Sort, Merge Up and Cannon Smash, bots play the built game on its own level: a careful player takes the best move it sees, a casual one does so half of the time (30 games). It shows who wins, the move count, an estimated time and a verdict (too easy, too hard, too long, balanced). Neither player is calibrated against people. The other games show a formula estimate, labelled as not played.
- **Export:** AppLovin, Unity, ironSource, Meta, Google and Mintegral wrappers with a static compliance report, plus 9:16, 1:1 and 16:9 video.
- **Asset repair:** measures every sprite with plain image maths, repairs what it can and regenerates the rest with FLUX.2; a cut-off sprite is never replaced without your choice. [How far it was checked](docs/FIX_ASSETS.md).
- **Automation:** exports an n8n workflow that calls the studio (not run end to end), and `docker compose up --build` starts both.

## Quality gates

17 blocking gates, a playability gate and three informational checks run in headless Chrome, portrait and landscape: file size, single file, `mraid.open` on the CTA, clean load, CTA in the first frame, contrast, CTA size and visibility, orientation, no store opening on the first tap, timer and sound only after the first interaction, WebGL fallback, load time, touch drag, exactly one `mraid.open`, config validity.

- 15 of the 17 are fully automated. G11 is checked by hand. G13 (WebGL fallback) only looks for a `try`/`catch`, which proves little, so Cannon Smash's fallback is also tested in a browser with WebGL turned off.
- Validated with 10 deliberately broken fixtures. Two thresholds (contrast, playability) were tuned after seeing pilot results.

## Measuring the model parts

`python -m studio.evals` scores every model-dependent part and exits with an error when one drops below its recorded reference (`--live` asks the models again). Weak results stay in the table on purpose ([details](experiments/evals/)):

| Part | Result | n |
| --- | --- | --- |
| Art critic | accepts 91% of good sprites, catches 100% of wrong ones | 45 |
| Repair agent on planted single faults | 14/14, after fixing a tool bug this set found | 14 |
| Vision QA on whole screens | flags only 50% of broken screens (the CTA gates flag all 60 of these, but the defects sit below the gate thresholds by construction; see [012](experiments/012-vlm-qa-accuracy/)) | 60 broken, 48 clean |
| Vision QA on faults the gates do not measure (stray text, covered or hidden board, clipped HUD) | flags 60% of them (obvious ones 26/26, hidden/displaced board 13/26, clipped HUD 0/13); the gate suite before G21-G24 flags 16 of 65 (mostly the blank board, 11/13), together 49 of 65; 0 of 13 clean ads flagged; four new gates (G21-G24) now catch these, 0 false flags on 216 real variants, but that test is circular; see [013](experiments/013-vlm-qa-ungated-defects/). On a held-out set a stricter PASS score (93) flags 74/92 faults instead of 40/92 with 0/25 clean ads flagged, but it wrongly flags 8 of 48 clean ads of the older set and has no margin; see [014](experiments/014-vlm-qa-heldout/) | 65 faulty, 13 clean |
| Ad judge against human labels | no better than always giving the most common answer on 4 of 5 questions | 42 |
| Style metric for the LoRA | AUC 0.57, close to chance. A blind pick by one person chose the picture *without* the LoRA as closer to the training sprites in 15 of 16 pairs, so the LoRA's benefit is not shown ([010](experiments/010-flagship-lora/)) | 32 |

**Main finding: a vision-model judge is a smoke alarm, not a gate.** On faults the gates measure, the model flags 50% (30/60); on faults the gates were not written to measure, the gates flag 16 of 65 (25%) and the model 39 (60%); together 49 of 65 (75%). They fail in different places, so the gates stay the only blocking checks and the model's verdict is a flag, not an approval. A stricter score threshold raised recall on a held-out set from 40 to 74 of 92 faults with 0 of 25 clean ads flagged, but it has no margin and wrongly flagged 8 of 48 clean ads on an older set, so it depends on the model, the prompt and the temperature together. Limits: CSS-injected faults, first frame only, one model, one pass, no human labels. Details and frozen designs: [012](experiments/012-vlm-qa-accuracy/), [013](experiments/013-vlm-qa-ungated-defects/), [014](experiments/014-vlm-qa-heldout/).

Earlier model comparisons (which LLM fills configs best, four languages, a hook-versus-game flagger) are written up with their sample sizes in [`experiments/`](experiments/).

## The games

Five games are developed and tested: Match-3, Magic Sort (tube sort), Block Blast, Merge Up (merge touching twins) and Cannon Smash. The Studio offers only these. The other templates (Tap & pop, Memory, Catch, Sort, Runner and others) stay in the code as frozen extensions: their tests are marked `frozen` and `slow` and run only without `-m "not slow"`. New games plug in as extensions: [docs/ADDING_A_MODULE.md](docs/ADDING_A_MODULE.md).

Seven built-in mascots with four moods each, three visual styles, seven background scenes, and artist asset packs that replace any of the built-in art.

![Seven mascots, four moods each](docs/img/mascots.png)

## Quick start

Requirements: Python 3.12, Google Chrome, and for the model features Ollama with `gemma4:26b` and `qwen3-vl:32b-instruct` (the art critic uses `qwen3-vl:8b-instruct`). Drawing new art also needs mflux with FLUX.2 klein. Hardware notes: [docs/HARDWARE.md](docs/HARDWARE.md).

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m studio.doctor              # says what is missing and how to fix it
.venv/bin/python review/server.py 8767         # http://localhost:8767
```

With Docker instead (Chromium for the gates and Node are inside the image; Ollama stays on your machine and is reached through `OLLAMA_HOST`):

```bash
docker compose up --build            # http://localhost:8767 (STUDIO_PORT=8790 docker compose up for another port)
docker compose exec studio python -m studio.doctor
```

Without Ollama the template path (variants, gates, export) still works. Add `--profile n8n` to also start the optional n8n container. Checked on 2026-12-09: page served, foreign Host header refused, all five games load, a two-variant template run passed its gates inside the container.

From the command line: `.venv/bin/python -m studio.pipeline examples/gem_crush.json --variants 4`

Tests:

```bash
.venv/bin/python -m pytest tests -q -n 8 --dist=worksteal -m "not slow" --timeout=1800   # daily: about 4 min
.venv/bin/python -m pytest tests -q -n 8 --timeout=1800                                  # everything: about 19 min
```

On 2026-12-08 the full run passed 1,283 of 1,283. Gate checks run in real time, so a heavily loaded machine can fail them; rerun before trusting such a failure.

## Data lab (side project, synthetic data)

Not part of the flow above. These run on generated or uploaded sample data, so no number here describes a real campaign.

- **Attribution warehouse:** SQL star schema with a read-only explorer, Bayesian A/B winner promotion into a retrieval memory, and a [dbt project](warehouse_dbt/README.md) with 7 models and 42 data tests, run on DuckDB and BigQuery Sandbox.
- **Gameplay simulator (command-line experiment):** random, greedy and tabular Q-learning players on Python copies of four puzzle games. The Studio does not use it; its difficulty report plays the built ads. With the default levels the Q-learning player did **not** beat the greedy rule in any of the four, and in Match-3 it won less often than random play (50% against 65%, about 100 games each).

## Repository map

- `studio/`: config schema, game templates (`modules/`, `ext_modules/`), gates, orchestrator, theme flow, repair agent, evaluation
- `review/`: studio server and UI
- `experiments/`: numbered spikes with raw results, and `evals/` with the recorded references
- `docs/`: architecture decisions, article, security notes, playable demos
- `tests/`: gates, game logic, model flows with fake models, studio server

[Roadmap](ROADMAP.md) · [Architecture decisions](docs/decisions/README.md) · [Security notes](docs/SECURITY.md) · [Changelog](CHANGELOG.md) · [Third-party components](THIRD_PARTY.md) · [Article](docs/ARTICLE.md)

Only my own and CC0 material; no real company's ads or art are scraped, shared or used for training. All game names are fictional. **Licence:** none, on purpose: all rights are reserved. Third-party components keep their own licences.
