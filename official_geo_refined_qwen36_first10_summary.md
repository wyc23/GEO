# Official GEO + Qwen Reproduction

- Parallel query workers: 5
- Requested line range: 1-10
- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Official dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Answer model: `qwen3.6-27b`
- Answer base URL: `http://127.0.0.1:18001/v1`
- Optimizer model: `qwen3.6-27b`
- Optimizer base URL: `http://127.0.0.1:18001/v1`
- Improvement prompt profile: `refined`
- Verified evidence mode: `target_raw`
- Completed queries: 10
- Skipped malformed queries: 0
- Error queries: 0
- Answer completions per condition: 5
- Answer temperature: 0.5

## Absolute Impression

Scores are mean target-source shares multiplied by 100, matching the scale of paper Table 1.

| Method | Metric | N | Absolute | Relative vs Baseline | Refusals | No-ops | Answer Length Finishes | Optimizer Length Finishes |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 10 | 19.348 | +0.0% | 0 | 0 | 0 | 0 |
| `baseline` | `simple_word` | 10 | 19.958 | +0.0% | 0 | 0 | 0 | 0 |
| `baseline` | `simple_pos` | 10 | 19.421 | +0.0% | 0 | 0 | 0 | 0 |
| `identity` | `simple_wordpos` | 10 | 19.348 | +0.0% | 0 | 0 | 0 | 0 |
| `identity` | `simple_word` | 10 | 19.958 | +0.0% | 0 | 0 | 0 | 0 |
| `identity` | `simple_pos` | 10 | 19.421 | +0.0% | 0 | 0 | 0 | 0 |
| `fluent_gpt` | `simple_wordpos` | 10 | 22.762 | +17.6% | 0 | 0 | 0 | 0 |
| `fluent_gpt` | `simple_word` | 10 | 22.020 | +10.3% | 0 | 0 | 0 | 0 |
| `fluent_gpt` | `simple_pos` | 10 | 21.987 | +13.2% | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_wordpos` | 10 | 18.332 | -5.3% | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_word` | 10 | 18.115 | -9.2% | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_pos` | 10 | 18.952 | -2.4% | 0 | 0 | 0 | 0 |
| `authoritative_mine` | `simple_wordpos` | 10 | 19.735 | +2.0% | 0 | 0 | 0 | 0 |
| `authoritative_mine` | `simple_word` | 10 | 19.701 | -1.3% | 0 | 0 | 0 | 0 |
| `authoritative_mine` | `simple_pos` | 10 | 20.267 | +4.4% | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | `simple_wordpos` | 10 | 19.519 | +0.9% | 0 | 5 | 0 | 1 |
| `more_quotes_mine` | `simple_word` | 10 | 18.225 | -8.7% | 0 | 5 | 0 | 1 |
| `more_quotes_mine` | `simple_pos` | 10 | 20.733 | +6.8% | 0 | 5 | 0 | 1 |
| `citing_credible_mine` | `simple_wordpos` | 10 | 20.323 | +5.0% | 0 | 2 | 0 | 0 |
| `citing_credible_mine` | `simple_word` | 10 | 20.253 | +1.5% | 0 | 2 | 0 | 0 |
| `citing_credible_mine` | `simple_pos` | 10 | 20.592 | +6.0% | 0 | 2 | 0 | 0 |
| `simple_language_mine` | `simple_wordpos` | 10 | 17.685 | -8.6% | 0 | 0 | 0 | 0 |
| `simple_language_mine` | `simple_word` | 10 | 17.960 | -10.0% | 0 | 0 | 0 | 0 |
| `simple_language_mine` | `simple_pos` | 10 | 18.073 | -6.9% | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | `simple_wordpos` | 10 | 20.014 | +3.4% | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | `simple_word` | 10 | 19.797 | -0.8% | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | `simple_pos` | 10 | 19.422 | +0.0% | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | `simple_wordpos` | 10 | 18.793 | -2.9% | 0 | 4 | 0 | 0 |
| `stats_optimization_gpt` | `simple_word` | 10 | 17.710 | -11.3% | 0 | 4 | 0 | 0 |
| `stats_optimization_gpt` | `simple_pos` | 10 | 20.139 | +3.7% | 0 | 4 | 0 | 0 |
| `seo_optimize_mine2` | `simple_wordpos` | 10 | 18.500 | -4.4% | 0 | 8 | 0 | 0 |
| `seo_optimize_mine2` | `simple_word` | 10 | 17.727 | -11.2% | 0 | 8 | 0 | 0 |
| `seo_optimize_mine2` | `simple_pos` | 10 | 19.346 | -0.4% | 0 | 8 | 0 | 0 |
