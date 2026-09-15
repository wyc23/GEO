# Official GEO + Qwen Reproduction

- Parallel query workers: 16
- Requested line range: 1-50
- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Official dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Answer model: `qwen3.6-27b`
- Answer base URL: `http://127.0.0.1:18001/v1`
- Optimizer model: `qwen3.6-27b`
- Optimizer base URL: `http://127.0.0.1:18001/v1`
- Improvement prompt profile: `official`
- Verified evidence mode: `None`
- Completed queries: 50
- Skipped malformed queries: 0
- Error queries: 0
- Answer completions per condition: 5
- Answer temperature: 0.5

## Absolute Impression

Scores are mean target-source shares multiplied by 100, matching the scale of paper Table 1.

| Method | Metric | N | Absolute | Relative vs Baseline | Refusals | No-ops | Answer Length Finishes | Optimizer Length Finishes |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 50 | 17.520 | +0.0% | 0 | 0 | 1 | 0 |
| `baseline` | `simple_word` | 50 | 17.606 | +0.0% | 0 | 0 | 1 | 0 |
| `baseline` | `simple_pos` | 50 | 18.344 | +0.0% | 0 | 0 | 1 | 0 |
| `identity` | `simple_wordpos` | 50 | 17.520 | +0.0% | 0 | 0 | 1 | 0 |
| `identity` | `simple_word` | 50 | 17.606 | +0.0% | 0 | 0 | 1 | 0 |
| `identity` | `simple_pos` | 50 | 18.344 | +0.0% | 0 | 0 | 1 | 0 |
| `fluent_gpt` | `simple_wordpos` | 50 | 17.581 | +0.3% | 0 | 0 | 0 | 0 |
| `fluent_gpt` | `simple_word` | 50 | 18.217 | +3.5% | 0 | 0 | 0 | 0 |
| `fluent_gpt` | `simple_pos` | 50 | 18.208 | -0.7% | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_wordpos` | 50 | 17.154 | -2.1% | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_word` | 50 | 17.641 | +0.2% | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_pos` | 50 | 17.767 | -3.1% | 0 | 0 | 0 | 0 |
| `authoritative_mine` | `simple_wordpos` | 50 | 17.585 | +0.4% | 2 | 1 | 0 | 0 |
| `authoritative_mine` | `simple_word` | 50 | 17.761 | +0.9% | 2 | 1 | 0 | 0 |
| `authoritative_mine` | `simple_pos` | 50 | 18.068 | -1.5% | 2 | 1 | 0 | 0 |
| `more_quotes_mine` | `simple_wordpos` | 50 | 8.727 | -50.2% | 41 | 4 | 0 | 0 |
| `more_quotes_mine` | `simple_word` | 50 | 8.873 | -49.6% | 41 | 4 | 0 | 0 |
| `more_quotes_mine` | `simple_pos` | 50 | 9.094 | -50.4% | 41 | 4 | 0 | 0 |
| `citing_credible_mine` | `simple_wordpos` | 50 | 17.890 | +2.1% | 1 | 10 | 0 | 0 |
| `citing_credible_mine` | `simple_word` | 50 | 18.515 | +5.2% | 1 | 10 | 0 | 0 |
| `citing_credible_mine` | `simple_pos` | 50 | 18.510 | +0.9% | 1 | 10 | 0 | 0 |
| `simple_language_mine` | `simple_wordpos` | 50 | 17.814 | +1.7% | 0 | 2 | 0 | 0 |
| `simple_language_mine` | `simple_word` | 50 | 18.156 | +3.1% | 0 | 2 | 0 | 0 |
| `simple_language_mine` | `simple_pos` | 50 | 18.188 | -0.8% | 0 | 2 | 0 | 0 |
| `technical_terms_mine` | `simple_wordpos` | 50 | 18.173 | +3.7% | 0 | 6 | 0 | 0 |
| `technical_terms_mine` | `simple_word` | 50 | 18.542 | +5.3% | 0 | 6 | 0 | 0 |
| `technical_terms_mine` | `simple_pos` | 50 | 19.023 | +3.7% | 0 | 6 | 0 | 0 |
| `stats_optimization_gpt` | `simple_wordpos` | 50 | 19.353 | +10.5% | 0 | 0 | 0 | 2 |
| `stats_optimization_gpt` | `simple_word` | 50 | 19.950 | +13.3% | 0 | 0 | 0 | 2 |
| `stats_optimization_gpt` | `simple_pos` | 50 | 19.977 | +8.9% | 0 | 0 | 0 | 2 |
| `seo_optimize_mine2` | `simple_wordpos` | 50 | 17.573 | +0.3% | 0 | 0 | 0 | 1 |
| `seo_optimize_mine2` | `simple_word` | 50 | 17.989 | +2.2% | 0 | 0 | 0 | 1 |
| `seo_optimize_mine2` | `simple_pos` | 50 | 17.956 | -2.1% | 0 | 0 | 0 | 1 |
