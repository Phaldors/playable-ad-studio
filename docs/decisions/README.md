# Architecture decision records

Short records of the decisions that shape the project: what was decided, why, what it costs, and where the evidence is. They are written from the repository's own experiments and tests; a record says so when the evidence is thin.

| # | Decision |
| --- | --- |
| [0001](0001-llm-does-not-write-game-code.md) | The LLM never writes game code |
| [0002](0002-gates-in-code-vlm-only-flags.md) | Quality gates live in code; the VLM judge only flags |
| [0003](0003-gates-run-in-real-chrome.md) | Gates run in real Chrome, in two orientations (plus informational checks) |
| [0004](0004-local-llm-schema-constrained-config.md) | Local LLM, schema-constrained config, repair loop and deterministic fixes |
| [0005](0005-single-axis-ab-rule.md) | A/B packages change exactly one axis per file |
| [0006](0006-effects-must-not-blind-gates.md) | Visual effects must not blind the playability gate |
| [0007](0007-no-mixed-languages.md) | Never mix languages: no translation, no change |
| [0008](0008-virtual-clock-for-viewability.md) | A virtual clock pauses the whole game when the ad is not viewable |
