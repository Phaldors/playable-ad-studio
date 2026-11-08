# Don't let the LLM write the game: building and measuring a local playable-ad pipeline

*Yusuf Arda Kuş. A working prototype built over about four intensive days (3 to 6 November 2026) together with an AI coding assistant; the assistant wrote most of the code and ran most experiments, I chose the project, set the quality bar, labelled the evaluation data and reviewed every result. Everything runs locally; no API keys.*

## The problem

A *playable ad* is a tiny game inside a mobile-game ad: the player plays for a few seconds and taps "Install". It is a single HTML file (at most 5 MB), it must work offline, and it talks to the ad network through the MRAID interface. Studios produce many variants of these, and every variant has to be checked: is the call-to-action (CTA) visible and readable, does the first tap avoid opening the store, does the game react to touch at all, does it work in portrait and landscape?

I wanted to see how far a fully local system (Ollama, no cloud API) can go on the whole loop: **brief in, variants out, tested in a real browser, judged, then approved or revised by a human.** The interesting part turned out to be the measurement, not the generation.

## Decision 1: the LLM must not write the game

My first experiment let models write the whole playable HTML for 10 briefs (one generation per brief per model), then ran my gates on the result.

| Model | HTML produced | Passes every gate (G6 "clear defect") | Passes every gate (G6 strict 3:1) |
| --- | --- | --- | --- |
| qwen3-vl 32B-Instruct | 9/10 | **6/10** | 2/10 |
| qwen3:30b-a3b | 10/10 | 3/10 | 0/10 |
| gemma4:26b | 10/10 | 2/10 | 2/10 |
| qwen3-vl 8B-Instruct | 2/10 (cut off at the token limit) | 0/10 | 0/10 |

The sample is tiny and the confidence intervals are wide (the 6/10 has a 95% interval of 31 to 83%), so I do not claim a ranking. But the conclusion does not need one: even the best model failed the gates most of the time, mostly on things a human would call basic (CTA contrast, a playable that does not react to touch, the CTA not calling `mraid.open`).

So the architecture became **hand-written, gate-tested game templates plus a validated JSON config.** The LLM never writes game code. It fills a config (theme colours, texts, difficulty parameters, music options) that a Pydantic schema validates. The output is always a tested template, so "broken game" stops being a failure mode. The price is a limited menu: 15 mechanics, each written by hand.

## Decision 2: repair loops and deterministic fixes beat prompting

Even filling a config is not trivial. With one attempt, gemma4:26b produced a valid config for only 1 of 20 briefs (5%). The schema's error messages (written in plain English on purpose) are fed back to the model, and after at most two repairs it reached 20/20 (95% interval 84 to 100%), at about 7 seconds per brief. The larger 32B model reached 17/20 and qwen3:30b 1/20. n=20 and a single run, so the gap between gemma and 32B is not conclusive.

Almost all first-attempt failures were the same thing: CTA/background contrast. I added a contrast tool the model can call. It helped one model a lot (qwen3:30b, 5% to 80%) and made no significant difference to the other two; on one-round repairs it even looked slightly worse for them (not significant, cause not measured). So I also added deterministic fixes in code (take title and CTA text from the brief, adjust colours for contrast, retry other CTA colours if gate G6 fails). Lesson: when a model keeps making the same mechanical mistake, fix it in code rather than in the prompt.

The orchestration is a small LangGraph graph: pick module, draft, validate/repair, render and check, derive variants. To be honest, a plain loop could do the same; I used LangGraph because the states and transitions are then explicit and readable.

## Gates in a real browser

Seventeen gates run in headless Chrome, in portrait and landscape: file size, single file with no external requests, `mraid.open` on the CTA, clean load, CTA in the first frame, contrast, CTA size, not covered by another element, orientation, no store opening on the first tap, timer after the first interaction, silence before the first interaction, WebGL fallback, load time, touch drag, exactly one `mraid.open`, and config validity. A playability gate measures how much the screen changes when idle and requires a clearly larger reaction to taps.

What I want to be straightforward about, because an external code review pointed it out and it was right:

- **15 of the 17 gates are fully automated.** G11 (timer starts after the first interaction) is manual, and G13 only applies to WebGL games (mine do not use WebGL, so it passes vacuously).
- **G12 was weak.** It only looked at HTML audio/video elements, while the games use the Web Audio API. It now counts Web Audio sources started before the first touch.
- **The stricter G12 found a real bug straight away:** one game started its music before any touch, because a shared effects layer called `Sound.play`. Fixed by making all sound silent until a real user gesture.
- **MRAID is tested against a stub I wrote**, not against a real ad network SDK, and the store link in the SDK block is a placeholder. So the honest claim is "MRAID-shaped and offline, validated against a stub", not "production ready".
- The gates are validated with 10 deliberately broken fixtures (none exists for G11 and G13). Two thresholds (G6 contrast and the playability gate) were tuned after I had seen pilot results. I documented that instead of hiding it.

Two other bugs the gates and the demo run surfaced are instructive. A new visual style gave the CTA a white border; the contrast gate sampled the border as the button's fill and measured white on white. And when a human asked for "warmer colours" in a revision, the new orange theme broke CTA contrast and the revision gave up, because only the orchestrator (not the revision path) knew how to retry CTA colours. Both are fixed and covered by tests.

## Measuring the vision-language judge

A VLM looks at screenshots and answers questions. I used it as a *warning generator*, never as a decider, and measured how far it can be trusted.

1. **Synthetic frames (140 frozen images, 100 defective).** qwen3-vl 32B-Instruct with a tuned prompt caught 98% of defects and accepted 95% of good images. This was an easy, synthetic set, so I treat it as a sanity check and not as the headline.
2. **Real playable frames (294 frames, five defect types injected with CSS).** Good frames were accepted 100% of the time, but only **77% of defects were caught** (95% interval 71 to 82%). Tiny, clipped or missing CTAs were caught every time; low contrast 79%; a semi-transparent overlay only 7%. Conclusion: geometry, contrast and overlay detection stay in code, where they are deterministic; the judge is asked only semantic questions.
3. **Semantic questions with human labels.** I built a golden set of 60 ads (20 natural configs, 40 deliberately corrupted: tone swaps, hook/mechanic mismatches, forbidden words, palette swaps) and labelled it myself with a purpose-built tool. On the frozen run (42 labelled items), the judge could not replace me: agreement 57 to 74% on four of the five questions with kappa near zero (0.04, -0.01 and 0.21 where defined), and it was over-strict. The brand question showed perfect agreement, but a plain keyword rule scores the same, so the judge adds nothing there.
4. **But as a flagger for "the hook does not match the game", it is useful.** With input from a bot play-through (first frame plus three gameplay frames) and a prompt chosen on the dev set, the pre-registered hold-out on 18 never-seen items gave 5 of 6 problem ads flagged (83%) and 1 false alarm in 12 clean ones, binary kappa 0.75. The criteria were frozen before looking. The sample is tiny (6 problem items), the confidence intervals are wide, and I tried three prompts on the same 42 dev items, so the honest reading is "consistent with a useful flagger", not "proven".
5. **My own labels are noisy.** A blind re-labelling audit showed about 9% of answers changing on random controls (the verdict question 33%), and 12 of 13 rule-flagged contradictions were my errors. Correcting them moved judge-human agreement on one question from 69% to 79%.

Remaining weaknesses of this measurement: a single labeller (me, and I knew corrupted items existed), small n, no second labeller (so no inter-annotator agreement), and the planned 7-day test-retest is still pending.

I also tried an automated playtest agent (an LLM that plays the game through tools). One hypothesis was rejected: it caught only 2 of 4 easy defects, and it missed "the screen never changes". It is not integrated.

## Human review and revision

The review UI shows every variant with its gate results and the judge's warnings and records the decision together with what was on screen, so the judge's accuracy can be measured later. A revision request in plain words ("make it a warm sunset orange and remove the circles in the background") goes back to the LLM, which may change only the config; the result must pass the same gates again and becomes a new variant with its parent, request and diff recorded. In the demo run that request turned a pink theme (`#fdf0f6`) into orange (`#ff9e5e`) and switched the background decoration to minimal, and the new variant passed all gates.

## Difficulty is simulated, not guessed (and that is also a limit)

The newer game templates set their difficulty by simulation: random-play win rate, solver optimum, bot placements. I never tested difficulty with humans, and the bots are weak, so "balanced for people" is unproven.

## How long do the games take?

I estimated the duration of the 15 example games with a simple model (actions × time per action + the game's forced waits): 9 of them exceed 10 s even for a fast player. On three games a real bot matched the model within about 10%, which checks the forced waits, not human speed. The 10 s line comes from a second-hand industry observation I could not verify, so I published the numbers (`docs/DURATION.md`) and did not shorten the games: doing so would change difficulty and the simulation-based evidence. Timing real players is the missing measurement.

## What I would do next

1. A second human labeller and the test-retest, to turn the judge evaluation into something defensible.
2. Human playtests, even five people, to calibrate difficulty.
3. Run the MRAID checks against a real ad network's test harness and replace the placeholder store link.
4. Automate G11, and give G13 a real WebGL fixture.
5. Test speed: the suite now runs in parallel with pytest-xdist (about 440 tests in 17 min 42 s with 12 workers, one measurement; it took about 80 minutes sequentially). The first full run after I added a decorative background shift on tap caught a real regression: the shift made the "playable" gate think a dead game reacted, so I removed the effect.

## How the work was done

The project was built with an AI coding assistant. I picked the theme by reading the AI Engineer postings of Turkish mobile-game studios, decided the quality bar by opening and playing every game, rejected or redirected many outputs (unclear arrows, invisible ice, mismatched visual styles), and made the scope and ethics calls: only my own and CC0 material, and no training on any company's art. The code and the experiments are in the repository; the judgement about which results to trust, and how much, is the part I want to be accountable for. I am working through the code with the assistant so that I can explain every part of it myself.
