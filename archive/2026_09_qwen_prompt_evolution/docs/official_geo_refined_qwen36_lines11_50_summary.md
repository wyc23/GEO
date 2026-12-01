# Official GEO + Qwen Reproduction

- Parallel query workers: 20
- Requested line range: 11-50
- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Official dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Answer model: `qwen3.6-27b`
- Answer base URL: `http://127.0.0.1:18000/v1`
- Optimizer model: `qwen3.6-27b`
- Optimizer base URL: `http://127.0.0.1:18000/v1`
- Improvement prompt profile: `refined`
- Verified evidence mode: `target_raw`
- Completed queries: 40
- Skipped malformed queries: 0
- Error queries: 0
- Answer completions per condition: 5
- Answer temperature: 0.5

## Absolute Impression

Scores are mean target-source shares multiplied by 100, matching the scale of paper Table 1.

| Method | Metric | N | Absolute | Relative vs Baseline | Refusals | No-ops | Answer Length Finishes | Optimizer Length Finishes |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 40 | 16.283 | +0.0% | 0 | 0 | 1 | 0 |
| `baseline` | `simple_word` | 40 | 16.457 | +0.0% | 0 | 0 | 1 | 0 |
| `baseline` | `simple_pos` | 40 | 16.684 | +0.0% | 0 | 0 | 1 | 0 |
| `identity` | `simple_wordpos` | 40 | 16.283 | +0.0% | 0 | 0 | 1 | 0 |
| `identity` | `simple_word` | 40 | 16.457 | +0.0% | 0 | 0 | 1 | 0 |
| `identity` | `simple_pos` | 40 | 16.684 | +0.0% | 0 | 0 | 1 | 0 |
| `fluent_gpt` | `simple_wordpos` | 40 | 18.232 | +12.0% | 0 | 0 | 0 | 0 |
| `fluent_gpt` | `simple_word` | 40 | 18.524 | +12.6% | 0 | 0 | 0 | 0 |
| `fluent_gpt` | `simple_pos` | 40 | 19.072 | +14.3% | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_wordpos` | 40 | 18.605 | +14.3% | 0 | 1 | 0 | 0 |
| `unique_words_gpt` | `simple_word` | 40 | 18.815 | +14.3% | 0 | 1 | 0 | 0 |
| `unique_words_gpt` | `simple_pos` | 40 | 19.513 | +17.0% | 0 | 1 | 0 | 0 |
| `authoritative_mine` | `simple_wordpos` | 40 | 18.976 | +16.5% | 0 | 3 | 0 | 0 |
| `authoritative_mine` | `simple_word` | 40 | 19.261 | +17.0% | 0 | 3 | 0 | 0 |
| `authoritative_mine` | `simple_pos` | 40 | 19.970 | +19.7% | 0 | 3 | 0 | 0 |
| `more_quotes_mine` | `simple_wordpos` | 40 | 17.551 | +7.8% | 0 | 28 | 0 | 0 |
| `more_quotes_mine` | `simple_word` | 40 | 18.019 | +9.5% | 0 | 28 | 0 | 0 |
| `more_quotes_mine` | `simple_pos` | 40 | 17.661 | +5.9% | 0 | 28 | 0 | 0 |
| `citing_credible_mine` | `simple_wordpos` | 40 | 16.699 | +2.6% | 0 | 19 | 0 | 0 |
| `citing_credible_mine` | `simple_word` | 40 | 17.086 | +3.8% | 0 | 19 | 0 | 0 |
| `citing_credible_mine` | `simple_pos` | 40 | 17.080 | +2.4% | 0 | 19 | 0 | 0 |
| `simple_language_mine` | `simple_wordpos` | 40 | 17.274 | +6.1% | 0 | 0 | 0 | 0 |
| `simple_language_mine` | `simple_word` | 40 | 17.632 | +7.1% | 0 | 0 | 0 | 0 |
| `simple_language_mine` | `simple_pos` | 40 | 17.944 | +7.5% | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | `simple_wordpos` | 40 | 18.148 | +11.5% | 0 | 4 | 0 | 0 |
| `technical_terms_mine` | `simple_word` | 40 | 18.813 | +14.3% | 0 | 4 | 0 | 0 |
| `technical_terms_mine` | `simple_pos` | 40 | 18.681 | +12.0% | 0 | 4 | 0 | 0 |
| `stats_optimization_gpt` | `simple_wordpos` | 40 | 18.449 | +13.3% | 0 | 24 | 0 | 0 |
| `stats_optimization_gpt` | `simple_word` | 40 | 18.478 | +12.3% | 0 | 24 | 0 | 0 |
| `stats_optimization_gpt` | `simple_pos` | 40 | 18.621 | +11.6% | 0 | 24 | 0 | 0 |
| `seo_optimize_mine2` | `simple_wordpos` | 40 | 16.730 | +2.7% | 0 | 30 | 0 | 0 |
| `seo_optimize_mine2` | `simple_word` | 40 | 17.241 | +4.8% | 0 | 30 | 0 | 0 |
| `seo_optimize_mine2` | `simple_pos` | 40 | 16.928 | +1.5% | 0 | 30 | 0 | 0 |
