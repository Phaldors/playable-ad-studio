# 011: does the orchestrator still work when the ad is in Turkish, Spanish or German?

**Question.** With `brief.language` set, does gemma4:26b still produce a valid config (first try, or after ≤ 2 repairs), and are the player-facing texts (hook, win) really in the target language?

**Set-up (written before running).** The 20 briefs of experiment 004 × 4 languages (en, tr, es, de) = 80 runs, production code path (`studio.orchestrator.run` with the real `OllamaLLM`), one run per cell, temperature/seed as in production. No browser gates (a stub checker accepts every render), because gates are language-independent and the question is about the LLM. For non-English runs the brief's CTA is the first translated CTA of `studio/variants.I18N` (a real localised brief would carry its own CTA).

**Metrics, fixed in advance:** (1) valid on the first attempt, (2) valid after ≤ 2 repairs, (3) mean attempts, (4) seconds per brief, (5) language check of hook + win, (6) module agrees with experiment 004's gold label.

**Language check (deterministic, deliberately crude).** Counts stop-words of each language in hook + win; text is *in* the target language if that language has the most hits, *undetermined* if no language has a hit (short hooks), *other* otherwise. No second model. Undetermined is reported separately and not counted as correct.

**Limits to keep in mind.** One run per cell; n = 20 per language, so 95% intervals are wide (~±20 points); one model; the language check is a heuristic and I read a sample by hand (see Results); the generated sentences were not reviewed by native speakers.

Files: `run.py` (resumable, writes `out/results.json`), `analyze.py` (writes the tables below into `results.md`).

## Results (80 runs, gemma4:26b; full tables in `results.md`)

| language | valid first try | valid ≤ 2 repairs | mean attempts | hook+win in target language |
| --- | --- | --- | --- | --- |
| en | 11/20 (55%) | 20/20 | 1.60 | 19/20 by the heuristic |
| tr | 13/20 (65%) | 19/20 | 1.40 | 17/19 by the heuristic, 19/19 after I read the 2 undetermined |
| es | 13/20 (65%) | 20/20 | 1.40 | 17/20 by the heuristic, 20/20 after I read the 3 flagged |
| de | 15/20 (75%) | 19/20 | 1.30 | 19/19 |

**What I conclude, and what I do not.**
- **No sign that a non-English language breaks the orchestrator.** First-try validity is 55–75% in all four languages and the intervals overlap heavily (e.g. en 34–74%, de 53–89%), so I cannot say any language is better or worse; with n = 20 per cell only a large difference would show.
- **The two failed runs (o13 in tr and de) are not about language.** Both are the same Runner brief: the model picked an emoji outside the drawn icon set and an obstacle gap below jump time + 200 ms. The English run of that brief also needed 3 attempts and only just passed. The most common first rejections overall are the same kind of rule violations (obstacle gap 10×, music value 5×, emoji outside the icon set ~13×), independent of language.
- **Language check.** The stop-word heuristic called 5 non-English texts undetermined or "other". I read all 5: they are in the target language (the heuristic miscounts short sentences, e.g. Spanish "a" is also an English stop-word). I did not read the other texts, which passed the heuristic. Reading them was my judgement as a non-native reader; no native speaker checked the quality of the sentences. The samples above look natural, which is not the same as verified.
- **Timing is not clean.** I ran other jobs (tests) on the same machine during the experiment, so seconds per brief (9–11) are an upper-ish figure, not a benchmark.
- **Gates were not exercised** (stub checker), as planned: they do not depend on the language, except text overflow (G18, informational), which is tested separately.

Reproduce: `python experiments/011-multilingual-orchestrator/run.py` (about 15 min with Ollama and gemma4:26b), then `python analyze.py`.

## Model comparison (English briefs; `compare.py` → `compare.md`)

Same production code path, prompts, schema-constrained output and seed; one run per brief and model. gemma4:26b ran all 20 briefs, qwen3:30b-a3b all 20, gpt-oss:20b only the first 9 (a reasoning model, 2–5 minutes per brief).

| model | n | valid first try | valid ≤ 2 repairs | seconds per brief (median) |
| --- | --- | --- | --- | --- |
| gemma4:26b | 20 | 11/20 | **20/20** (84–100%) | 9 |
| qwen3:30b-a3b | 20 | 8/20 | 14/20 (48–85%) | 11 |
| gpt-oss:20b, production cap (3000 tokens) | 9 | 1/9 | 5/9 | 126 |
| gpt-oss:20b, cap raised to 12000 tokens | 9 | 2/9 | 7/9 (45–94%) | 156 |

**What this supports.** gemma4:26b is the best of the three *for this loop* on these briefs: it reached a valid config after at most two repairs on every brief and is far faster than the reasoning model. The gap to qwen3 (20/20 vs 14/20) points the same way, but the two intervals touch (84% vs 85%), so I call it suggestive, not proven.

**The gpt-oss result needs its explanation.** With the production token cap, gpt-oss usually returned *nothing*: I checked one draft directly and it stopped at the 3000-token cap with empty content because its hidden reasoning used the budget (gemma finished the same draft in 594 tokens). That is a mismatch between the model and my harness, not evidence about its ability. Raising the cap to 12,000 tokens (`STUDIO_DRAFT_TOKENS`, a new override) helped (7/9 valid after repairs) but at 15–20× the time of gemma, which makes it impractical for an interactive local loop on this machine. I did not tune its prompts or try other reasoning-effort settings, so "gpt-oss cannot do this" would be an overclaim.

**Limits.** n = 9–20 per model, single runs, one language, one machine. Seconds per brief are not clean: other jobs (tests, the gallery build) ran on the machine during the gpt-oss and qwen3 runs. qwen3:30b-a3b is a *thinking* checkpoint (its GGUF metadata says finetune "Thinking"), not a hybrid model, so "think off" may not behave as for other models; it ran with `think` disabled where the server accepts it.
