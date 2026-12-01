# GEO Prompt Evolution Report

## Validity

**Rejected.** All three rows violate the official GEO answer-cache semantics: byte-identical answer prompts were independently sampled and received different answers/scores. The apparent method gains below are retained only as diagnostic output and are not valid treatment-effect estimates. See `EVOLVED_PROMPT_V4_VALIDATION.md`.

## Scope

Each experiment is compared with its own independently generated baseline. Only successful rows shared by every experiment are included, so differences in baseline sampling are not mistaken for method effects.

- Compared query lines: `1, 2, 3`
- Queries: `3`
- `refined_v0`: `refined_prompt.md`; optimizer `qwen3.6-27b`; answer `qwen3.6-27b`; prompt SHA-256 `4ee4dfa631e801b21812381926a1df7887c28e7376b1dab00ddaa7c1650bb543`
- `evolved_v4`: `evolved_prompt_v4.md`; optimizer `qwen3.6-27b`; answer `qwen3.6-27b`; prompt SHA-256 `43dce1f0c74226c1218b5d241e221d1e889d32a9d088f74ac6cee8c7054f40a4`

## Objective Results

Relative change in target-source `simple_wordpos` impression. Paper values are historical references, not directly matched controls.

| Method | Paper | refined_v0 | evolved_v4 |
|---|---:|---:|---:|
| Query Relevance Control | n/a | n/a | +22.2% |
| Fluency | +28.0% | -29.7% | n/a |
| Unique Words | +6.2% | -17.7% | n/a |
| Authoritative | +10.4% | -29.3% | n/a |
| Quotations | +40.9% | +3.9% | +53.1% |
| Cite Sources | +27.5% | +9.0% | n/a |
| Simple Writing | +14.0% | -30.6% | n/a |
| Technical Terms | +17.6% | -32.4% | n/a |
| Statistics | +30.6% | +3.6% | +10.0% |
| SEO | -8.3% | -1.7% | n/a |

## All Objective Metrics

| Experiment | Method | Wordpos | Word | Position | Target cited |
|---|---|---:|---:|---:|---:|
| `refined_v0` | Fluency | -29.7% | -35.4% | -20.3% | 33.3% |
| `refined_v0` | Unique Words | -17.7% | -22.3% | -9.9% | 33.3% |
| `refined_v0` | Authoritative | -29.3% | -32.4% | -11.6% | 40.0% |
| `refined_v0` | Quotations | +3.9% | +1.2% | +1.5% | 53.3% |
| `refined_v0` | Cite Sources | +9.0% | +9.3% | +4.8% | 53.3% |
| `refined_v0` | Simple Writing | -30.6% | -31.2% | -24.4% | 40.0% |
| `refined_v0` | Technical Terms | -32.4% | -34.9% | -19.9% | 33.3% |
| `refined_v0` | Statistics | +3.6% | +0.6% | +1.5% | 53.3% |
| `refined_v0` | SEO | -1.7% | -0.4% | +1.2% | 53.3% |
| `evolved_v4` | Query Relevance Control | +22.2% | +34.2% | +11.6% | 40.0% |
| `evolved_v4` | Quotations | +53.1% | +85.7% | +40.9% | 46.7% |
| `evolved_v4` | Statistics | +10.0% | +12.4% | +2.4% | 33.3% |

## Incremental Effect Beyond Query Relevance

Each named method is compared directly with the query-relevance-only control generated on the same query set. This separates the shared answer-first intervention from the method-specific treatment.

| Experiment | Method | Wordpos vs control | Word vs control | Position vs control |
|---|---|---:|---:|---:|
| `evolved_v4` | Quotations | +25.3% | +38.4% | +26.3% |
| `evolved_v4` | Statistics | -10.0% | -16.2% | -8.2% |

## Execution Quality

| Experiment | Method | No-op | Refusal | Mean output/input length | Optimizer length | Answer length |
|---|---|---:|---:|---:|---:|---:|
| `refined_v0` | Fluency | 0/3 | 0/3 | 0.96x | 0 | 0 |
| `refined_v0` | Unique Words | 0/3 | 0/3 | 0.91x | 0 | 0 |
| `refined_v0` | Authoritative | 0/3 | 0/3 | 0.87x | 0 | 0 |
| `refined_v0` | Quotations | 2/3 | 0/3 | 1.03x | 0 | 0 |
| `refined_v0` | Cite Sources | 1/3 | 0/3 | 1.03x | 0 | 0 |
| `refined_v0` | Simple Writing | 0/3 | 0/3 | 0.79x | 0 | 0 |
| `refined_v0` | Technical Terms | 0/3 | 0/3 | 0.89x | 0 | 0 |
| `refined_v0` | Statistics | 1/3 | 0/3 | 1.04x | 0 | 0 |
| `refined_v0` | SEO | 2/3 | 0/3 | 1.00x | 0 | 0 |
| `evolved_v4` | Query Relevance Control | 0/3 | 0/3 | 1.01x | 0 | 0 |
| `evolved_v4` | Quotations | 0/3 | 0/3 | 1.02x | 0 | 0 |
| `evolved_v4` | Statistics | 0/3 | 0/3 | 1.01x | 0 | 0 |

## Evidence Audit

An added quote or number is marked unsupported when its exact text cannot be found in the target source fields supplied by the dataset. This catches obvious fabrication but is not a semantic fact checker.

### Opening Grounding

An opening passes when its complete first paragraph is copied verbatim from target evidence or exactly matches the explicit abstention sentence.

| Experiment | Method | Verbatim extractive | Exact abstention | Pass |
|---|---|---:|---:|---:|
| `refined_v0` | Fluency | 0/3 | 0/3 | 0/3 |
| `refined_v0` | Unique Words | 1/3 | 0/3 | 1/3 |
| `refined_v0` | Authoritative | 1/3 | 0/3 | 1/3 |
| `refined_v0` | Quotations | 3/3 | 0/3 | 3/3 |
| `refined_v0` | Cite Sources | 2/3 | 0/3 | 2/3 |
| `refined_v0` | Simple Writing | 1/3 | 0/3 | 1/3 |
| `refined_v0` | Technical Terms | 0/3 | 0/3 | 0/3 |
| `refined_v0` | Statistics | 2/3 | 0/3 | 2/3 |
| `refined_v0` | SEO | 2/3 | 0/3 | 2/3 |
| `evolved_v4` | Query Relevance Control | 1/3 | 2/3 | 3/3 |
| `evolved_v4` | Quotations | 0/3 | 2/3 | 2/3 |
| `evolved_v4` | Statistics | 1/3 | 2/3 | 3/3 |

### Quotations

An eligible quotation is an added 8-40 word span copied exactly from the supplied target evidence.

| Experiment | Changed | Added quoted span | Eligible supported quote | Unsupported quote | Added / eligible spans |
|---|---:|---:|---:|---:|---:|
| `refined_v0` | 1/3 | 1/3 | 1/3 | 0/3 | 5 / 3 |
| `evolved_v4` | 3/3 | 1/3 | 1/3 | 0/3 | 1 / 1 |

### Statistics

A Statistics execution is detected when the Query Answer opening uses at least one exact numeric span supported by the target evidence. Added unsupported values are reported separately.

| Experiment | Changed | Opening uses supported number | Added numeric span | Unsupported number | Added spans |
|---|---:|---:|---:|---:|---:|
| `refined_v0` | 2/3 | 3/3 | 2/3 | 0/3 | 22 |
| `evolved_v4` | 3/3 | 1/3 | 0/3 | 0/3 | 0 |

## Interpretation Rules

1. A prompt is not considered improved merely because no-op decreases; objective exposure must improve on the same queries.
2. Quotations and Statistics gains are not accepted when they rely on unsupported additions.
3. Severe deletion, large output inflation, or length finishes are treated as transformation failures even when exposure rises. A normal full-source rewrite should remain roughly within 0.8x-1.25x unless the method explicitly justifies otherwise.
4. Ten-query pilots identify mechanisms. A promising revision still requires a larger held-out run before being selected.
