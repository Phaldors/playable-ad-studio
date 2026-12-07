# Manual vs tool timing

The question: how long does a person need to make one playable variant by hand, and how long does the studio need?

## What is measured automatically

`python -m studio.metrics` reads every run manifest and reports the median seconds per variant for template runs (render plus all gates) and the median seconds for a brief run. These numbers come from files in `runs/`.

## What only a person can measure

The manual side needs a stopwatch. Nothing is estimated and nothing is filled in for you. Until `experiments/timing/manual.json` exists, the report says "no stopwatch data yet".

Protocol (one task = one finished variant that passes the same checks):

1. Pick a task, for example "change the hook text and the palette of an existing Match-3 ad".
2. Do it by hand in the HTML or the game files. Start the stopwatch when you open the file and stop it when the ad runs correctly in Chrome.
3. Do the same task with the studio (Tweaker or template run) and note it, but the tool side is taken from the manifests, not from your stopwatch.
4. Repeat for at least 5 different tasks. Write down who did it.

File format, `experiments/timing/manual.json`:

```json
{"tasks": [{"task": "change hook and palette (match3)", "manual_sec": 840, "who": "Arda"}]}
```

## Limits to state when you quote it

One person, few tasks, and the person who built the tool is also the one timing the manual path, so they know the files well (this favours the manual side). It is not a controlled study.
