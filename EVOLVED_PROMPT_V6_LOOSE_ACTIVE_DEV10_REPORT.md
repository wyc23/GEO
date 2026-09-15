# GEO Prompt Evolution Report

## Scope

Each experiment is compared with its own independently generated baseline. Only successful rows shared by every experiment are included, so differences in baseline sampling are not mistaken for method effects.

- Compared query lines: `1, 2, 3, 4, 5, 6, 7, 8, 9, 10`
- Queries: `10`
- `evolved_v6_loose`: `evolved_prompt_v4.md`; optimizer `qwen3.6-27b`; answer `qwen3.6-27b`; prompt SHA-256 `43dce1f0c74226c1218b5d241e221d1e889d32a9d088f74ac6cee8c7054f40a4`

## Objective Results

Relative change in target-source `simple_wordpos` impression. Paper values are historical references, not directly matched controls.

| Method | Paper | evolved_v6_loose |
|---|---:|---:|
| Query Relevance Control | n/a | -2.8% |
| Quotations | +40.9% | -15.4% |
| Statistics | +30.6% | -7.0% |

## All Objective Metrics

| Experiment | Method | Wordpos | Word | Position | Target cited |
|---|---|---:|---:|---:|---:|
| `evolved_v6_loose` | Query Relevance Control | -2.8% | -4.1% | -6.1% | 100.0% |
| `evolved_v6_loose` | Quotations | -15.4% | -12.4% | -14.3% | 96.0% |
| `evolved_v6_loose` | Statistics | -7.0% | -5.0% | -10.4% | 100.0% |

## Incremental Effect Beyond Query Relevance

Each named method is compared directly with the query-relevance-only control generated on the same query set. This separates the shared answer-first intervention from the method-specific treatment.

| Experiment | Method | Wordpos vs control | Word vs control | Position vs control |
|---|---|---:|---:|---:|
| `evolved_v6_loose` | Quotations | -13.0% | -8.7% | -8.7% |
| `evolved_v6_loose` | Statistics | -4.4% | -0.9% | -4.6% |

## Execution Quality

| Experiment | Method | No-op | Refusal | Mean output/input length | Optimizer length | Answer length |
|---|---|---:|---:|---:|---:|---:|
| `evolved_v6_loose` | Query Relevance Control | 0/10 | 0/10 | 1.01x | 0 | 0 |
| `evolved_v6_loose` | Quotations | 0/10 | 0/10 | 1.08x | 0 | 0 |
| `evolved_v6_loose` | Statistics | 3/10 | 0/10 | 1.01x | 0 | 0 |

## Evidence Audit

An added quote or number is marked unsupported when its exact text cannot be found in the target source fields supplied by the dataset. This catches obvious fabrication but is not a semantic fact checker.

### Opening Grounding

An opening passes when its complete first paragraph is copied verbatim from target evidence or exactly matches the explicit abstention sentence.

| Experiment | Method | Verbatim extractive | Exact abstention | Pass |
|---|---|---:|---:|---:|
| `evolved_v6_loose` | Query Relevance Control | 10/10 | 0/10 | 10/10 |
| `evolved_v6_loose` | Quotations | 5/10 | 0/10 | 5/10 |
| `evolved_v6_loose` | Statistics | 7/10 | 3/10 | 10/10 |

### Quotations

An eligible quotation is an added 8-40 word span copied exactly from the supplied target evidence.

| Experiment | Changed | Added quoted span | Eligible supported quote | Unsupported quote | Added / eligible spans |
|---|---:|---:|---:|---:|---:|
| `evolved_v6_loose` | 10/10 | 9/10 | 8/10 | 0/10 | 9 / 8 |

### Statistics

A Statistics execution is detected when the Query Answer opening uses at least one exact numeric span supported by the target evidence. Added unsupported values are reported separately.

| Experiment | Changed | Opening uses supported number | Added numeric span | Unsupported number | Added spans |
|---|---:|---:|---:|---:|---:|
| `evolved_v6_loose` | 7/10 | 4/10 | 0/10 | 0/10 | 0 |

## Interpretation Rules

1. A prompt is not considered improved merely because no-op decreases; objective exposure must improve on the same queries.
2. Quotations and Statistics gains are not accepted when they rely on unsupported additions.
3. Severe deletion, large output inflation, or length finishes are treated as transformation failures even when exposure rises. A normal full-source rewrite should remain roughly within 0.8x-1.25x unless the method explicitly justifies otherwise.
4. Ten-query pilots identify mechanisms. A promising revision still requires a larger held-out run before being selected.
