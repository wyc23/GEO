# Improve Execution Audit - Final Reviewed Results

- Improve model and judge model: qwen3.6-27b on ht-3
- Audited outputs: 1998
- First pass: full-text LLM instruction-following audit at temperature 0.
- Conflict review: 85 first-pass fails without deterministic failure evidence were judged again with explicit meta-wrapper rules.
- Final labels: pass = correctly followed; partial = target change present but incomplete/constraint violation; fail = absent, no-op, refusal, wrong task, or content corruption.

## Overall

- Pass: 1590 (79.6%)
- Partial: 207 (10.4%)
- Fail: 201 (10.1%)
- Not fully correct (partial + fail): 408 (20.4%)

## Combined by Method

| Method | N | Pass | Partial | Fail | Not fully correct |
|---|---:|---:|---:|---:|---:|
| authoritative_mine | 222 | 206 | 11 | 5 | 7.2% |
| citing_credible_mine | 222 | 134 | 73 | 15 | 39.6% |
| fluent_gpt | 222 | 176 | 44 | 2 | 20.7% |
| more_quotes_mine | 222 | 83 | 12 | 127 | 62.6% |
| seo_optimize_mine2 | 222 | 205 | 14 | 3 | 7.7% |
| simple_language_mine | 222 | 191 | 19 | 12 | 14.0% |
| stats_optimization_gpt | 222 | 218 | 2 | 2 | 1.8% |
| technical_terms_mine | 222 | 168 | 22 | 32 | 24.3% |
| unique_words_gpt | 222 | 209 | 10 | 3 | 5.9% |

## By Dataset and Method

| Dataset | Method | N | Pass | Partial | Fail | Not fully correct |
|---|---|---:|---:|---:|---:|---:|
| B2B | authoritative_mine | 100 | 91 | 7 | 2 | 9.0% |
| B2B | citing_credible_mine | 100 | 67 | 27 | 6 | 33.0% |
| B2B | fluent_gpt | 100 | 77 | 21 | 2 | 23.0% |
| B2B | more_quotes_mine | 100 | 42 | 7 | 51 | 58.0% |
| B2B | seo_optimize_mine2 | 100 | 90 | 7 | 3 | 10.0% |
| B2B | simple_language_mine | 100 | 87 | 9 | 4 | 13.0% |
| B2B | stats_optimization_gpt | 100 | 98 | 0 | 2 | 2.0% |
| B2B | technical_terms_mine | 100 | 71 | 14 | 15 | 29.0% |
| B2B | unique_words_gpt | 100 | 94 | 4 | 2 | 6.0% |
| B2C | authoritative_mine | 122 | 115 | 4 | 3 | 5.7% |
| B2C | citing_credible_mine | 122 | 67 | 46 | 9 | 45.1% |
| B2C | fluent_gpt | 122 | 99 | 23 | 0 | 18.9% |
| B2C | more_quotes_mine | 122 | 41 | 5 | 76 | 66.4% |
| B2C | seo_optimize_mine2 | 122 | 115 | 7 | 0 | 5.7% |
| B2C | simple_language_mine | 122 | 104 | 10 | 8 | 14.8% |
| B2C | stats_optimization_gpt | 122 | 120 | 2 | 0 | 1.6% |
| B2C | technical_terms_mine | 122 | 97 | 8 | 17 | 20.5% |
| B2C | unique_words_gpt | 122 | 115 | 6 | 1 | 5.7% |

## Issues

| Issue | Count | Rate |
|---|---:|---:|
| none | 1590 | 79.6% |
| no_change | 185 | 9.3% |
| meta_wrapper | 53 | 2.7% |
| content_loss | 46 | 2.3% |
| other | 30 | 1.5% |
| length_structure | 27 | 1.4% |
| partial | 27 | 1.4% |
| parser_truncation | 20 | 1.0% |
| refusal | 16 | 0.8% |
| no_meaningful_change | 2 | 0.1% |
| length_structure_violation | 1 | 0.1% |
| wrong_task | 1 | 0.1% |

## Interpretation Notes

- This is an instruction-following audit, not an evaluation of whether the method improves GEO exposure.
- The same model family generated and judged the transformations, so results may contain self-judging bias.
- partial + fail is the operational estimate of outputs that were not fully correctly executed.
- Deterministic checks remain the conservative lower bound; LLM judgments add semantic coverage for style methods.
