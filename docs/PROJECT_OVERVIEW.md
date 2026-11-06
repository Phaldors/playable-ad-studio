# Playable Ad Studio: full project overview (for external review)

This document is written so that someone who has never seen the project (another AI, a mentor, a hiring manager) can critique it honestly. Successes and gaps are listed together. Numbers come from the experiment READMEs in the repo; wherever I say "measured", the method and its limits are stated.

## 1. Who and why

Arda is an engineer aiming to become an AI Engineer and picked a single flagship project for the portfolio. The theme was chosen by reading AI Engineer job postings from Turkish mobile game studios (mobile game studios): **automated creation, testing and evaluation of ad creatives**. Skills that recur in those postings: agentic workflows, RAG, function calling, a creative-output evaluation pipeline, human-in-the-loop review. This project shows all of them in one system. It runs fully locally (Ollama): no API keys, no cost.

It is separate from, and more ambitious than, Arda's other portfolio projects (CitePilot: RAG, Support Triage Agent: LangGraph, DocuGuard, AI Ops Assistant).

## 2. What the product does

A **playable ad** is a mini game shown inside mobile game ads: the user plays for a few seconds and taps "Install" (a single HTML file, ≤5 MB, MRAID 2.0/3.0 compatible, offline).

The system takes a brand brief (JSON: brand, tone, goal, preferred mechanic, forbidden phrases, color rules) and produces several playable variants. It then **actually plays them in headless Chrome** and runs them through technical gates, produces VLM-judge warnings for questions that need judgment (e.g. does the hook match the game), and puts everything in a **human review UI** where a reviewer approves, revises or rejects. A revise request goes back into the generation loop.

```
brief.json ─► orchestrator (LangGraph + local LLM) ─► config JSON (validated)
                 │ validate / repair (max 2) / contrast tool / auto-fix
                 ▼
         template + config ─► single-file HTML playable
                 ▼
   gates G1–G17 (headless Chrome, portrait + landscape)
                 ▼
   review prep (forbidden-phrase warnings, 4-frame VLM hook judge)
                 ▼
   studio UI: human decision ─► revision loop (≤3 rounds) ─► new variant
```

## 3. Core architectural decision: the LLM does not write code

The first experiment (spike 003) let the LLM write the playable HTML directly: 10 briefs × 4 models. Fully passing all gates: 32B-Instruct 6/10, qwen3:30b 3/10, gemma4 2/10, 8B 0/10 (8 of its outputs were cut off at the token limit). The sample is small and the differences are not statistically separable, but the conclusion is clear: free-form code generation is unreliable. Decision: **modular templates + JSON variation**. The game mechanics are hand-written templates that pass the gates. The LLM only fills a Pydantic-validated config (theme colors, texts, parameters, difficulty keyframes, music/sfx/juice options). Because the output is always a tested template, the risk of a "broken game" drops. The cost: the creative menu is limited (12 mechanics).

Orchestrator model choice (spike 004, 20 briefs × 3 models): gemma4:26b reached 100% valid configs after repair (7 s per brief); 32B 85%; qwen3:30b 5%. First-attempt validity was 0–15%; the error source was almost always CTA/background contrast. So a `check_contrast` tool was added (spike 005: qwen3:30b 5%→80%, gemma 100%→100%, 32B 82%→94% in 2 rounds; the difference is significant only for qwen3). Production also has a deterministic `apply_autofix` (take title/CTA from the brief, fix contrast) and a CTA-color retry when gate G6 fails.

## 4. Game modules (12)

The original 8: Tap & pop, Memory, Catch, Sort (two bins), Runner, Drag & drop, Match-3, Tube sort (magic sort). The newer 4 (plugin system, `ext_modules/`): Pin Rescue (room puzzle with LIFO piles, fire/ice), Parking Jam (top-down cars that move only in their facing direction), Merge Garden (merge-2 with an optimal-move budget found by BFS), Block Blast (drag-and-drop blocks with a piece budget).

In the latest round, games that did not look professional were identified by a screenshot audit and upgraded:
- Match-3: 4-in-a-row = line clear, 5 = color bomb, L/T = 3×3 bomb, swap-to-trigger, chains; ice tiles must all be broken to win.
- Tap & pop: bombs (lives), golden targets (+3), drifting targets.
- Catch: lives system, golden star.
- Runner: coins collected in the air, flying obstacles (a jumping player gets hit), double jump.
- Drag & drop: timer, moving slots, decoy pieces.
- Still queued: polish for Sort and Memory.

**Difficulty is measured by simulation, not guessed:** Pin Rescue targets a random-play win rate ≈22%, Parking Jam ≤8%, Merge uses the optimal move count plus slack, Block Blast a smart-bot placement count plus slack, and Match-3 is checked with two bots (random valid move / ice-aware) that win ≈60% over 8 seeds. These bots are weak; real difficulty for humans has **not** been measured (no human playtesting).

Shared layers: a drawn SVG icon library (77 icons, emoji forbidden, unsupported emoji rejected at config validation), generated music (no preset tracks; a recipe of mode/tempo/groove/progression) and 4 sfx sets, a "juice" layer (tutorial hand, combos, praise, rising pitch), a sad mascot + direct CTA on loss, an EN/TR studio UI, device preview (phone/tablet, portrait/landscape), and artist asset packs (uploaded art/sounds re-skin a template).

## 5. Gates (G1–G17): the "test" part

Deterministic checks in headless Chrome, in portrait and landscape: size, CTA present/inside frame/contrast (G6: 3:1), a single `mraid.open`, no overlay, no store open on the first tap (G10), touch drag + `touch-action` (G15), config↔HTML exact match (G17), and **playability (Gp)**: it measures an idle DOM/pixel change baseline, then taps; the reaction must clearly exceed that baseline (for the runner the player's height counts; for continuously moving games a score change counts as evidence). The gates are validated with 9 deliberately broken fixtures (each fails at the expected gate). Honesty note about the measuring instrument: the G6 threshold was tuned 3 times while looking at results and Gp moved to v2; this is stated in the READMEs.

Tests: about 351 pytest tests (gates, 15 variants × 12 modules, game logic, orchestrator with a fake LLM, studio server, sound, icons). The last full run had 347 passing and 4 failing; the failures were tests clicking moving targets with Playwright, now fixed. One runner timing test was flaky under load and now retries up to 3 times. The full suite is running again after the latest game upgrades.

## 6. The "evaluate" part: VLM judge and measurement

The main scientific claim is **measurement**:
- Spike 002 (140 frozen images): qwen3-vl 32B-Instruct + v2 prompt: defect catch rate 98% / good-accept rate 95%; Gemma v2 97%/72%. Chosen judge: 32B-Instruct.
- Spike 006 (294 frames from real playables with 5 defect types injected via CSS): good-accept 100%, catch rate 77%. Tiny/clipped/missing CTA 100%, low contrast 79%, semi-transparent overlay 7% (overlay is caught in code by G8 anyway). Conclusion: geometry/contrast/overlay stay **in code**; the judge only looks at semantic questions.
- Golden set (007): 60 samples, 5 semantic questions, a labeling tool is ready. **The labels currently belong to Claude (author bias)**; Arda's own labeling and a 7-day test-retest (12 Nov) are **not done yet**. So judge–human agreement (kappa) and a hold-out comparison are **missing**; this is the weakest point.
- Experiment 008 (automated playtest agent): hypothesis H3 rejected (it found 50% of easy defects) and its claims were noisy. Recommendation: 8B model + tool findings only, starting with a "screen/score did not change" detector. No integration decision has been made.

## 7. Human review and revision

`review/server.py` (port 8767): menu (Generate / Runs / Assets), a loading screen, and a review screen. The decision log (`decisions.jsonl`) also records the judge warnings that were on screen, so how right the judge was can be measured afterwards. Revision: "Revise" + a free-text request → the LLM changes only the config (references to another variant such as "use the sound from v01" are supported) → if it passes the gates it becomes a new variant (with parent, round, diff); requests for new games or art are logged as "unsupported". Chains are limited to 3 rounds. Run deletion (to a trash folder) and JSON/CSV export exist.

## 8. Technology

Python 3.12, Pydantic (schema + validation), LangGraph (orchestrator), Ollama (gemma4:26b orchestrator, qwen3-vl:32b-instruct judge), Playwright + Chrome, plain JS/CSS templates (zero dependencies, offline), a home-grown http.server-based studio. Runs on an M5 Pro with 48 GB. Repo: private GitHub repository (Phaldors/playable-ad-studio).

## 9. Known gaps and risks (honest list)

1. **Judge–human agreement is not measured**: golden-set labels are author-biased, no kappa, no hold-out.
2. **No human playtesting**: difficulty and "fun" are measured only with bots; there are of course no real user metrics (CTR, retention).
3. **No real ad data** (deliberate: only CC0/self-made data, Meta terms); it must be labelled a "synthetic benchmark". Its usefulness to real studios is uncertain.
4. **Limited LLM creativity**: it only writes configs; a new mechanic needs a hand-written template (a plugin system exists, but the LLM does not generate modules).
5. **The newer config fields (music, sfx, juice, ice, bombs…) were not tried with a real LLM in every module**; the rules were only added to the prompt and some modules were generated with real gemma.
6. **The playtest agent is not integrated** (the decision after experiment 008 is pending).
7. **Asset generation (style LoRA / diffusion) is deferred (M5)**: the "image/video generation" gap from the job postings is not closed; current visuals are hand-drawn SVG plus uploaded packs.
8. **M6 is missing**: the README is temporary, there is no demo video and no write-up.
9. Some gate thresholds were tuned after seeing results (documented), so the gates themselves are an instrument that needs validation.
10. The tests are heavy (~80 min) and sensitive to timing/Playwright.

## 10. What I want from the review (questions)

- Architecture: is "the LLM only writes the config" the right trade-off, or does the judge/agent side need a more ambitious LLM role?
- Measurement design: are the golden set + kappa + hold-out plan sufficient and defensible? What is the cheapest way to reduce author bias?
- Portfolio impact: how would a game studio hiring an AI Engineer (performance marketing / creative) read this? What would they find missing?
- Priority: if I spend 1–2 weeks, what adds the most value (human labeling + kappa, playtest-agent integration, asset generation with LoRA, demo/write-up)?
- Honesty: which claim of mine looks overstated, and which number could be misleading?
