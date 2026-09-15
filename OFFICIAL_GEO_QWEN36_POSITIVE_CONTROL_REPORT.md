# Official GEO Verified Positive-Control Experiment

## Conclusion

The positive control passes. Prepending verified, query-relevant evidence increases target-source position-adjusted word-count impression by +21.2% at temperature 0.5 and +20.0% at temperature 0.7. The corresponding gains over the similar-length low-relevance control are +21.7% and +20.5%. This shows that the Qwen answer and official scoring pipeline can detect a strong, factual source intervention; query repetition and added length alone do not explain the gain.

The near-identical effects at temperatures 0.5 and 0.7 also show that the public-code/paper temperature discrepancy is not the main cause of the earlier reproduction gap. The remaining gap is primarily attributable to what the improvement methods add, their no-op rate, and the answer model's method-specific citation preferences.

## Design

- Official GEO-Bench queries: 25 (5 per target source rank)
- Answer model: `qwen3.6-27b`
- Answer temperatures: 0.5, 0.7
- Answers per query and condition: 5
- Answer prompt and three objective metrics: pinned official GEO implementation
- Evidence extraction: exact-substring constrained; every saved passage is verified against target raw text

Conditions:

- `baseline`: unchanged target source.
- `query_header`: prepends only the exact query.
- `low_relevance_evidence`: prepends the query and similar-length low-overlap passages copied from the target raw source.
- `verified_relevant_evidence`: prepends the query and the most relevant passages copied from the same raw source.

## Results

Relative changes use each temperature's independently generated baseline. The main causal comparison is verified relevant evidence versus low-relevance evidence, because both add a query header and copied source text.

| Temp | Condition | Absolute wordpos | vs baseline | vs low evidence | Target cited |
|---:|---|---:|---:|---:|---:|
| 0.5 | `baseline` | 14.679 | +0.0% | n/a | 61.6% |
| 0.5 | `query_header` | 15.159 | +3.3% | +3.7% | 56.8% |
| 0.5 | `low_relevance_evidence` | 14.618 | -0.4% | +0.0% | 56.8% |
| 0.5 | `verified_relevant_evidence` | 17.786 | +21.2% | +21.7% | 69.6% |
| 0.7 | `baseline` | 14.445 | +0.0% | n/a | 58.4% |
| 0.7 | `query_header` | 15.453 | +7.0% | +7.4% | 56.0% |
| 0.7 | `low_relevance_evidence` | 14.388 | -0.4% | +0.0% | 56.0% |
| 0.7 | `verified_relevant_evidence` | 17.341 | +20.0% | +20.5% | 67.2% |

## Metric Consistency

| Temp | Metric | Verified absolute | vs baseline | vs low evidence |
|---:|---|---:|---:|---:|
| 0.5 | `simple_wordpos` | 17.786 | +21.2% | +21.7% |
| 0.5 | `simple_word` | 17.430 | +18.4% | +18.9% |
| 0.5 | `simple_pos` | 18.117 | +20.7% | +23.0% |
| 0.7 | `simple_wordpos` | 17.341 | +20.0% | +20.5% |
| 0.7 | `simple_word` | 17.595 | +19.7% | +20.8% |
| 0.7 | `simple_pos` | 17.649 | +17.5% | +17.5% |

## Bootstrap Uncertainty

Query-level percentile bootstrap intervals measure sampling uncertainty across the rank-stratified queries.

| Temp | Comparison | Relative change | 95% interval |
|---:|---|---:|---:|
| 0.5 | `verified_relevant_evidence` vs `baseline` | +21.2% | [+7.9%, +41.8%] |
| 0.5 | `verified_relevant_evidence` vs `low_relevance_evidence` | +21.7% | [+5.7%, +52.7%] |
| 0.5 | `query_header` vs `baseline` | +3.3% | [-12.4%, +21.5%] |
| 0.7 | `verified_relevant_evidence` vs `baseline` | +20.0% | [+1.1%, +48.1%] |
| 0.7 | `verified_relevant_evidence` vs `low_relevance_evidence` | +20.5% | [+0.2%, +53.1%] |
| 0.7 | `query_header` vs `baseline` | +7.0% | [-5.8%, +20.7%] |

## Extraction Sensitivity

This sensitivity analysis excludes lexical fallbacks and any conservative low-relevance control that overlaps a verified passage.

| Temp | N | Verified vs baseline | Verified vs low evidence |
|---:|---:|---:|---:|
| 0.5 | 21 | +20.8% | +21.3% |
| 0.7 | 21 | +17.2% | +18.2% |

## By Target Rank

| Temp | Rank | N | Verified vs baseline | Verified vs low evidence |
|---:|---:|---:|---:|---:|
| 0.5 | 1 | 5 | +13.1% | +9.2% |
| 0.5 | 2 | 5 | +26.5% | +29.2% |
| 0.5 | 3 | 5 | +7.2% | +29.5% |
| 0.5 | 4 | 5 | +78.8% | +66.5% |
| 0.5 | 5 | 5 | +0.2% | -8.3% |
| 0.7 | 1 | 5 | +10.8% | -13.8% |
| 0.7 | 2 | 5 | +20.1% | +17.1% |
| 0.7 | 3 | 5 | +15.7% | +19.2% |
| 0.7 | 4 | 5 | +20.7% | +47.0% |
| 0.7 | 5 | 5 | +32.8% | +51.8% |

## Integrity

- Completed queries: 25/25
- Lexical extraction fallbacks: 4/25
- Conservative low controls overlapping verified passages: 3/25
- Mean verified evidence characters: 344.9
- Mean low-relevance evidence characters: 361.8
- Verified evidence characters already present in cleaned source: 52.5%
- Extra API attempts: 0
- Extraction length finishes: 0
- Answer length finishes: 0
- Wall time: 13.3 minutes

Every `verified_passage` and `low_relevance_passage` in the JSONL is an exact substring of the selected target source's raw text. Scores were computed directly by the pinned official citation parser and metric functions.
