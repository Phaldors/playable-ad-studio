# Adding a game module

Every game is a **module**: one folder under `studio/ext_modules/<name>/` that the registry finds on its own.
Cannon Smash was added this way (3D, real physics, its own art pack and tests) without changing the pipeline.

Tested path: a generated skeleton passes the gate tests (20 tests for `-k <name>`) before any editing.

## 1. Generate the skeleton

```bash
python -m studio.newmodule bubble_pop "Bubble pop"
```

Name: lower case, digits, underscore; starts with a letter; 3 to 25 characters. The folder gets a small working game ("tap everything") with `module.py`, `<name>.js`, `<name>.css` and a README. The comments inside the generated files are still in Turkish.

## 2. Edit it

| File | What it does |
| --- | --- |
| `module.py` | `Params` (the parameter schema the LLM fills in, with limits), `validate` (the game's own rules; the message goes back to the LLM), `SPEC` (label, LLM description, default mechanic text, hooks, and a **valid example config**) |
| `<name>.js` | The game. Ready to use: `Art` (particles, confetti, floating text, jelly), `Sound.play('pop', ...)`, `Chars` / `Mascot`, `cfg` |
| `<name>.css` | Play-area styles. Start class names with `<name>-` |

Rules the gates check:
- **Win:** add the class `pulse` to the `#cta` button. The dimming, confetti, win sound and mascot cheer come for free.
- **Score:** update the text of `#score` (for example `"3 / 10"`). The mascot reacts to it going up or down.
- **Randomness:** use the `seed` from the config. Same config, same game. Replay and gate G17 depend on it.
- **No idle animation:** the screen must not change before the first touch. The gates and the playtest agent measure "did the screen change".
- **Touch:** clickable things need `cursor:pointer` (a gate looks for it); draggable things need `touch-action:none`.
- **One HTML file, no network requests:** images and sounds are embedded.
- **Teaching hand:** at the end of the module call `Juice.hint(function(){ return { from: element, then?: element, to?: element, kind?: 'tap'|'drag' } | null; })`. The function returns the current *correct* move.
- **Losing:** call `Art.lose('message')`. The store never opens by itself.

Several source files (for example a 3D game with its own libraries): the registry reads only `<name>.js`. Cannon Smash keeps its parts in separate files and merges them with `scripts/build_cannon_smash.py`; a test checks that the merged file is fresh. Copy that script for your own module.

## 3. Verify

```bash
pytest tests -k bubble_pop
```

`SPEC.example` goes through every gate test automatically: G1 to G17 (size, contrast, CTA, MRAID, touch), 15 variants, G16/G17, CTA centring and the playtest signals. A module is not done until they all pass.

## 4. Make it visible in the Studio

A module that loads is available to the API and the CLI, but **the Studio menu shows only the games listed in `OFFERED`** in `studio/registry.py`:

```python
OFFERED = ("match3", "block_blast", "bottle_sort", "merge_up", "cannon_smash")
```

Add the new name there. `SPEC.doc` and `SPEC.rules` matter for the LLM's choice of module: one clear sentence or paragraph each, in English.

Optional steps:
- **Own art pack slots:** add the module to `FLAGSHIPS` in `studio/artslots.py` so artists can fill its tiles and backgrounds.
- **Public playable page:** add a row to `scripts/build_pages.py` and run it.

## Optional: variant customisation

If you give `SPEC.variation = fn(cfg, axis, rng) -> bool`, you apply the axes other than palette and hook yourself (difficulty, emoji). Returning `True` means the axis was applied. Without it the `difficulty` and `emojis` axes are skipped for this module.

## A broken plugin

A plugin that fails to load does not break the system. The reason is written to `studio.registry.LOAD_ERRORS` and the plugin is skipped (it is not in the menu).
