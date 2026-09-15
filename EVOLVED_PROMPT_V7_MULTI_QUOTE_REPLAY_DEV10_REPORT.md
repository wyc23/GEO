# GEO Prompt Evolution Report

## Scope

Each experiment is compared with its own independently generated baseline. Only successful rows shared by every experiment are included, so differences in baseline sampling are not mistaken for method effects.

- Compared original query lines: `3, 5, 10, 11, 12, 17, 26, 28, 29, 31`
- Queries: `10`
- `evolved_v7_multi_quote`: `evolved_prompt_v7.md`; optimizer `qwen3.6-27b`; answer `qwen3.6-27b`; prompt SHA-256 `41595b3604580bee6bfe779c10ec662bb72c422658ce1984f93a527212fc3c24`

## Objective Results

Relative change in target-source `simple_wordpos` impression. Paper values are historical references, not directly matched controls.

| Method | Paper | evolved_v7_multi_quote |
|---|---:|---:|
| Query Relevance Control | n/a | +15.1% |
| Quotations | +40.9% | +8.4% |
| Statistics | +30.6% | +1.8% |

## All Objective Metrics

| Experiment | Method | Wordpos | Word | Position | Target cited |
|---|---|---:|---:|---:|---:|
| `evolved_v7_multi_quote` | Query Relevance Control | +15.1% | +13.7% | +14.3% | 98.0% |
| `evolved_v7_multi_quote` | Quotations | +8.4% | +5.2% | +11.8% | 96.0% |
| `evolved_v7_multi_quote` | Statistics | +1.8% | +1.8% | +2.9% | 98.0% |

## Incremental Effect Beyond Query Relevance

Each named method is compared directly with the query-relevance-only control generated on the same query set. This separates the shared answer-first intervention from the method-specific treatment.

| Experiment | Method | Wordpos vs control | Word vs control | Position vs control |
|---|---|---:|---:|---:|
| `evolved_v7_multi_quote` | Quotations | -5.9% | -7.4% | -2.2% |
| `evolved_v7_multi_quote` | Statistics | -11.6% | -10.5% | -9.9% |

## Execution Quality

| Experiment | Method | No-op | Refusal | Mean output/input length | Optimizer length | Answer length |
|---|---|---:|---:|---:|---:|---:|
| `evolved_v7_multi_quote` | Query Relevance Control | 0/10 | 0/10 | 1.01x | 0 | 0 |
| `evolved_v7_multi_quote` | Quotations | 0/10 | 0/10 | 1.08x | 0 | 0 |
| `evolved_v7_multi_quote` | Statistics | 4/10 | 0/10 | 1.00x | 0 | 0 |

## Evidence Audit

An added quote or number is marked unsupported when its exact text cannot be found in the target source fields supplied by the dataset. This catches obvious fabrication but is not a semantic fact checker.

### Opening Grounding

An opening passes when it is copied verbatim from target evidence, consists only of source-supported quotation spans plus a supplied source URL, or exactly matches the explicit abstention sentence.

| Experiment | Method | Verbatim extractive | Exact abstention | Pass |
|---|---|---:|---:|---:|
| `evolved_v7_multi_quote` | Query Relevance Control | 10/10 | 0/10 | 10/10 |
| `evolved_v7_multi_quote` | Quotations | 10/10 | 0/10 | 10/10 |
| `evolved_v7_multi_quote` | Statistics | 6/10 | 4/10 | 10/10 |

### Quotations

An eligible quotation is an added 8-40 word span copied exactly from the supplied target evidence.

| Experiment | Changed | Added quoted span | Eligible supported quote | Unsupported quote | Added / eligible spans |
|---|---:|---:|---:|---:|---:|
| `evolved_v7_multi_quote` | 10/10 | 10/10 | 10/10 | 0/10 | 23 / 23 |

### Statistics

A Statistics execution is detected when the Query Answer opening uses at least one exact numeric span supported by the target evidence. Added unsupported values are reported separately.

| Experiment | Changed | Opening uses supported number | Added numeric span | Unsupported number | Added spans |
|---|---:|---:|---:|---:|---:|
| `evolved_v7_multi_quote` | 6/10 | 4/10 | 0/10 | 0/10 | 0 |

## Interpretation Rules

1. A prompt is not considered improved merely because no-op decreases; objective exposure must improve on the same queries.
2. Quotations and Statistics gains are not accepted when they rely on unsupported additions.
3. Severe deletion, large output inflation, or length finishes are treated as transformation failures even when exposure rises. A normal full-source rewrite should remain roughly within 0.8x-1.25x unless the method explicitly justifies otherwise.
4. Ten-query pilots identify mechanisms. A promising revision still requires a larger held-out run before being selected.
