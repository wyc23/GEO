# vLLM Qwen3.6 Dataset Diagnostics Summary

- Completed valid records: 122
- Skipped invalid records: 38
- Failed method answers: 38
- Failed metric entries: 114

## Mean Target Improvement

| Method | Metric | N | Mean | Positive Rate |
|---|---|---:|---:|---:|
| `identity` | `simple_wordpos` | 116 | -0.000153 | 0.371 |
| `identity` | `simple_word` | 116 | -0.000671 | 0.353 |
| `identity` | `simple_pos` | 116 | -0.005525 | 0.336 |
| `fluent_gpt` | `simple_wordpos` | 113 | 0.012175 | 0.398 |
| `fluent_gpt` | `simple_word` | 113 | 0.010523 | 0.416 |
| `fluent_gpt` | `simple_pos` | 113 | 0.011073 | 0.407 |
| `unique_words_gpt` | `simple_wordpos` | 114 | -0.001022 | 0.404 |
| `unique_words_gpt` | `simple_word` | 114 | 0.000516 | 0.386 |
| `unique_words_gpt` | `simple_pos` | 114 | -0.000442 | 0.368 |
| `authoritative_mine` | `simple_wordpos` | 114 | 0.001925 | 0.412 |
| `authoritative_mine` | `simple_word` | 114 | 0.002676 | 0.421 |
| `authoritative_mine` | `simple_pos` | 114 | 0.001625 | 0.395 |
| `more_quotes_mine` | `simple_wordpos` | 115 | -0.004895 | 0.348 |
| `more_quotes_mine` | `simple_word` | 115 | -0.007026 | 0.348 |
| `more_quotes_mine` | `simple_pos` | 115 | -0.006327 | 0.339 |
| `citing_credible_mine` | `simple_wordpos` | 116 | 0.000793 | 0.397 |
| `citing_credible_mine` | `simple_word` | 116 | -0.001714 | 0.388 |
| `citing_credible_mine` | `simple_pos` | 116 | -0.002546 | 0.371 |
| `simple_language_mine` | `simple_wordpos` | 113 | -0.003611 | 0.336 |
| `simple_language_mine` | `simple_word` | 113 | -0.001802 | 0.354 |
| `simple_language_mine` | `simple_pos` | 113 | -0.001578 | 0.372 |
| `technical_terms_mine` | `simple_wordpos` | 117 | -0.006109 | 0.393 |
| `technical_terms_mine` | `simple_word` | 117 | -0.005715 | 0.325 |
| `technical_terms_mine` | `simple_pos` | 117 | -0.005587 | 0.385 |
| `stats_optimization_gpt` | `simple_wordpos` | 113 | 0.015209 | 0.451 |
| `stats_optimization_gpt` | `simple_word` | 113 | 0.013182 | 0.434 |
| `stats_optimization_gpt` | `simple_pos` | 113 | 0.014937 | 0.478 |
| `seo_optimize_mine2` | `simple_wordpos` | 114 | -0.004450 | 0.368 |
| `seo_optimize_mine2` | `simple_word` | 114 | -0.005056 | 0.377 |
| `seo_optimize_mine2` | `simple_pos` | 114 | -0.005491 | 0.368 |

## Failed Method Answers

| Line | Method | Error |
|---:|---|---|
| 4 | `authoritative_mine` | `missing_or_invalid_citations` |
| 6 | `citing_credible_mine` | `missing_or_invalid_citations` |
| 9 | `fluent_gpt` | `missing_or_invalid_citations` |
| 9 | `more_quotes_mine` | `missing_or_invalid_citations` |
| 9 | `seo_optimize_mine2` | `missing_or_invalid_citations` |
| 17 | `authoritative_mine` | `missing_or_invalid_citations` |
| 18 | `fluent_gpt` | `missing_or_invalid_citations` |
| 18 | `unique_words_gpt` | `missing_or_invalid_citations` |
| 18 | `seo_optimize_mine2` | `missing_or_invalid_citations` |
| 22 | `authoritative_mine` | `missing_or_invalid_citations` |
| 35 | `simple_language_mine` | `missing_or_invalid_citations` |
| 39 | `authoritative_mine` | `missing_or_invalid_citations` |
| 39 | `stats_optimization_gpt` | `missing_or_invalid_citations` |
| 42 | `stats_optimization_gpt` | `missing_or_invalid_citations` |
| 43 | `identity` | `missing_or_invalid_citations` |
| 46 | `more_quotes_mine` | `missing_or_invalid_citations` |
| 52 | `seo_optimize_mine2` | `missing_or_invalid_citations` |
| 58 | `more_quotes_mine` | `missing_or_invalid_citations` |
| 58 | `simple_language_mine` | `missing_or_invalid_citations` |
| 58 | `seo_optimize_mine2` | `missing_or_invalid_citations` |
| 62 | `simple_language_mine` | `missing_or_invalid_citations` |
| 69 | `fluent_gpt` | `missing_or_invalid_citations` |
| 69 | `unique_words_gpt` | `missing_or_invalid_citations` |
| 69 | `citing_credible_mine` | `missing_or_invalid_citations` |
| 78 | `simple_language_mine` | `missing_or_invalid_citations` |
| 86 | `unique_words_gpt` | `missing_or_invalid_citations` |
| 86 | `simple_language_mine` | `missing_or_invalid_citations` |
| 87 | `technical_terms_mine` | `missing_or_invalid_citations` |
| 87 | `stats_optimization_gpt` | `missing_or_invalid_citations` |
| 87 | `seo_optimize_mine2` | `missing_or_invalid_citations` |
| 101 | `fluent_gpt` | `missing_or_invalid_citations` |
| 109 | `simple_language_mine` | `missing_or_invalid_citations` |
| 119 | `more_quotes_mine` | `missing_or_invalid_citations` |
| 120 | `fluent_gpt` | `missing_or_invalid_citations` |
| 120 | `stats_optimization_gpt` | `missing_or_invalid_citations` |
| 129 | `stats_optimization_gpt` | `missing_or_invalid_citations` |
| 145 | `unique_words_gpt` | `missing_or_invalid_citations` |
| 156 | `identity` | `missing_or_invalid_citations` |
