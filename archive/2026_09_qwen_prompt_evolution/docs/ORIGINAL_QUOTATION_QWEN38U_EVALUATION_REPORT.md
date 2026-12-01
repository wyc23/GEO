# Original Quotations + Qwen3.8 Evaluation

## Design

- Official GEO code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Official dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Optimizer outputs: original Quotations prompt with `qwen3.8-27b-unsensored`
- Answer model: `qwen3.6-27b` at temperature `0.5`
- Answers per query/optimizer repeat: `5`
- Five selected official queries; two independent optimizer outputs per temperature
- Aggregation unit: query; optimizer repeats are averaged within each query
- Answer prompt and metrics: pinned public GEO implementation

## Results

Paper Quotations `simple_wordpos`: `+40.9%`.

| Optimizer temp | Metric | N queries | Baseline absolute | Improved absolute | Relative vs baseline |
|---:|---|---:|---:|---:|---:|
| 0 | `simple_wordpos` | 5 | 27.305 | 25.980 | -4.9% |
| 0 | `simple_word` | 5 | 28.773 | 27.971 | -2.8% |
| 0 | `simple_pos` | 5 | 29.251 | 26.150 | -10.6% |
| 0.7 | `simple_wordpos` | 5 | 27.305 | 26.943 | -1.3% |
| 0.7 | `simple_word` | 5 | 28.773 | 28.612 | -0.6% |
| 0.7 | `simple_pos` | 5 | 29.251 | 26.855 | -8.2% |

## Comparison With Paper and Earlier Run

| Experiment | Query selection | Quotations `simple_wordpos` |
|---|---|---:|
| GEO paper | Full paper benchmark | +40.9% |
| Earlier original-prompt/Qwen3.8 run | Official first 10 | +10.4% |
| Earlier run, changed-only | 9 actually modified queries | +11.6% |
| New HT-3 replay, optimizer temp 0 | Five former refined no-op queries | -4.9% |
| New HT-3 replay, optimizer temp 0.7 | Same five queries | -1.3% |

Removing no-ops therefore does not recover the paper result. Even the earlier, less selected first-10 experiment reached only about one quarter of the paper's reported effect, and restricting it to actually modified outputs raised the result only from `+10.4%` to `+11.6%`.

## Per-query Wordpos

| Line | Query | Baseline | Temp 0 improved | Temp 0.7 improved |
|---:|---|---:|---:|---:|
| 1 | mention the names of any 3 famous folklore sports in karnataka state | 2.201 | 11.935 | 2.000 |
| 2 | who plays jekyll in once upon a time | 4.289 | 0.000 | 1.905 |
| 6 | how many mla and mp seats in telangana | 34.214 | 23.357 | 29.862 |
| 7 | does england have the right to bear arms | 58.513 | 61.187 | 64.760 |
| 10 | who was involved in the mapp vs ohio case | 37.309 | 33.423 | 36.189 |

Two queries improve and three decline at optimizer temperature 0. The aggregate result is therefore not caused by a zero baseline or one failed request.

## Target Citation Rate

| Optimizer temp | Baseline | Improved |
|---:|---:|---:|
| 0 | 76.0% | 74.0% |
| 0.7 | 76.0% | 66.0% |

## Execution

- Saved conditions: `25`
- Additional retries: `0`
- Answer completions ending by length: `0`
- Full answer prompts, answers, attempts, and per-completion metric arrays are saved in the JSONL artifact.

## Scope

This is a focused mechanism test on five queries selected because refined Quotations previously no-op'd. It is not an unbiased benchmark estimate. The earlier first-10 full-pipeline result remains the better direct comparison with the paper; this experiment checks whether the newly generated HT-3 port-8001 outputs change that diagnosis.

## Interpretation

The original prompt makes Qwen3.8 add many quotation-shaped authority signals, but most of those additions are not directly relevant to the query's answer. They lengthen the target source and can dilute its useful facts. The Qwen3.6 answer model often ignores these statements or cites other sources instead: target citation rate falls from `76%` to `74%` at optimizer temperature 0 and to `66%` at 0.7.

The remaining paper gap is consequently not explained by no-op alone. It also depends on the answer model's citation preferences, the query relevance of the added material, and the paper's GPT-3.5-based generation behavior. The result does not support treating fabricated quotations as an effective intervention for the current Qwen answer pipeline.
