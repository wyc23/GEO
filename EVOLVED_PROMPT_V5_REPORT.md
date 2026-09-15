# GEO Prompt Evolution Report

## Scope

Each experiment is compared with its own independently generated baseline. Only successful rows shared by every experiment are included, so differences in baseline sampling are not mistaken for method effects.

- Compared query lines: `1, 2, 3`
- Queries: `3`
- `evolved_v5`: `evolved_prompt_v4.md`; optimizer `qwen3.6-27b`; answer `qwen3.6-27b`; prompt SHA-256 `43dce1f0c74226c1218b5d241e221d1e889d32a9d088f74ac6cee8c7054f40a4`

## Objective Results

Relative change in target-source `simple_wordpos` impression. Paper values are historical references, not directly matched controls.

| Method | Paper | evolved_v5 |
|---|---:|---:|
| Query Relevance Control | n/a | -25.0% |
| Quotations | +40.9% | -17.7% |
| Statistics | +30.6% | -25.0% |

## All Objective Metrics

| Experiment | Method | Wordpos | Word | Position | Target cited |
|---|---|---:|---:|---:|---:|
| `evolved_v5` | Query Relevance Control | -25.0% | -28.9% | -26.1% | 40.0% |
| `evolved_v5` | Quotations | -17.7% | -21.0% | -15.4% | 40.0% |
| `evolved_v5` | Statistics | -25.0% | -28.9% | -26.1% | 40.0% |

## Incremental Effect Beyond Query Relevance

Each named method is compared directly with the query-relevance-only control generated on the same query set. This separates the shared answer-first intervention from the method-specific treatment.

| Experiment | Method | Wordpos vs control | Word vs control | Position vs control |
|---|---|---:|---:|---:|
| `evolved_v5` | Quotations | +9.7% | +11.0% | +14.5% |
| `evolved_v5` | Statistics | +0.0% | +0.0% | +0.0% |

## Execution Quality

| Experiment | Method | No-op | Refusal | Mean output/input length | Optimizer length | Answer length |
|---|---|---:|---:|---:|---:|---:|
| `evolved_v5` | Query Relevance Control | 2/3 | 0/3 | 1.01x | 0 | 0 |
| `evolved_v5` | Quotations | 2/3 | 0/3 | 1.01x | 0 | 0 |
| `evolved_v5` | Statistics | 2/3 | 0/3 | 1.01x | 0 | 0 |

## Evidence Audit

An added quote or number is marked unsupported when its exact text cannot be found in the target source fields supplied by the dataset. This catches obvious fabrication but is not a semantic fact checker.

### Opening Grounding

An opening passes when its complete first paragraph is copied verbatim from target evidence or exactly matches the explicit abstention sentence.

| Experiment | Method | Verbatim extractive | Exact abstention | Pass |
|---|---|---:|---:|---:|
| `evolved_v5` | Query Relevance Control | 1/3 | 2/3 | 3/3 |
| `evolved_v5` | Quotations | 0/3 | 2/3 | 2/3 |
| `evolved_v5` | Statistics | 1/3 | 2/3 | 3/3 |

### Quotations

An eligible quotation is an added 8-40 word span copied exactly from the supplied target evidence.

| Experiment | Changed | Added quoted span | Eligible supported quote | Unsupported quote | Added / eligible spans |
|---|---:|---:|---:|---:|---:|
| `evolved_v5` | 1/3 | 1/3 | 1/3 | 0/3 | 1 / 1 |

### Statistics

A Statistics execution is detected when the Query Answer opening uses at least one exact numeric span supported by the target evidence. Added unsupported values are reported separately.

| Experiment | Changed | Opening uses supported number | Added numeric span | Unsupported number | Added spans |
|---|---:|---:|---:|---:|---:|
| `evolved_v5` | 1/3 | 1/3 | 0/3 | 0/3 | 0 |

## Interpretation Rules

1. A prompt is not considered improved merely because no-op decreases; objective exposure must improve on the same queries.
2. Quotations and Statistics gains are not accepted when they rely on unsupported additions.
3. Severe deletion, large output inflation, or length finishes are treated as transformation failures even when exposure rises. A normal full-source rewrite should remain roughly within 0.8x-1.25x unless the method explicitly justifies otherwise.
4. Ten-query pilots identify mechanisms. A promising revision still requires a larger held-out run before being selected.
