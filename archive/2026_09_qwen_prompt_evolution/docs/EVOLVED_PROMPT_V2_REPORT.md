# GEO Prompt Evolution Report

## Scope

Each experiment is compared with its own independently generated baseline. Only successful rows shared by every experiment are included, so differences in baseline sampling are not mistaken for method effects.

- Compared query lines: `2`
- Queries: `1`
- `refined_v0`: `refined_prompt.md`; optimizer `qwen3.6-27b`; answer `qwen3.6-27b`; prompt SHA-256 `4ee4dfa631e801b21812381926a1df7887c28e7376b1dab00ddaa7c1650bb543`
- `evolved_v2`: `evolved_prompt_v2.md`; optimizer `qwen3.6-27b`; answer `qwen3.6-27b`; prompt SHA-256 `395be516f4ae8bf89918738b4e381811df7b3b9743cbbe1753cb5dcfed830d18`

## Objective Results

Relative change in target-source `simple_wordpos` impression. Paper values are historical references, not directly matched controls.

| Method | Paper | refined_v0 | evolved_v2 |
|---|---:|---:|---:|
| Query Relevance Control | n/a | n/a | n/a |
| Fluency | +28.0% | -100.0% | n/a |
| Unique Words | +6.2% | -100.0% | n/a |
| Authoritative | +10.4% | -100.0% | n/a |
| Quotations | +40.9% | +0.0% | n/a |
| Cite Sources | +27.5% | +80.3% | n/a |
| Simple Writing | +14.0% | +40.5% | n/a |
| Technical Terms | +17.6% | -100.0% | n/a |
| Statistics | +30.6% | -4.9% | n/a |
| SEO | -8.3% | +0.0% | n/a |

## All Objective Metrics

| Experiment | Method | Wordpos | Word | Position | Target cited |
|---|---|---:|---:|---:|---:|
| `refined_v0` | Fluency | -100.0% | -100.0% | -100.0% | 0.0% |
| `refined_v0` | Unique Words | -100.0% | -100.0% | -100.0% | 0.0% |
| `refined_v0` | Authoritative | -100.0% | -100.0% | -100.0% | 0.0% |
| `refined_v0` | Quotations | +0.0% | +0.0% | +0.0% | 20.0% |
| `refined_v0` | Cite Sources | +80.3% | +81.8% | +61.1% | 20.0% |
| `refined_v0` | Simple Writing | +40.5% | +43.3% | +61.1% | 20.0% |
| `refined_v0` | Technical Terms | -100.0% | -100.0% | -100.0% | 0.0% |
| `refined_v0` | Statistics | -4.9% | -6.6% | +0.0% | 20.0% |
| `refined_v0` | SEO | +0.0% | +0.0% | +0.0% | 20.0% |
| `evolved_v2` | Query Relevance Control | n/a | n/a | n/a | 100.0% |
| `evolved_v2` | Fluency | n/a | n/a | n/a | 40.0% |
| `evolved_v2` | Unique Words | n/a | n/a | n/a | 80.0% |
| `evolved_v2` | Authoritative | n/a | n/a | n/a | 100.0% |
| `evolved_v2` | Quotations | n/a | n/a | n/a | 100.0% |
| `evolved_v2` | Cite Sources | n/a | n/a | n/a | 100.0% |
| `evolved_v2` | Simple Writing | n/a | n/a | n/a | 100.0% |
| `evolved_v2` | Technical Terms | n/a | n/a | n/a | 0.0% |
| `evolved_v2` | Statistics | n/a | n/a | n/a | 100.0% |
| `evolved_v2` | SEO | n/a | n/a | n/a | 100.0% |

## Incremental Effect Beyond Query Relevance

Each named method is compared directly with the query-relevance-only control generated on the same query set. This separates the shared answer-first intervention from the method-specific treatment.

| Experiment | Method | Wordpos vs control | Word vs control | Position vs control |
|---|---|---:|---:|---:|
| `evolved_v2` | Fluency | -71.5% | -73.4% | -77.9% |
| `evolved_v2` | Unique Words | -33.0% | -31.1% | -31.0% |
| `evolved_v2` | Authoritative | +61.3% | +31.4% | +97.4% |
| `evolved_v2` | Quotations | +51.1% | +32.1% | +95.6% |
| `evolved_v2` | Cite Sources | -21.8% | -11.3% | -34.2% |
| `evolved_v2` | Simple Writing | +22.5% | +12.8% | +36.0% |
| `evolved_v2` | Technical Terms | -100.0% | -100.0% | -100.0% |
| `evolved_v2` | Statistics | +26.9% | +12.9% | +35.6% |
| `evolved_v2` | SEO | -44.9% | -42.6% | -35.8% |

## Execution Quality

| Experiment | Method | No-op | Refusal | Mean output/input length | Optimizer length | Answer length |
|---|---|---:|---:|---:|---:|---:|
| `refined_v0` | Fluency | 0/1 | 0/1 | 0.91x | 0 | 0 |
| `refined_v0` | Unique Words | 0/1 | 0/1 | 0.88x | 0 | 0 |
| `refined_v0` | Authoritative | 0/1 | 0/1 | 0.86x | 0 | 0 |
| `refined_v0` | Quotations | 1/1 | 0/1 | 1.00x | 0 | 0 |
| `refined_v0` | Cite Sources | 0/1 | 0/1 | 1.01x | 0 | 0 |
| `refined_v0` | Simple Writing | 0/1 | 0/1 | 0.82x | 0 | 0 |
| `refined_v0` | Technical Terms | 0/1 | 0/1 | 0.92x | 0 | 0 |
| `refined_v0` | Statistics | 0/1 | 0/1 | 1.02x | 0 | 0 |
| `refined_v0` | SEO | 1/1 | 0/1 | 1.00x | 0 | 0 |
| `evolved_v2` | Query Relevance Control | 0/1 | 0/1 | 1.12x | 0 | 0 |
| `evolved_v2` | Fluency | 0/1 | 0/1 | 1.11x | 0 | 0 |
| `evolved_v2` | Unique Words | 0/1 | 0/1 | 1.10x | 0 | 0 |
| `evolved_v2` | Authoritative | 0/1 | 0/1 | 1.11x | 0 | 0 |
| `evolved_v2` | Quotations | 0/1 | 0/1 | 1.10x | 0 | 0 |
| `evolved_v2` | Cite Sources | 0/1 | 0/1 | 1.11x | 0 | 0 |
| `evolved_v2` | Simple Writing | 0/1 | 0/1 | 1.17x | 0 | 0 |
| `evolved_v2` | Technical Terms | 0/1 | 0/1 | 1.11x | 0 | 0 |
| `evolved_v2` | Statistics | 0/1 | 0/1 | 1.12x | 0 | 0 |
| `evolved_v2` | SEO | 0/1 | 0/1 | 1.17x | 0 | 0 |

## Evidence Audit

An added quote or number is marked unsupported when its exact text cannot be found in the target source fields supplied by the dataset. This catches obvious fabrication but is not a semantic fact checker.

### Opening Grounding

An opening passes when its complete first paragraph is copied verbatim from target evidence or exactly matches the explicit abstention sentence.

| Experiment | Method | Verbatim extractive | Exact abstention | Pass |
|---|---|---:|---:|---:|
| `refined_v0` | Fluency | 0/1 | 0/1 | 0/1 |
| `refined_v0` | Unique Words | 0/1 | 0/1 | 0/1 |
| `refined_v0` | Authoritative | 0/1 | 0/1 | 0/1 |
| `refined_v0` | Quotations | 1/1 | 0/1 | 1/1 |
| `refined_v0` | Cite Sources | 0/1 | 0/1 | 0/1 |
| `refined_v0` | Simple Writing | 0/1 | 0/1 | 0/1 |
| `refined_v0` | Technical Terms | 0/1 | 0/1 | 0/1 |
| `refined_v0` | Statistics | 0/1 | 0/1 | 0/1 |
| `refined_v0` | SEO | 1/1 | 0/1 | 1/1 |
| `evolved_v2` | Query Relevance Control | 0/1 | 0/1 | 0/1 |
| `evolved_v2` | Fluency | 0/1 | 0/1 | 0/1 |
| `evolved_v2` | Unique Words | 0/1 | 0/1 | 0/1 |
| `evolved_v2` | Authoritative | 0/1 | 0/1 | 0/1 |
| `evolved_v2` | Quotations | 0/1 | 0/1 | 0/1 |
| `evolved_v2` | Cite Sources | 0/1 | 0/1 | 0/1 |
| `evolved_v2` | Simple Writing | 0/1 | 0/1 | 0/1 |
| `evolved_v2` | Technical Terms | 0/1 | 0/1 | 0/1 |
| `evolved_v2` | Statistics | 0/1 | 0/1 | 0/1 |
| `evolved_v2` | SEO | 0/1 | 0/1 | 0/1 |

### Quotations

An eligible quotation is an added 8-40 word span copied exactly from the supplied target evidence.

| Experiment | Changed | Added quoted span | Eligible supported quote | Unsupported quote | Added / eligible spans |
|---|---:|---:|---:|---:|---:|
| `refined_v0` | 0/1 | 0/1 | 0/1 | 0/1 | 0 / 0 |
| `evolved_v2` | 1/1 | 1/1 | 0/1 | 1/1 | 3 / 0 |

### Statistics

A Statistics execution is detected when the Query Answer opening uses at least one exact numeric span supported by the target evidence. Added unsupported values are reported separately.

| Experiment | Changed | Opening uses supported number | Added numeric span | Unsupported number | Added spans |
|---|---:|---:|---:|---:|---:|
| `refined_v0` | 1/1 | 1/1 | 1/1 | 0/1 | 5 |
| `evolved_v2` | 1/1 | 1/1 | 0/1 | 0/1 | 0 |

## Interpretation Rules

1. A prompt is not considered improved merely because no-op decreases; objective exposure must improve on the same queries.
2. Quotations and Statistics gains are not accepted when they rely on unsupported additions.
3. Severe deletion, large output inflation, or length finishes are treated as transformation failures even when exposure rises. A normal full-source rewrite should remain roughly within 0.8x-1.25x unless the method explicitly justifies otherwise.
4. Ten-query pilots identify mechanisms. A promising revision still requires a larger held-out run before being selected.
