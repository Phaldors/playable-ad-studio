# Playable duration (model estimate, 2026-11-08)

How long does each of the 15 example games take from the first interaction to a win? This is a **model estimate**, not a measurement with players.

| module | fast player (s) | typical player (s) | fast estimate ≤ 10 s |
| --- | --- | --- | --- |
| tap_score | 16.8 | 16.8 | NO |
| memory | 14.4 | 21.6 | NO |
| catch | 16.5 | 16.5 | NO |
| sort | 9.0 | 13.8 | yes |
| runner | 17.6 | 17.6 | NO |
| drag_drop | 4.0 | 5.6 | yes |
| match3 | 13.5 | 17.1 | NO |
| bottle_sort | 15.6 | 22.0 | NO |
| block_blast | 12.4 | 17.1 | NO |
| draw_shield | 8.0 | 8.8 | yes |
| gate_rush | 5.7 | 7.3 | yes |
| merge_up | 10.4 | 15.2 | NO |
| odd_one | 8.4 | 12.0 | yes |
| pin_pull | 11.4 | 15.0 | NO |
| tap_away | 8.1 | 11.7 | yes |

Assumptions: 0.6 s (fast) and 1.0 s (typical) per deliberate tap/drag; pacing and animation constants from the templates.
The 10 s target comes from a second-hand industry observation (2022 data, not verified); estimates are not measurements.

## How to read this

- **Method.** Time = number of player actions × time per action + the game's own forced waits (spawn pacing, animations, hazard schedule). The two columns use 0.6 s ("fast player") and 1.0 s ("typical player") per deliberate tap or drag. Both numbers are my assumptions. The forced waits come from each template's constants and the config.
- **Check against a real bot.** On three games (Odd One Out, Gate Rush, Draw Shield) a browser bot with the same per-action delays finished within about 10% of the model (`tests/test_duration.py`). That confirms the model counts the games' forced waits correctly. It does **not** confirm that people need 0.6 or 1.0 s per action: the bot uses the same assumption.
- **The 10 s line.** It comes from a second-hand industry observation (a 2022 creative report summarised in the trade press: short playables of 0-10 s perform better). I did not read the full report and could not verify the rule. It is shown only as a reference line.
- **What it says.** With these assumptions, 6 of the 15 games are under 10 s for a fast player, and only 3 of them (Drag & Drop, Gate Rush, Draw Shield) are also under 10 s for a typical player. The other 9 exceed 10 s even for a fast player (longest: Runner, Tap Score, Catch, Tube sort). The longer games are the ones whose difficulty was set by simulation (Tube sort, Merge Up, Block Blast) or whose pace is set by the game (Tap Score, Catch, Runner).
- **Decision.** I did not shorten any game. Shortening changes difficulty and the simulation-based evidence, and the 10 s line is unverified. The numbers are published as data.
- **What would settle it.** Time at least five people playing each game on a real phone, and A/B results from a real ad network (`studio.abresults`).

Reproduce: `python -m studio.duration` (table) or `python -m studio.duration config.json` (one config).
