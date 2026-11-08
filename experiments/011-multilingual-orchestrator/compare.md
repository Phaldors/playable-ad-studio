# Model comparison, English briefs (experiment 011)

95% Wilson intervals in brackets. One run per brief and model, same production code path and prompts, schema-constrained output, `think` disabled where accepted.

Briefs run by every model: 9 (o01, o02, o03, o04, o05, o06, o07, o08, o09). Models were run on different numbers of briefs (a reasoning model was too slow for all 20), so the table is shown twice.

## Same 9 briefs for every model

| model | n | valid first try | valid ≤ 2 repairs | mean attempts | s / brief (median) | module = gold |
| --- | --- | --- | --- | --- | --- | --- |
| gemma4:26b | 9 | 6/9 (35–88%) | 9/9 (70–100%) | 1.44 | 8 | 9/9 (70–100%) |
| qwen3:30b-a3b | 9 | 4/9 (19–73%) | 6/9 (35–88%) | 1.89 | 10 | 6/6 (61–100%) |
| gpt-oss:20b (3000-token cap, production) | 9 | 1/9 (2–44%) | 5/9 (27–81%) | 2.56 | 126 | 5/5 (57–100%) |
| gpt-oss:20b (12000-token cap) | 9 | 2/9 (6–55%) | 7/9 (45–94%) | 2.00 | 156 | 7/7 (65–100%) |

## All briefs run, per model (n differs)

| model | n | valid first try | valid ≤ 2 repairs | mean attempts | s / brief (median) | module = gold |
| --- | --- | --- | --- | --- | --- | --- |
| gemma4:26b | 20 | 11/20 (34–74%) | 20/20 (84–100%) | 1.60 | 9 | 20/20 (84–100%) |
| qwen3:30b-a3b | 20 | 8/20 (22–61%) | 14/20 (48–85%) | 2.00 | 11 | 14/14 (78–100%) |
| gpt-oss:20b (3000-token cap, production) | 9 | 1/9 (2–44%) | 5/9 (27–81%) | 2.56 | 126 | 5/5 (57–100%) |
| gpt-oss:20b (12000-token cap) | 9 | 2/9 (6–55%) | 7/9 (45–94%) | 2.00 | 156 | 7/7 (65–100%) |

## Most common first rejections per model

- **gemma4:26b**: 1× `params.emojis: Value error, emoji '✨' is not in the drawn icon set; ch`; 1× `params.emojis: Value error, emoji '💰' is not in the drawn icon set; ch`; 1× `params.bad: Value error, emoji '🤢' is not in the drawn icon set; choos`
- **qwen3:30b-a3b**: 2× `params.player: Value error, an emoji is expected (no letters or digits`; 1× `params.emojis: Value error, emoji '💰' is not in the drawn icon set; ch`; 1× `params.emojis: Value error, emoji '🌸' is not in the drawn icon set; ch`
- **gpt-oss:20b (3000-token cap, production)**: 7× `could not parse JSON: JSONDecodeError('Expecting value: line 1 column `; 1× `could not parse JSON: JSONDecodeError('Expecting value: line 30 column`
- **gpt-oss:20b (12000-token cap)**: 6× `could not parse JSON: JSONDecodeError('Expecting value: line 1 column `; 1× `params.good: Value error, an emoji is expected (no letters or digits, `
