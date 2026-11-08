# Security notes

**Scope and honesty.** Playable Ad Studio is a *local, single-user tool*: the studio server listens on `127.0.0.1` only, has no accounts, and everything (LLMs included) runs on your machine. This document records a **self-review** I did on 2026-11-08 (not an independent audit, no penetration test, no dependency vulnerability scan). To report a problem, open a private issue or contact the author.

## Threat model

- **In scope:** a web page open in the same browser trying to talk to the local studio server (CSRF, DNS rebinding); a generated or uploaded playable trying to reach the studio's origin; malformed or hostile input to the studio API (brief fields, uploads, brand kits, job options).
- **Out of scope:** other local users or processes on the same machine (the server has no authentication), a compromised Python environment, ad-network SDK behaviour, real-device browser quirks.

## Findings and fixes (2026-11-08)

| # | Finding | Risk | Fix | Test |
| --- | --- | --- | --- | --- |
| 1 | No `Host`/`Origin` check on the studio server: any web page could send simple cross-site POSTs (e.g. start a local LLM job, create or delete asset packs) or use DNS rebinding | Medium (local tool, but the browser is the bridge) | `_guard()`: `Host` must be `127.0.0.1:<port>` or `localhost:<port>`; a present `Origin` must be the same origin; non-GET requests with `Sec-Fetch-Site: cross-site` are refused | `tests/test_server_security.py` (fails if the guard is removed) |
| 2 | Preview iframes used `sandbox="allow-scripts allow-same-origin"`, which lets framed content remove its own sandbox and act as the studio origin | Medium (playable HTML is generated from templates and re-encoded assets, but defence in depth matters) | Iframes use `sandbox="allow-scripts"`; playable routes also send `Content-Security-Policy: sandbox allow-scripts`; the UI loads previews with `fetch` + `srcdoc` (an iframe `src` with that header rendered blank) | same file; verified in a real browser |
| 3 | `Brief.brand_theme` was a free-form dict | Low | Validated as a complete theme of `#rrggbb` colours; unknown keys dropped | `tests/test_brandkit_lang.py` |
| 4 | `GET /api/job/<id>?offset=abc` raised an unhandled error | Low | Returns 400 | `tests/test_server_security.py` |

## Checked and found sound

- **Path traversal:** every file route is whitelisted by a strict regex (`RUN_RE`, `v\d+`, pack and asset id patterns); traversal attempts are tested.
- **Uploads:** size limit before reading, Pillow pixel limit, images re-encoded to WebP (metadata and embedded content dropped), SVG rejected, audio sniffed by magic bytes, pack and render byte budgets.
- **Generated playable:** texts are placed with `textContent` or `html.escape`, the config JSON escapes `</`, colours must be `#rrggbb`, the store URL must match a strict pattern (https, `market://`, `itms-apps://`; no quotes, spaces, `<`, `>` or backslashes) because it is embedded in a script string.
- **Subprocesses:** the job manager builds an argument list (no shell); model names must match a regex; `--lang` is limited to two values.
- **Brand-kit logo:** requires an explicit rights statement; the resolved path must stay inside the kit folder (symlinks resolve outside and are refused).
- **Secrets:** a pattern-based scan of all 21 commits (API-key, token and private-key shapes, secret-like file names such as `.env`, `.pem`) found nothing. It is not exhaustive (a secret with an unusual shape would be missed). `.env` is git-ignored and no cloud API keys exist by design (local Ollama). Non-secret personal data that *is* present: two absolute paths with the author's username in `experiments/009-style-lora/train*.json` (records of past runs), and the author's name and e-mail in git commit metadata.

## Residual risks and limits

- **No authentication** on the local server. Anyone who can reach `127.0.0.1:<port>` on your machine can use it.
- `STUDIO_PIPELINE_CMD` (an environment variable used by tests) replaces the pipeline command; whoever controls your environment already controls more than that.
- Pillow parses uploaded images; its security depends on the pinned version (`requirements.txt`). I did not run a dependency vulnerability scan.
- The playable runs `mraid.open` against a **stub** in tests; behaviour in a real ad SDK is unverified.
- Fuzz tests cover the orchestrator's handling of malformed LLM output; the studio API has targeted tests, not a fuzzer.
