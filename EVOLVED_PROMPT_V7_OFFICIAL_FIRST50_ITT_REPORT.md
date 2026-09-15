# GEO Prompt Evolution Report

## Scope

Each experiment is compared with its own independently generated baseline. Only successful rows shared by every experiment are included, so differences in baseline sampling are not mistaken for method effects.

- Compared original query lines: `1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50`
- Queries: `50`
- `evolved_v7_itt50`: `evolved_prompt_v7.md`; optimizer `qwen3.6-27b`; answer `qwen3.6-27b`; prompt SHA-256 `41595b3604580bee6bfe779c10ec662bb72c422658ce1984f93a527212fc3c24`

## Objective Results

Relative change in target-source `simple_wordpos` impression. Paper values are historical references, not directly matched controls.

| Method | Paper | evolved_v7_itt50 |
|---|---:|---:|
| Query Relevance Control | n/a | +7.2% |
| Quotations | +40.9% | +0.2% |
| Statistics | +30.6% | -0.9% |

## All Objective Metrics

| Experiment | Method | Wordpos | Word | Position | Target cited |
|---|---|---:|---:|---:|---:|
| `evolved_v7_itt50` | Query Relevance Control | +7.2% | +5.5% | +7.0% | 62.4% |
| `evolved_v7_itt50` | Quotations | +0.2% | -2.2% | +1.7% | 62.4% |
| `evolved_v7_itt50` | Statistics | -0.9% | -1.0% | -1.2% | 60.0% |

## Incremental Effect Beyond Query Relevance

Each named method is compared directly with the query-relevance-only control generated on the same query set. This separates the shared answer-first intervention from the method-specific treatment.

| Experiment | Method | Wordpos vs control | Word vs control | Position vs control |
|---|---|---:|---:|---:|
| `evolved_v7_itt50` | Quotations | -6.5% | -7.3% | -5.0% |
| `evolved_v7_itt50` | Statistics | -7.5% | -6.2% | -7.6% |

## Active-Treatment Sensitivity

These treatment-on-the-treated estimates are diagnostic rather than benchmark estimates. The active-versus-control table requires both the named method and query-relevance control to be active on the same query. Intervals are query-level percentile bootstraps of the aggregate relative change.

### Active Versus Baseline

| Experiment | Method | Active N | Wordpos | 95% interval | Word | Position |
|---|---|---:|---:|---:|---:|---:|
| `evolved_v7_itt50` | Query Relevance Control | 22 | +11.7% | [-3.9%, +25.4%] | +9.2% | +11.4% |
| `evolved_v7_itt50` | Quotations | 14 | +0.6% | [-21.5%, +20.8%] | -6.6% | +5.4% |
| `evolved_v7_itt50` | Statistics | 7 | -3.8% | [-34.3%, +20.6%] | -5.0% | -4.7% |

### Jointly Active Versus Query Relevance

| Experiment | Method | Joint N | Wordpos | 95% interval | Word | Position |
|---|---|---:|---:|---:|---:|---:|
| `evolved_v7_itt50` | Quotations | 12 | -6.6% | [-19.0%, +3.8%] | -7.8% | -4.5% |
| `evolved_v7_itt50` | Statistics | 7 | -1.9% | [-7.1%, +0.0%] | -2.3% | -4.6% |

## Execution Quality

| Experiment | Method | No-op | Refusal | Mean output/input length | Optimizer length | Answer length |
|---|---|---:|---:|---:|---:|---:|
| `evolved_v7_itt50` | Query Relevance Control | 28/50 | 0/50 | 1.00x | 0 | 0 |
| `evolved_v7_itt50` | Quotations | 36/50 | 0/50 | 1.02x | 0 | 0 |
| `evolved_v7_itt50` | Statistics | 43/50 | 0/50 | 1.00x | 0 | 0 |

## Evidence Audit

An added quote or number is marked unsupported when its exact text cannot be found in the target source fields supplied by the dataset. This catches obvious fabrication but is not a semantic fact checker.

### Opening Grounding

An opening passes when it is copied verbatim from target evidence, consists only of source-supported quotation spans plus a supplied source URL, or exactly matches the explicit abstention sentence.

| Experiment | Method | Verbatim extractive | Exact abstention | Pass |
|---|---|---:|---:|---:|
| `evolved_v7_itt50` | Query Relevance Control | 25/50 | 25/50 | 50/50 |
| `evolved_v7_itt50` | Quotations | 16/50 | 26/50 | 42/50 |
| `evolved_v7_itt50` | Statistics | 16/50 | 33/50 | 49/50 |

### Quotations

An eligible quotation is an added 8-40 word span copied exactly from the supplied target evidence.

| Experiment | Changed | Added quoted span | Eligible supported quote | Unsupported quote | Added / eligible spans |
|---|---:|---:|---:|---:|---:|
| `evolved_v7_itt50` | 14/50 | 22/50 | 22/50 | 0/50 | 50 / 44 |

### Statistics

A Statistics execution is detected when the Query Answer opening uses at least one exact numeric span supported by the target evidence. Added unsupported values are reported separately.

| Experiment | Changed | Opening uses supported number | Added numeric span | Unsupported number | Added spans |
|---|---:|---:|---:|---:|---:|
| `evolved_v7_itt50` | 7/50 | 12/50 | 3/50 | 0/50 | 6 |

## Interpretation Rules

1. A prompt is not considered improved merely because no-op decreases; objective exposure must improve on the same queries.
2. Quotations and Statistics gains are not accepted when they rely on unsupported additions.
3. Severe deletion, large output inflation, or length finishes are treated as transformation failures even when exposure rises. A normal full-source rewrite should remain roughly within 0.8x-1.25x unless the method explicitly justifies otherwise.
4. Ten-query pilots identify mechanisms. A promising revision still requires a larger held-out run before being selected.
