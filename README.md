# Playable Ad Studio

By **Yusuf Arda Kuş**.

> **Temporary README.** A fuller write-up (results, demo, article) is planned. Private repo, work in progress.

Brief in, playable ads out: the studio generates playable ad variants for mobile games,
**tests them in a headless browser**, checks them with deterministic gates plus a VLM judge,
and puts them in front of a human reviewer. Everything runs locally (Ollama), no API keys.

The main contribution is **measurement**: how reliable are the gates, the judge and the
test agent on known defects? Experiments and results live in `experiments/`.

## How it works

```
brief.json ──► orchestrator (LangGraph + local LLM) ──► config JSON
                 │ validate / repair / contrast tool
                 ▼
         template + config ──► single-file HTML playable (MRAID-ready, offline)
                 ▼
     gates G1–G17 (headless Chrome: size, CTA, contrast, touch drag, MRAID calls, playability …)
                 ▼
     review prep (forbidden-phrase warnings, VLM "hook matches game" judge)
                 ▼
     studio UI: human approves / revises (revision loop, max 3 rounds)
```

The LLM never writes game code. It only fills a validated config (theme, texts, params,
difficulty, music/sfx/juice options), so output is always a gate-tested template.

## Game modules (12)

| Module | Idea |
| --- | --- |
| Tap & pop | tap moving targets; bombs cost lives, golden targets +3 |
| Memory match | flip pairs |
| Catch | slide a basket; bad items cost lives, golden stars |
| Sort (two bins) | tap an item, tap its bin |
| Runner | one-tap jump, coins, flying obstacles, double jump |
| Drag & drop | match pieces to slots; timer, moving slots, decoys |
| Match-3 | swap gems; line / color / bomb boosters, ice |
| Tube sort | pour colors, deadlock detection, undo |
| Pin Rescue | pull pins in the right order (ice / fire / coins) |
| Parking Jam | slide cars out in their facing direction |
| Merge Garden | merge-2 with an optimal-move budget |
| Block Blast | drag blocks, clear lines |

Difficulty of the newer modules is measured by simulation (random-play win rate, solver
optimum), not guessed. New modules plug in as extensions: see
[docs/ADDING_A_MODULE.md](docs/ADDING_A_MODULE.md).

Shared layers: drawn SVG icon library (no emoji), generated music and sfx sets, a "juice"
layer (tutorial hand, combos, praise), artist asset packs, EN/TR studio UI.

## Quick start

Requirements: Python 3.12, Google Chrome, [Ollama](https://ollama.com) with `gemma4:26b`
(orchestrator) and `qwen3-vl:32b-instruct` (review judge).

```bash
python3.12 -m venv .venv
.venv/bin/pip install pydantic langgraph pillow playwright pytest
.venv/bin/python review/server.py 8767      # studio UI at http://localhost:8767
```

One-shot pipeline from the command line:

```bash
.venv/bin/python -m studio.pipeline examples/magic_sort.json --variants 4
```

Tests (about 80 minutes for the full suite; headless browser based):

```bash
.venv/bin/python -m pytest tests -q
```

## Repo map

- `studio/`: config schema, modules (`modules/`, `ext_modules/`), gates, orchestrator, pipeline, revision loop
- `review/`: studio server and UI (generate, runs, assets, human review)
- `experiments/`: numbered spikes with raw results (VLM judge, codegen, orchestrator, golden set, playtest agent)
- `test-assets/jelly-critters/`: a ready-made artist asset pack for trying the upload flow
- `docs/`, `PLAN.md`: contract and plan

## Principles

Only CC0 or self-made data. Synthetic benchmarks are labelled as such. Real company ads are
never scraped or shared.
