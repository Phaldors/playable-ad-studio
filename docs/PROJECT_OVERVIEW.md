# Playable Ad Studio: complete project brief (state as of 2026-11-06), written for an external reviewer

Purpose of this document: give a reviewer who has never seen the project everything needed to critique it honestly: what it is, how it was built, what was measured, what is weak, and what decisions are open. Numbers come from the experiment READMEs in the repo. Where something is a judgement or an estimate, it says so.

## 1. Context

**Who:** Yusuf Arda Kuş, a new-graduate electrical-electronics engineer in Turkey aiming for AI Engineer roles (mobile game studios were the reference; adjacent roles such as edge AI, industrial AI, test/eval engineering are also considered). Other portfolio projects: CitePilot (RAG, deployed), Support Triage Agent (LangGraph), DocuGuard, AI Ops Assistant, Predictive Maintenance API.

**How it was built:** Arda chose the project, set the quality bar, reviewed outputs by opening and playing the games, rejected or redirected many results (e.g. "the arrows are unclear", "the ice is invisible", "this does not match the tiles"), and made scope and ethics decisions (e.g. refusing to train on a real company's art). Timeline: flagship chosen on 2026-11-03, state described here is 2026-11-06 (about four intensive days).

**Honest self-assessment of the current state:** a strong junior portfolio in scope and engineering discipline, not exceptional; the weakest points are the small, single-labeler measurement base (one human labeler, n=42 labelled items, test-retest still pending) and no human playtesting.

## 2. The product

A **playable ad** is a mini game inside a mobile game ad: the player plays a few seconds, then taps "Install" (single HTML file, ≤5 MB, MRAID 2.0/3.0 compatible, offline).

The studio takes a brand brief (JSON: game name, genre, audience, tone, preferred mechanic, forbidden phrases, colour rules) and produces playable variants. It **plays them in a real headless Chrome**, runs deterministic gates, produces VLM-judge warnings for semantic questions (does the hook match the game), and puts everything in a **human review UI** (accept / revise / reject). A revise request goes back into a generation loop. Everything runs locally (Ollama), no API keys, no cost.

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

## 3. Core architecture decision: the LLM does not write game code

First experiment (spike 003): the LLM writes the whole playable. 10 briefs × 4 models; fully passing all gates (with the project's G6 "clear defect" contrast threshold): 32B-Instruct 6/10, qwen3:30b 3/10, gemma4 2/10, 8B 0/10; under a strict 3:1 contrast rule the best model drops to 2/10. Small sample, no statistical separation, but the conclusion is clear. Decision: **hand-written, gate-tested templates + JSON variation**. The LLM fills a Pydantic-validated config (theme, texts, difficulty parameters, music/sfx/juice options). Cost: the creative menu is limited.

Orchestrator model (spike 004, 20 briefs × 3 models): gemma4:26b reaches 100% valid configs after repair; first attempt only 0–15% (error source: CTA contrast). A `check_contrast` tool and deterministic auto-fix (`apply_autofix`, CTA colour retry on gate G6 failure) were added. The graph: pick_module → draft → (validate; repair up to 2×) → render_check → variants. A plain while-loop could implement it; LangGraph was chosen for explicit states/transitions and readability, not necessity.

## 4. Game modules (12) and what changed recently

Original 8: Tap & pop, Memory, Catch, Sort (two bins), Runner, Drag & drop, Match-3, Tube sort. Newer 4 (plugin system): Pin Rescue, Parking Jam (top-down cars), Merge Garden, Block Blast. Difficulty of the newer ones is checked by simulation (random-play win rate, solver optimum, bot placement) — humans have **not** been tested; the bots are weak.

A screenshot audit identified games that did not look professional; these were upgraded in the last days (all optional config params, old configs unchanged):
- **Match-3:** 4-in-a-row = line clear, 5 = colour bomb, L/T = 3×3 bomb, swap-to-trigger, chains; ice tiles must all be broken to win (visible frosted overlay).
- **Tap & pop:** bombs (cost lives), golden targets (+3), drifting targets.
- **Catch:** lives, golden stars. **Runner:** air coins, flying obstacles (a jumping player is hit), double jump.
- **Drag & drop:** timer, moving slots, decoy pieces. **Memory:** move limit, initial peek. **Sort:** lives, timer. **Tube sort:** a cap drops on a completed tube.
All have behaviour tests; the Gp playability gate was extended (a score change counts as a reaction for continuously moving games).

## 4b. Visual system (this session)

- **Three styles:** `polished`, `chunky`, and new `jelly` (one bright saturated palette derived from the theme's background hue, so brand colour still matters: sky-blue panels, thick white frames, dark outlines, cream tiles). All 12 games render and pass all gates in jelly. A real bug found on the way: the jelly CTA's white border made gate G6 measure "white fill on white surround" (contrast 1.1); fixed by moving the rim outside the sampled area.
- **Asset packs:** artists' sprites/sounds replace built-in symbols automatically (roles: tile, item, hazard, obstacle, character with moods, background, logo). Painted SVG "jelly" tile sets were generated procedurally (own shapes, no AI): shield/crown/star/hexagon/heart/cube/gem/drop/orb, and a gem-cut set (round, square, pear, heart, hexagon, diamond) used for the demo game "Gleamberry Match" (invented brand name).
- **Style LoRA experiment (009):** FLUX.2-klein-base-4B + mflux on an M5 Pro. LoRA 1 trained on 20 of our own drawn sprites (600 steps ≈ 55 min); LoRA 2 trained on 40 renders from our own Three.js scenes (3D clay look). Held-out comparison (4 subjects, 1 seed, by eye): without a LoRA the subjects come out in inconsistent looks; with it consistent. A quality gate (background keying from the border, subject size, single component, no cast shadows) passed roughly 45% of ~50 generations; the gate thresholds were tuned after seeing results. A 22-sprite "Jelly 3D" pack ran through 7 games (gates pass, ~370 KB per game). Verdict by Arda and by me: the LoRA sprites look clearly weaker than the painted SVG tiles, so LoRA is an experiment, **not part of the main look and removed from the demo video**. Decision recorded: no training on any company's art (e.g. Royal Match): copyright/trademark risk and against the project's own CC0/self-made-data principle.
- **Studio UI restyle (in progress):** the Create form, loading screen, review screen and revise box get the jelly look (prototype validated by injection; to be applied once the full test run finishes). Remaining UI screens are intentionally left for later.


## 4c. Visual system v2 (2026-11-09)

- **Mascots:** procedural Three.js models rendered to WebP sprites (`scripts/mascots3d/render.py`, three looks, `studio/mascots.py` embeds only the chosen one). Own code, no AI model, no third-party art.
- **Scenes:** `studio/modules/scenes.js` paints seven layered SVG scenes (day/night from the theme). Fixed palettes broke gate G6 (button vs. painted ground) on 19 of 45 configurations; a soft plate behind the CTA fixed it (0 of 45).
- **Icons:** `studio/icons.py` draws 78 icons; `Builder._vol` gives every outlined shape painted depth. Honest limit: prototype quality, not artist-grade.
- **Styles:** polished = "royal" (gold frames), jelly (sky blue, white frames), chunky (thick dark outlines). Choices are taste, not user-tested.
- **Real bug found on the way:** Match-3 pack tiles carried the sprite-strip class and could not be tapped; the playability gate caught it, a regression test now covers it.

## 5. Gates G1–G17 and tests

Checks run in headless Chrome (portrait and landscape): G1 file size, G2 single file (no external requests), G3 CTA `mraid.open`, G4 loads cleanly, G5 CTA in first frame, G6 contrast, G7 CTA size, G8 not covered, G9 orientation, G10 first tap does not open the store, G11 timer starts after interaction, G12 silent until first interaction, G13 WebGL fallback, G14 load time, G15 touch drag, G16 exactly one `mraid.open`, G17 config valid/matches HTML. Playability (Gp): idle DOM/pixel baseline vs reaction to taps.

**Honest status of the 17 gates (corrected after an external code review on 2026-11-06):** 15 are fully automated. **G11 (timer starts after first interaction) is manual / not automated** (stated in `studio/gates.py`). **G13 only applies when WebGL is used; our games do not use WebGL, so it passes vacuously.** **G12 was weak** (it only checked HTML `<audio>/<video>` elements, while the games use the Web Audio API); it now counts Web Audio sources started before the first touch. The stricter G12 immediately found a real bug (Merge Garden started music before any touch, because the shared effects layer called `Sound.play`); fixed by making `Sound.play` a no-op until a real user gesture. The gates are validated with 10 deliberately broken fixtures (one added for G12; none exists for G11/G13). Thresholds for G6 and Gp were tuned after seeing pilot results (documented).

**What is NOT validated:** MRAID behaviour is tested against a stub I wrote, not against a real ad network's SDK; the store link in `studio/sdk.py` is a placeholder (`https://example.com/store`). So "MRAID-shaped and offline, validated against a stub", not "production-ready for an ad network".

Tests: about 380 pytest tests (gates, 15 variants × 12 modules, game logic, orchestrator with a fake LLM, studio server, sound, icons, jelly style). Last completed full run: 374 passed, 3 failed — the 3 failures were sound tests broken by the same-day sound change (gesture rule) and a Memory example change (initial peek), fixed afterwards; a fresh full run is in progress. The full suite takes ~80 minutes (not parallelised; backlog).

## 6. Measurement (the intended main contribution)

- Spike 002 (140 frozen images): 32B-Instruct judge catch rate 98%, good-accept 95% (easy, synthetic set; **not** the headline number).
- Spike 006 (294 real frames, 5 CSS-injected defect types): good-accept 100%, catch 77% (tiny/clipped/missing CTA 100%, low contrast 79%, overlay 7% — overlay is caught in code by G8). Conclusion: geometry/contrast/overlay stay in code; the judge only asks semantic questions.
- **Golden set (007), labelled by a human (Arda himself):** 60 items (20 natural configs from spike 004, 40 deliberately corrupted: tone swap, hook mismatch, brand violation, palette swap), 5 semantic questions, labelled with a purpose-built tool; 42 complete labels in the frozen run. Frozen judge run (qwen3-vl:32b-instruct) vs the human: hook_clear 69% agreement (human said "yes" 42/42, so kappa undefined), tone_fit 74% (kappa 0.04), mechanic_fit 74% (kappa -0.01), verdict 57% (kappa 0.21), brand_ok 100% (kappa 1.00, but a plain keyword rule also gets 8/8). Conclusion recorded in the repo: on these semantic questions the judge cannot replace the human; it is over-strict.
- **Hook-vs-game match (second/third experiments, same 42 items):** as a *flagger* for "the hook does not match the game", single first frame: caught 10/11 problem items but ~50% precision; multi-frame input (first frame + 3 frames from a bot play-through) with one prompt sentence added: caught only 5/11; an ablation without that sentence restored 9/11 with 3/31 false flags (binary kappa 0.70). Three prompts were tried on the same 42 items (overfitting risk, stated).
- **Pre-registered hold-out (18 never-seen items, criteria frozen in `FREEZE.json` beforehand):** catch rate >= 70% -> 5/6 (83%, CI 44-97%); false flags <= 25% -> 1/12 (8%, CI 1-35%); binary kappa >= 0.40 -> 0.75. All criteria met at the point estimate only; the sample is tiny (6 problem items), so the honest reading is "consistent", not "proven".
- **Blind relabel audit (23 items):** labelling noise on 9 random controls was 9% of answers (hook_clear 0/9, tone_fit 2/9, verdict 3/9 changed). 12 of 13 items flagged by rule-based contradictions were real human labelling errors (hook_clear had first been read as "legibility"); correcting them raised judge-human agreement on hook_clear from 69% to 79% (kappa 0.00 -> 0.50). Original files were left untouched.
- **Remaining weaknesses of this measurement:** a single labeler (the project owner, not blind to the existence of corrupted items and, for the hold-out, aware of results), n=42 (+18), most hook labels given in under 4 seconds without playing, no second labeler (so no inter-annotator agreement), and the 7-day **test-retest (phase 2, planned 12 Nov) is still pending**.
- Experiment 008 (automated playtest agent): hypothesis H3 rejected (finds ~50% of easy defects), noisy. Not integrated.

## 7. Human review and revision

Studio server (`review/server.py`): Create / Runs / Assets and a review screen. Decisions are logged with the judge warnings that were on screen (so judge accuracy can be measured later). Revision: free-text request → the LLM changes only the config (references like "use the sound from v01" supported) → gates → new variant (with parent, round, diff); requests for new games/art are logged as unsupported; chains limited to 3 rounds.

## 8. Demo video (in preparation)

Silent, English captions, 1280×720, two cuts (long ~3:40, short ~75 s). Real recordings of the studio via Playwright; waiting phases sped up and labelled (e.g. "14×"). Contains: designed title/idea/pipeline/gates/12-games/measurement/limits/outro cards in the jelly look, live generation of the demo game, play-through, gate results, a live revision with a before/after split ("make it a warm sunset orange and remove the circles in the background"), six trend-aligned games (Match-3, Pin Rescue, Parking Jam, Merge Garden, Block Blast, Tube sort), the three styles, a 12-game montage. Background music is generated by the game engine itself (a calm and an energetic track, harmonically compatible, crossfaded). The measurement card shows 77% as the headline and flags 98% as an easy-set number. The author's name appears on cards and as a small corner signature.

## 9. Known gaps and risks (honest list)

1. **The measurement base is small and single-labeler:** judge-vs-human agreement *is* measured (one human labeler, n=42 + an 18-item pre-registered hold-out, blind audit), but there is no second human labeler (no inter-annotator agreement), samples are tiny with wide confidence intervals, and the test-retest is still pending.
2. **No human playtests, no real ad metrics**; difficulty only by weak bots/solvers.
3. **No real ad data** (deliberate), so all benchmarks are synthetic.
4. **LLM creativity is limited to configs**; new mechanics need hand-written templates. New config fields were not all tried with the real LLM in every module.
5. **Gate coverage is not complete:** G11 is manual, G13 is vacuous for our games, MRAID is only tested against a stub, and the store URL is a placeholder.
6. **Core ML depth is thin:** the LoRA work is tool use on a small dataset; no model training from scratch, no ML theory visible.
8. **Scope creep / polish time:** a large share of recent hours went to visual polish rather than evaluation work.
9. **Playtest agent not integrated**; M6 (README, written article) incomplete; the README is temporary.
10. Gate thresholds were tuned after seeing results (documented) — the gates are an instrument that itself needs validation.
11. Test suite is slow (~80 min) and timing-sensitive.

## 10. Feedback already received and how it was handled

A previous external review (Gemini) said: the "LLM only writes config" choice is right; it also called the golden-set author bias the main weakness (fix with 2–3 human labelers and Fleiss' kappa) — note that review was based on my earlier, wrong description saying the labels came from the AI; they are in fact human labels from the project owner, so the real gap is a *second* labeler, not "no human labels"; priorities should be demo video, human labelling, then a mini metrics layer; and 98% should not be a headline. I agreed with most of it; I disagreed with showing "simulated performance analytics" (fabricated-looking CTR/IPM numbers would break the project's honesty principle) and with its "top 1%" language, which is unfalsifiable flattery.

## 11. What I want from you (GPT)

1. **Positioning:** how would a hiring manager for an AI Engineer role (game studio, or an EE-adjacent role such as edge/industrial AI) read this project? What would they probe first?
2. **Measurement:** given one human labeler, a 42-item dev set, an 18-item pre-registered hold-out and a blind noise audit, how defensible is the claim "the judge is a useful flagger, not a decider"? Is adding 1–2 more human labelers (inter-annotator agreement) plus the planned test-retest the cheapest next evidence, or is there something better?
3. **Priorities for the next 1–2 weeks:** finish human labelling, publish the written article, apply to roles, or build something with more ML depth? Rank them.
4. **Overstatement check:** which claims or numbers here could mislead a reader, and what would you rewrite?
5. **Career angle:** given an EE background, which adjacent AI roles would you target in parallel, and what should the portfolio emphasise for each?
