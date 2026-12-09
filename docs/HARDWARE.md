# What needs what (hardware and software)

Written 2026-12-05. **Everything here was measured or run on one machine: an Apple M5 Pro Mac with 48 GB of memory.** The only other environment that ran the code is GitHub's `ubuntu-latest` (CI). Anything marked "not tested" is a statement about what I did not try, not a promise either way. `python -m studio.doctor` checks the parts that can be checked.

## The short version

| You want to... | You need | You do not need |
| --- | --- | --- |
| Make variants from a template, check them, approve, export | Python 3.12, Google Chrome | GPU, Ollama, any model |
| Make a game from a short brief | The above plus Ollama and `gemma4:26b` (18 GB download) | |
| Get the AI judge's warnings on a variant | Ollama and `qwen3-vl:32b-instruct` (20 GB download) | |
| Generate new 2D art with FLUX | An Apple silicon Mac, `mflux` in its own virtual environment (`~/pa_lora/venv`) | The studio's own virtual environment needs no ML packages |
| Render the MP4 ad video | `ffmpeg` on the path | |
| Simplify heavy 3D models in Fix Assets | `pip install meshoptimizer numpy` (optional extra `mesh`) | |

If a piece is missing the studio keeps working without it: no `mflux` means the built-in painted SVG art and mascots are used; no Ollama means the brief path and the judge are unavailable and the template path is unaffected.

## Details and what was measured

**Gate checks (Chrome).** Each variant takes about 29 s, mostly waiting, so they run in parallel: one Chrome per worker, `min(variants, cores / 2, 6)` workers. Measured on the 18-core Mac: 29 variants in 139 s (7 variants: 203 s one after another, 58 s in parallel). Not measured on fewer cores. Worked out, not measured: on a 4-core machine that is 2 workers and roughly 7 minutes for 29 variants. Each Chrome is a full browser, so memory grows with the worker count; I did not measure how much.

**Full test suite.** 1,160 tests passed in 8 min 22 s with 16 workers on the 18-core Mac. One at a time it takes well over an hour. GitHub's `ubuntu-latest` ran the browser suite once successfully (a scheduled/manual job); it was not timed for this table.

**Local models (Ollama).** The two models are 18 GB and 20 GB of files; the Mac above has 48 GB. I did not try them on a machine with less memory, so I cannot say what the minimum is. A smaller `qwen3-vl:8b-instruct` (6.2 GB) exists and the judge model can be changed with `--judge-model`, but the judge's accuracy figures in the README were measured with the 32B model only.

**FLUX art.** The generator runs as a separate process in its own environment, loads in 35 to 60 s and then stays loaded between jobs. `mflux` is built on Apple's MLX, so in practice this part needs an Apple silicon Mac. Not tested on Intel Macs, Linux or Windows.

**Windows.** Not tested at all.

**Docker.** `docker compose up --build` starts the studio (n8n only with `--profile n8n`). It is not exercised in CI; it was run by hand on 2026-12-09 (see the README).
