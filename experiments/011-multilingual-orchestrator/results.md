# Results (experiment 011)

95% Wilson intervals in brackets. n = number of briefs per language.

| language | valid first try | valid ≤ 2 repairs | mean attempts | s / brief | module = gold | hook+win in target language | undetermined | other language |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| en | 11/20 = 55% (34–74) | 20/20 = 100% (84–100) | 1.60 | 10.6 | 20/20 = 100% (84–100) | 19/20 = 95% (76–99) | 1 | 0 |
| tr | 13/20 = 65% (43–82) | 19/20 = 95% (76–99) | 1.40 | 9.6 | 19/19 = 100% (83–100) | 17/19 = 89% (69–97) | 2 | 0 |
| es | 13/20 = 65% (43–82) | 20/20 = 100% (84–100) | 1.40 | 8.9 | 20/20 = 100% (84–100) | 17/20 = 85% (64–95) | 2 | 1 |
| de | 15/20 = 75% (53–89) | 19/20 = 95% (76–99) | 1.30 | 8.8 | 19/19 = 100% (83–100) | 19/19 = 100% (83–100) | 0 | 0 |

## Failures and repairs (all languages)

- Runs that did not end `ok`: 2 o13:tr (config_failed), o13:de (config_failed)
- 10× first rejection: `difficulty.2.spawn_ms: the gap between obstacles (850 ms) is below jump time + 200 ms = 90`
- 5× first rejection: `music.literal['auto','off']: Input should be 'auto' or 'off'`
- 4× first rejection: `params.emojis: Value error, emoji '✨' is not in the drawn icon set; choose only from: ☀ ⚪ `
- 4× first rejection: `params.player: Value error, emoji '🦖' is not in the drawn icon set; choose only from: ☀ ⚪ `
- 3× first rejection: `params.bad: Value error, emoji '🤢' is not in the drawn icon set; choose only from: ☀ ⚪ ⚫ ⚽`
- 3× first rejection: `params.emojis: Value error, emoji '🐹' is not in the drawn icon set; choose only from: ☀ ⚪ `
- 2× first rejection: `params.bad: Value error, emoji '💩' is not in the drawn icon set; choose only from: ☀ ⚪ ⚫ ⚽`
- 1× first rejection: `params.emojis: Value error, emoji '💰' is not in the drawn icon set; choose only from: ☀ ⚪ `

## Samples to read by hand (first 3 per non-English language)

- tr o01: hook «Yıldızları yakalamak için dokun!» / win «Harika! Yıldızlar parlıyor!» (font fantasy)
- tr o02: hook «Paraları yakalamak için hızlı ol!» / win «Harika! Servet topladın!» (font fantasy)
- tr o03: hook «Baloncukları patlat!» / win «Harika iş çıkardın!» (font fantasy)
- es o01: hook «¡Toca las estrellas!» / win «¡Increíble!» (font scifi)
- es o02: hook «¡Toca las monedas rápido!» / win «¡Eres un experto!» (font chunky)
- es o03: hook «¡Toca las burbujas!» / win «¡Increíble!» (font rounded)
- de o01: hook «Tippe die Sterne!» / win «Super gemacht!» (font scifi)
- de o02: hook «Tippe so viele Münzen wie möglich!» / win «Wahnsinn! Du bist ein Profi!» (font chunky)
- de o03: hook «Ploppe alle Seifenblasen!» / win «Super gemacht!» (font rounded)
