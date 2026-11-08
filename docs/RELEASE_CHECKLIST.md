# Before making the repository public

A checklist prepared on 2026-11-09. **Nothing here has been published**; "decision" items need the author. Items marked "done" were checked by me and the evidence is stated.

## Checked (done)

| Item | Result |
| --- | --- |
| Secrets in the code and in all 21 commits | A pattern scan (API-key, token, private-key shapes; secret-like file names) found nothing. It is not exhaustive. `.env` is git-ignored; there are no cloud API keys by design |
| Third-party licences | Fonts (OFL, texts kept), Python dependencies and vendored Three.js are listed with their licences in `THIRD_PARTY.md` |
| Generated / bulky output tracked by mistake | `runs/`, `demo/`, `build/` and egg-info are git-ignored; the largest tracked files are the vendored Three.js (1.2 MB) and a test-pack zip (1.2 MB) |
| Local server exposure | Listens on `127.0.0.1` only, Host/Origin checked, previews sandboxed (`docs/SECURITY.md`) |
| Claims that need care | README states limits (MRAID stub, no real-device test, simulated difficulty, one labeller). The status line still says "private repository" |

## Decisions for the author

1. **Licence.** None is chosen, so all rights are reserved by default. Options discussed: "all rights reserved, source visible for evaluation" or a source-available non-commercial licence such as PolyForm Noncommercial. Pick one and add `LICENSE`.
2. **Commit identity.** All 22 commits carry your real name and e-mail (`kus.yusufarda@gmail.com`). Making the repository public exposes it. If you do not want that, switch to a GitHub `noreply` address for future commits; hiding it in existing history means rewriting history (hard to undo, force-push), so decide before publishing.
3. **Personal and internal documents** that would become public:
   - `docs/STUDY_GUIDE.md` (Turkish, written for you, includes interview preparation and your own words),
   - `docs/PROJECT_OVERVIEW.md` (an English state report originally written for an external review, includes candid gaps),
   - `PLAN.md` (Turkish internal project plan with vault front-matter),
   - `docs/M0-contract.md` (Turkish contract draft).
   Options: keep, translate, move to a private folder, or remove from the public history.
4. **Name and handle.** Your name, the account name "Phaldors" (asset pack owners, `experiments/009`), and `scripts/demo_cards.py` signature text appear in tracked files. Fine if intended; otherwise change them.
5. **Generated art provenance.** Two packs (*Jelly 3D*, *LoRA Jelly Tiles*) were generated with a LoRA on FLUX.2-klein-base-4B. The experiment README records the base model as Apache 2.0; I did not re-verify that or the terms for generated outputs. Confirm before publishing the images.
6. **Personal paths.** `experiments/009-style-lora/train.json` and `train3d.json` contain `/Users/arda/...` (records of past runs). Harmless, but easy to replace with a relative path.
7. **Status line.** Change "private repository" in the README header when you publish.
8. **What not to publish:** `demo/` videos and `runs/` are ignored and stay local. The demo video shows a fictional brand ("Gleamberry Match"), not a real company.

## After you decide

- Add `LICENSE`, update the README status line and the `pyproject.toml` licence field.
- Run the full test suite once more, tag `v0.1.0` (`git tag v0.1.0 && git push --tags`).
- Optionally enable the GitHub Actions workflow and look at its first real run (it has not run on GitHub yet).
