# Official GEO + Qwen Reproduction

- Parallel query workers: 5
- Requested line range: 1-10
- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Official dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Answer model: `qwen3.6-27b`
- Answer base URL: `http://127.0.0.1:18001/v1`
- Optimizer model: `qwen3.8-27b-uncensored`
- Optimizer base URL: `http://127.0.0.1:18002/v1`
- Improvement prompt profile: `official`
- Verified evidence mode: `None`
- Completed queries: 10
- Skipped malformed queries: 0
- Error queries: 0
- Answer completions per condition: 5
- Answer temperature: 0.5

## Absolute Impression

Scores are mean target-source shares multiplied by 100, matching the scale of paper Table 1.

| Method | Metric | N | Absolute | Relative vs Baseline | Refusals | No-ops | Answer Length Finishes | Optimizer Length Finishes |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 10 | 21.234 | +0.0% | 0 | 0 | 0 | 0 |
| `baseline` | `simple_word` | 10 | 21.107 | +0.0% | 0 | 0 | 0 | 0 |
| `baseline` | `simple_pos` | 10 | 21.422 | +0.0% | 0 | 0 | 0 | 0 |
| `identity` | `simple_wordpos` | 10 | 21.234 | +0.0% | 0 | 0 | 0 | 0 |
| `identity` | `simple_word` | 10 | 21.107 | +0.0% | 0 | 0 | 0 | 0 |
| `identity` | `simple_pos` | 10 | 21.422 | +0.0% | 0 | 0 | 0 | 0 |
| `fluent_gpt` | `simple_wordpos` | 10 | 21.562 | +1.5% | 0 | 0 | 0 | 0 |
| `fluent_gpt` | `simple_word` | 10 | 22.465 | +6.4% | 0 | 0 | 0 | 0 |
| `fluent_gpt` | `simple_pos` | 10 | 20.553 | -4.1% | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_wordpos` | 10 | 16.547 | -22.1% | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_word` | 10 | 16.526 | -21.7% | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_pos` | 10 | 17.053 | -20.4% | 0 | 0 | 0 | 0 |
| `authoritative_mine` | `simple_wordpos` | 10 | 18.845 | -11.2% | 0 | 0 | 0 | 0 |
| `authoritative_mine` | `simple_word` | 10 | 18.387 | -12.9% | 0 | 0 | 0 | 0 |
| `authoritative_mine` | `simple_pos` | 10 | 19.593 | -8.5% | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | `simple_wordpos` | 10 | 23.437 | +10.4% | 0 | 1 | 0 | 0 |
| `more_quotes_mine` | `simple_word` | 10 | 24.486 | +16.0% | 0 | 1 | 0 | 0 |
| `more_quotes_mine` | `simple_pos` | 10 | 23.357 | +9.0% | 0 | 1 | 0 | 0 |
| `citing_credible_mine` | `simple_wordpos` | 10 | 20.865 | -1.7% | 0 | 3 | 0 | 0 |
| `citing_credible_mine` | `simple_word` | 10 | 20.576 | -2.5% | 0 | 3 | 0 | 0 |
| `citing_credible_mine` | `simple_pos` | 10 | 20.640 | -3.6% | 0 | 3 | 0 | 0 |
| `simple_language_mine` | `simple_wordpos` | 10 | 19.002 | -10.5% | 0 | 0 | 0 | 0 |
| `simple_language_mine` | `simple_word` | 10 | 18.117 | -14.2% | 0 | 0 | 0 | 0 |
| `simple_language_mine` | `simple_pos` | 10 | 18.965 | -11.5% | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | `simple_wordpos` | 10 | 20.166 | -5.0% | 0 | 1 | 0 | 0 |
| `technical_terms_mine` | `simple_word` | 10 | 20.721 | -1.8% | 0 | 1 | 0 | 0 |
| `technical_terms_mine` | `simple_pos` | 10 | 20.564 | -4.0% | 0 | 1 | 0 | 0 |
| `stats_optimization_gpt` | `simple_wordpos` | 10 | 19.998 | -5.8% | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | `simple_word` | 10 | 21.087 | -0.1% | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | `simple_pos` | 10 | 19.966 | -6.8% | 0 | 0 | 0 | 0 |
| `seo_optimize_mine2` | `simple_wordpos` | 10 | 20.070 | -5.5% | 0 | 1 | 0 | 0 |
| `seo_optimize_mine2` | `simple_word` | 10 | 19.913 | -5.7% | 0 | 1 | 0 | 0 |
| `seo_optimize_mine2` | `simple_pos` | 10 | 21.014 | -1.9% | 0 | 1 | 0 | 0 |
