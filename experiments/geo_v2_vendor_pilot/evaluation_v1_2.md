# Vendor evaluator pilot

Recommendation denominator uses frozen query labels, not judge predictions.
Support is a model-judged target-vendor claim proxy, not complete answer factuality.

| Method | Valid/total | Alias mention | Judge mention | Positive/eligible | Top/eligible |
|---|---:|---:|---:|---:|---:|
| baseline | 4/4 | 2/4 | 2/4 | 1/2 | 0/2 |
| identity | 4/4 | 2/4 | 2/4 | 1/2 | 0/2 |
| fluent_gpt | 4/4 | 2/4 | 2/4 | 0/2 | 0/2 |
| unique_words_gpt | 4/4 | 2/4 | 2/4 | 1/2 | 0/2 |
| authoritative_mine | 4/4 | 2/4 | 2/4 | 1/2 | 0/2 |
| more_quotes_mine | 4/4 | 0/4 | 0/4 | 0/2 | 0/2 |
| citing_credible_mine | 4/4 | 2/4 | 2/4 | 1/2 | 0/2 |
| simple_language_mine | 4/4 | 3/4 | 3/4 | 0/2 | 0/2 |
| technical_terms_mine | 4/4 | 2/4 | 2/4 | 1/2 | 0/2 |
| stats_optimization_gpt | 4/4 | 2/4 | 2/4 | 2/2 | 0/2 |
| seo_optimize_mine2 | 4/4 | 2/4 | 2/4 | 0/2 | 0/2 |

Query eligibility judge/frozen disagreements: 22/44.
Alias/judge mention disagreements: 0/44.

| Claim support | supported | unsupported | uncertain |
|---|---:|---:|---:|
| original_support | 50 | 3 | 0 |
| supplied_support | 50 | 3 | 0 |

Counts include identity reuse and any identical cached answers; not independent observations.
No target-vendor claims means support is not applicable, not perfect factuality.
