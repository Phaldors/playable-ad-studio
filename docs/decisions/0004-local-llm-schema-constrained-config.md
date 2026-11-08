# 0004: Local LLM, schema-constrained config, repair loop and deterministic fixes

**Status:** accepted (3-6 Nov 2026). **Evidence:** `experiments/004-orchestrator/`, `experiments/011-multilingual-orchestrator/`.

**Decision.** Models run locally through Ollama (no cloud API). The orchestrator asks for a config that matches a JSON schema, validates it with Pydantic, feeds plain-English errors back for at most two repairs, and fixes mechanical mistakes in code (contrast, title and CTA text, font letters) instead of in the prompt.

**Why.** With one attempt gemma4:26b produced a valid config for 1 of 20 briefs; after at most two repairs 20 of 20 (about 7 s per brief). In the later model comparison (experiment 011) gemma4:26b reached 20/20 after repairs, qwen3:30b-a3b 14/20, and gpt-oss:20b 7/9 at 15-20x the time (its failures with the production token cap were a harness mismatch, not a verdict on its ability).

**Consequences.** No API cost, data stays local. Speed and model strength are limited by the machine. A plain loop could do the same as the LangGraph graph; LangGraph is used for explicit states and transitions.
