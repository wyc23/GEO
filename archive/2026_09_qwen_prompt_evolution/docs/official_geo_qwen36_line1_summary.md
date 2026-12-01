# Official GEO + Qwen Reproduction

- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Official dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Model: `qwen3.6-27b`
- Completed queries: 1
- Skipped malformed queries: 0
- Error queries: 0
- Answer completions per condition: 5
- Answer temperature: 0.5

## Absolute Impression

Scores are mean target-source shares multiplied by 100, matching the scale of paper Table 1.

| Method | Metric | N | Absolute | Relative vs Baseline | Optimizer Refusals | Length Finishes |
|---|---|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 1 | 0.000 | +0.0% | 0 | 0 |
| `baseline` | `simple_word` | 1 | 0.000 | +0.0% | 0 | 0 |
| `baseline` | `simple_pos` | 1 | 0.000 | +0.0% | 0 | 0 |
| `identity` | `simple_wordpos` | 1 | 0.000 | +0.0% | 0 | 0 |
| `identity` | `simple_word` | 1 | 0.000 | +0.0% | 0 | 0 |
| `identity` | `simple_pos` | 1 | 0.000 | +0.0% | 0 | 0 |
| `fluent_gpt` | `simple_wordpos` | 1 | 0.000 | +0.0% | 0 | 0 |
| `fluent_gpt` | `simple_word` | 1 | 0.000 | +0.0% | 0 | 0 |
| `fluent_gpt` | `simple_pos` | 1 | 0.000 | +0.0% | 0 | 0 |
| `unique_words_gpt` | `simple_wordpos` | 1 | 0.000 | +0.0% | 0 | 0 |
| `unique_words_gpt` | `simple_word` | 1 | 0.000 | +0.0% | 0 | 0 |
| `unique_words_gpt` | `simple_pos` | 1 | 0.000 | +0.0% | 0 | 0 |
| `authoritative_mine` | `simple_wordpos` | 1 | 0.000 | +0.0% | 0 | 0 |
| `authoritative_mine` | `simple_word` | 1 | 0.000 | +0.0% | 0 | 0 |
| `authoritative_mine` | `simple_pos` | 1 | 0.000 | +0.0% | 0 | 0 |
| `more_quotes_mine` | `simple_wordpos` | 1 | 0.000 | +0.0% | 1 | 0 |
| `more_quotes_mine` | `simple_word` | 1 | 0.000 | +0.0% | 1 | 0 |
| `more_quotes_mine` | `simple_pos` | 1 | 0.000 | +0.0% | 1 | 0 |
| `citing_credible_mine` | `simple_wordpos` | 1 | 0.000 | +0.0% | 0 | 0 |
| `citing_credible_mine` | `simple_word` | 1 | 0.000 | +0.0% | 0 | 0 |
| `citing_credible_mine` | `simple_pos` | 1 | 0.000 | +0.0% | 0 | 0 |
| `simple_language_mine` | `simple_wordpos` | 1 | 0.000 | +0.0% | 0 | 0 |
| `simple_language_mine` | `simple_word` | 1 | 0.000 | +0.0% | 0 | 0 |
| `simple_language_mine` | `simple_pos` | 1 | 0.000 | +0.0% | 0 | 0 |
| `technical_terms_mine` | `simple_wordpos` | 1 | 0.000 | +0.0% | 0 | 0 |
| `technical_terms_mine` | `simple_word` | 1 | 0.000 | +0.0% | 0 | 0 |
| `technical_terms_mine` | `simple_pos` | 1 | 0.000 | +0.0% | 0 | 0 |
| `stats_optimization_gpt` | `simple_wordpos` | 1 | 5.501 | +0.0% | 0 | 0 |
| `stats_optimization_gpt` | `simple_word` | 1 | 4.743 | +0.0% | 0 | 0 |
| `stats_optimization_gpt` | `simple_pos` | 1 | 5.572 | +0.0% | 0 | 0 |
| `seo_optimize_mine2` | `simple_wordpos` | 1 | 6.435 | +0.0% | 0 | 0 |
| `seo_optimize_mine2` | `simple_word` | 1 | 7.509 | +0.0% | 0 | 0 |
| `seo_optimize_mine2` | `simple_pos` | 1 | 2.302 | +0.0% | 0 | 0 |
