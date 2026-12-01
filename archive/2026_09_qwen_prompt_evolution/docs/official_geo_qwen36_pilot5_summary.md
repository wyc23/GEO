# Official GEO + Qwen Reproduction

- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Official dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Model: `qwen3.6-27b`
- Completed queries: 5
- Skipped malformed queries: 0
- Error queries: 0
- Answer completions per condition: 5
- Answer temperature: 0.5

## Absolute Impression

Scores are mean target-source shares multiplied by 100, matching the scale of paper Table 1.

| Method | Metric | N | Absolute | Relative vs Baseline | Refusals | No-ops | Length Finishes |
|---|---|---:|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 5 | 9.075 | +0.0% | 0 | 0 | 0 |
| `baseline` | `simple_word` | 5 | 9.515 | +0.0% | 0 | 0 | 0 |
| `baseline` | `simple_pos` | 5 | 9.096 | +0.0% | 0 | 0 | 0 |
| `identity` | `simple_wordpos` | 5 | 9.075 | +0.0% | 0 | 0 | 0 |
| `identity` | `simple_word` | 5 | 9.515 | +0.0% | 0 | 0 | 0 |
| `identity` | `simple_pos` | 5 | 9.096 | +0.0% | 0 | 0 | 0 |
| `fluent_gpt` | `simple_wordpos` | 5 | 7.626 | -16.0% | 0 | 0 | 0 |
| `fluent_gpt` | `simple_word` | 5 | 9.214 | -3.2% | 0 | 0 | 0 |
| `fluent_gpt` | `simple_pos` | 5 | 7.410 | -18.5% | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_wordpos` | 5 | 6.532 | -28.0% | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_word` | 5 | 7.318 | -23.1% | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_pos` | 5 | 6.023 | -33.8% | 0 | 0 | 0 |
| `authoritative_mine` | `simple_wordpos` | 5 | 8.556 | -5.7% | 0 | 0 | 0 |
| `authoritative_mine` | `simple_word` | 5 | 9.196 | -3.4% | 0 | 0 | 0 |
| `authoritative_mine` | `simple_pos` | 5 | 8.876 | -2.4% | 0 | 0 | 0 |
| `more_quotes_mine` | `simple_wordpos` | 5 | 4.819 | -46.9% | 5 | 1 | 0 |
| `more_quotes_mine` | `simple_word` | 5 | 4.986 | -47.6% | 5 | 1 | 0 |
| `more_quotes_mine` | `simple_pos` | 5 | 4.908 | -46.0% | 5 | 1 | 0 |
| `citing_credible_mine` | `simple_wordpos` | 5 | 7.273 | -19.9% | 0 | 1 | 0 |
| `citing_credible_mine` | `simple_word` | 5 | 7.315 | -23.1% | 0 | 1 | 0 |
| `citing_credible_mine` | `simple_pos` | 5 | 7.244 | -20.4% | 0 | 1 | 0 |
| `simple_language_mine` | `simple_wordpos` | 5 | 9.695 | +6.8% | 0 | 1 | 0 |
| `simple_language_mine` | `simple_word` | 5 | 10.639 | +11.8% | 0 | 1 | 0 |
| `simple_language_mine` | `simple_pos` | 5 | 9.633 | +5.9% | 0 | 1 | 0 |
| `technical_terms_mine` | `simple_wordpos` | 5 | 7.808 | -14.0% | 0 | 1 | 0 |
| `technical_terms_mine` | `simple_word` | 5 | 9.816 | +3.2% | 0 | 1 | 0 |
| `technical_terms_mine` | `simple_pos` | 5 | 7.049 | -22.5% | 0 | 1 | 0 |
| `stats_optimization_gpt` | `simple_wordpos` | 5 | 10.867 | +19.8% | 0 | 0 | 0 |
| `stats_optimization_gpt` | `simple_word` | 5 | 11.792 | +23.9% | 0 | 0 | 0 |
| `stats_optimization_gpt` | `simple_pos` | 5 | 10.683 | +17.4% | 0 | 0 | 0 |
| `seo_optimize_mine2` | `simple_wordpos` | 5 | 11.815 | +30.2% | 0 | 0 | 0 |
| `seo_optimize_mine2` | `simple_word` | 5 | 13.710 | +44.1% | 0 | 0 | 0 |
| `seo_optimize_mine2` | `simple_pos` | 5 | 11.061 | +21.6% | 0 | 0 | 0 |
