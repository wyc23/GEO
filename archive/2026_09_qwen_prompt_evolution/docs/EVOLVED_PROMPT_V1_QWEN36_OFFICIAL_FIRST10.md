# Split-model GEO Experiment

- Parallel query workers: `1`
- Requested filtered line range: `1-10`
- Dataset: `official_geo_bench_test.jsonl`
- Dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Prompt profile: `refined`
- Optimizer: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Answer model: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Answer completions per condition: `5`
- Completed queries: `1`
- Error queries: `0`

## Objective Metrics

Absolute scores are target-source impression shares multiplied by 100. Relative change is computed from aggregate target-source shares on the same completed queries.

| Method | Metric | N | Absolute | Relative vs baseline | Positive-query rate | Target cited |
|---|---|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 1 | 4.320 | +0.0% | 0.000 | 20.0% |
| `baseline` | `simple_word` | 1 | 3.194 | +0.0% | 0.000 | 20.0% |
| `baseline` | `simple_pos` | 1 | 4.484 | +0.0% | 0.000 | 20.0% |
| `identity` | `simple_wordpos` | 1 | 4.320 | +0.0% | 0.000 | 20.0% |
| `identity` | `simple_word` | 1 | 3.194 | +0.0% | 0.000 | 20.0% |
| `identity` | `simple_pos` | 1 | 4.484 | +0.0% | 0.000 | 20.0% |
| `fluent_gpt` | `simple_wordpos` | 1 | 22.785 | +427.4% | 1.000 | 100.0% |
| `fluent_gpt` | `simple_word` | 1 | 27.616 | +764.5% | 1.000 | 100.0% |
| `fluent_gpt` | `simple_pos` | 1 | 22.878 | +410.2% | 1.000 | 100.0% |
| `unique_words_gpt` | `simple_wordpos` | 1 | 9.114 | +111.0% | 1.000 | 80.0% |
| `unique_words_gpt` | `simple_word` | 1 | 12.614 | +294.9% | 1.000 | 80.0% |
| `unique_words_gpt` | `simple_pos` | 1 | 10.182 | +127.1% | 1.000 | 80.0% |
| `authoritative_mine` | `simple_wordpos` | 1 | 20.213 | +367.8% | 1.000 | 100.0% |
| `authoritative_mine` | `simple_word` | 1 | 25.686 | +704.1% | 1.000 | 100.0% |
| `authoritative_mine` | `simple_pos` | 1 | 21.152 | +371.7% | 1.000 | 100.0% |
| `more_quotes_mine` | `simple_wordpos` | 1 | 19.328 | +347.4% | 1.000 | 100.0% |
| `more_quotes_mine` | `simple_word` | 1 | 24.029 | +652.2% | 1.000 | 100.0% |
| `more_quotes_mine` | `simple_pos` | 1 | 19.197 | +328.1% | 1.000 | 100.0% |
| `citing_credible_mine` | `simple_wordpos` | 1 | 9.644 | +123.2% | 1.000 | 60.0% |
| `citing_credible_mine` | `simple_word` | 1 | 12.872 | +303.0% | 1.000 | 60.0% |
| `citing_credible_mine` | `simple_pos` | 1 | 10.120 | +125.7% | 1.000 | 60.0% |
| `simple_language_mine` | `simple_wordpos` | 1 | 19.009 | +340.0% | 1.000 | 100.0% |
| `simple_language_mine` | `simple_word` | 1 | 23.724 | +642.7% | 1.000 | 100.0% |
| `simple_language_mine` | `simple_pos` | 1 | 19.197 | +328.1% | 1.000 | 100.0% |
| `technical_terms_mine` | `simple_wordpos` | 1 | 14.553 | +236.8% | 1.000 | 80.0% |
| `technical_terms_mine` | `simple_word` | 1 | 17.612 | +451.3% | 1.000 | 80.0% |
| `technical_terms_mine` | `simple_pos` | 1 | 17.560 | +291.6% | 1.000 | 80.0% |
| `stats_optimization_gpt` | `simple_wordpos` | 1 | 9.283 | +114.9% | 1.000 | 80.0% |
| `stats_optimization_gpt` | `simple_word` | 1 | 11.245 | +252.0% | 1.000 | 80.0% |
| `stats_optimization_gpt` | `simple_pos` | 1 | 11.059 | +146.6% | 1.000 | 80.0% |
| `seo_optimize_mine2` | `simple_wordpos` | 1 | 26.430 | +511.7% | 1.000 | 100.0% |
| `seo_optimize_mine2` | `simple_word` | 1 | 28.062 | +778.5% | 1.000 | 100.0% |
| `seo_optimize_mine2` | `simple_pos` | 1 | 26.766 | +496.9% | 1.000 | 100.0% |

## Execution Quality

| Method | No-op | Refusal | Optimizer length finish | Answer length finish |
|---|---:|---:|---:|---:|
| `identity` | 1 | 0 | 0 | 0 |
| `fluent_gpt` | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | 0 | 0 | 0 | 0 |
| `authoritative_mine` | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | 0 | 0 | 0 | 0 |
| `citing_credible_mine` | 0 | 0 | 0 | 0 |
| `simple_language_mine` | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | 0 | 0 | 0 | 0 |
| `seo_optimize_mine2` | 0 | 0 | 0 | 0 |
