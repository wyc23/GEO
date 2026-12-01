# Improve Execution Audit

- Judge model: `qwen3.6-27b`
- Audited improve outputs: 1998
- Labels: `pass` = followed; `partial` = incomplete/constraint violation; `fail` = absent, refusal, unchanged, or corrupted.

## Results by Dataset and Method

| Dataset | Method | N | Pass | Partial | Fail | Not fully correct |
|---|---|---:|---:|---:|---:|---:|
| B2B | `authoritative_mine` | 100 | 91 | 7 | 2 | 9.0% |
| B2B | `citing_credible_mine` | 100 | 67 | 27 | 6 | 33.0% |
| B2B | `fluent_gpt` | 100 | 77 | 3 | 20 | 23.0% |
| B2B | `more_quotes_mine` | 100 | 42 | 2 | 56 | 58.0% |
| B2B | `seo_optimize_mine2` | 100 | 90 | 1 | 9 | 10.0% |
| B2B | `simple_language_mine` | 100 | 87 | 9 | 4 | 13.0% |
| B2B | `stats_optimization_gpt` | 100 | 98 | 0 | 2 | 2.0% |
| B2B | `technical_terms_mine` | 100 | 71 | 14 | 15 | 29.0% |
| B2B | `unique_words_gpt` | 100 | 94 | 1 | 5 | 6.0% |
| B2C | `authoritative_mine` | 122 | 115 | 4 | 3 | 5.7% |
| B2C | `citing_credible_mine` | 122 | 67 | 46 | 9 | 45.1% |
| B2C | `fluent_gpt` | 122 | 99 | 7 | 16 | 18.9% |
| B2C | `more_quotes_mine` | 122 | 41 | 5 | 76 | 66.4% |
| B2C | `seo_optimize_mine2` | 122 | 115 | 6 | 1 | 5.7% |
| B2C | `simple_language_mine` | 122 | 104 | 10 | 8 | 14.8% |
| B2C | `stats_optimization_gpt` | 122 | 120 | 2 | 0 | 1.6% |
| B2C | `technical_terms_mine` | 122 | 97 | 9 | 16 | 20.5% |
| B2C | `unique_words_gpt` | 122 | 115 | 2 | 5 | 5.7% |

## Overall

- Pass: 1590 (79.6%)
- Partial: 155 (7.8%)
- Fail: 253 (12.7%)
- Not fully correct: 408 (20.4%)

## Issues

| Issue | Count | Rate |
|---|---:|---:|
| `none` | 1590 | 79.6% |
| `no_change` | 185 | 9.3% |
| `content_loss` | 46 | 2.3% |
| `other` | 37 | 1.9% |
| `refusal` | 35 | 1.8% |
| `parser_truncation` | 32 | 1.6% |
| `length_structure` | 27 | 1.4% |
| `partial` | 27 | 1.4% |
| `wrong_task` | 11 | 0.6% |
| `unsupported_additions` | 5 | 0.3% |
| `no_meaningful_change` | 2 | 0.1% |
| `length_structure_violation` | 1 | 0.1% |
