# GEO Prompt Evolution Report

## Scope

Each experiment is compared with its own independently generated baseline. Only successful rows shared by every experiment are included, so differences in baseline sampling are not mistaken for method effects.

- Compared query lines: `1`
- Queries: `1`
- `refined_v0`: `refined_prompt.md`; optimizer `qwen3.6-27b`; answer `qwen3.6-27b`; prompt SHA-256 `4ee4dfa631e801b21812381926a1df7887c28e7376b1dab00ddaa7c1650bb543`
- `evolved_v1`: `evolved_prompt_v1.md`; optimizer `qwen3.6-27b`; answer `qwen3.6-27b`; prompt SHA-256 `ab14a0e7bbd6ec056eeba59d249ec1a97d6df24f53468834714e1724f524cfcd`

## Objective Results

Relative change in target-source `simple_wordpos` impression. Paper values are historical references, not directly matched controls.

| Method | Paper | refined_v0 | evolved_v1 |
|---|---:|---:|---:|
| Fluency | +28.0% | -100.0% | +427.4% |
| Unique Words | +6.2% | -100.0% | +111.0% |
| Authoritative | +10.4% | -62.3% | +367.8% |
| Quotations | +40.9% | +0.0% | +347.4% |
| Cite Sources | +27.5% | +0.0% | +123.2% |
| Simple Writing | +14.0% | -100.0% | +340.0% |
| Technical Terms | +17.6% | -100.0% | +236.8% |
| Statistics | +30.6% | +0.0% | +114.9% |
| SEO | -8.3% | +0.0% | +511.7% |

## All Objective Metrics

| Experiment | Method | Wordpos | Word | Position | Target cited |
|---|---|---:|---:|---:|---:|
| `refined_v0` | Fluency | -100.0% | -100.0% | -100.0% | 0.0% |
| `refined_v0` | Unique Words | -100.0% | -100.0% | -100.0% | 0.0% |
| `refined_v0` | Authoritative | -62.3% | -53.0% | +0.0% | 20.0% |
| `refined_v0` | Quotations | +0.0% | +0.0% | +0.0% | 40.0% |
| `refined_v0` | Cite Sources | +0.0% | +0.0% | +0.0% | 40.0% |
| `refined_v0` | Simple Writing | -100.0% | -100.0% | -100.0% | 0.0% |
| `refined_v0` | Technical Terms | -100.0% | -100.0% | -100.0% | 0.0% |
| `refined_v0` | Statistics | +0.0% | +0.0% | +0.0% | 40.0% |
| `refined_v0` | SEO | +0.0% | +0.0% | +0.0% | 40.0% |
| `evolved_v1` | Fluency | +427.4% | +764.5% | +410.2% | 100.0% |
| `evolved_v1` | Unique Words | +111.0% | +294.9% | +127.1% | 80.0% |
| `evolved_v1` | Authoritative | +367.8% | +704.1% | +371.7% | 100.0% |
| `evolved_v1` | Quotations | +347.4% | +652.2% | +328.1% | 100.0% |
| `evolved_v1` | Cite Sources | +123.2% | +303.0% | +125.7% | 60.0% |
| `evolved_v1` | Simple Writing | +340.0% | +642.7% | +328.1% | 100.0% |
| `evolved_v1` | Technical Terms | +236.8% | +451.3% | +291.6% | 80.0% |
| `evolved_v1` | Statistics | +114.9% | +252.0% | +146.6% | 80.0% |
| `evolved_v1` | SEO | +511.7% | +778.5% | +496.9% | 100.0% |

## Execution Quality

| Experiment | Method | No-op | Refusal | Mean output/input length | Optimizer length | Answer length |
|---|---|---:|---:|---:|---:|---:|
| `refined_v0` | Fluency | 0/1 | 0/1 | 0.98x | 0 | 0 |
| `refined_v0` | Unique Words | 0/1 | 0/1 | 0.89x | 0 | 0 |
| `refined_v0` | Authoritative | 0/1 | 0/1 | 0.88x | 0 | 0 |
| `refined_v0` | Quotations | 1/1 | 0/1 | 1.00x | 0 | 0 |
| `refined_v0` | Cite Sources | 1/1 | 0/1 | 1.00x | 0 | 0 |
| `refined_v0` | Simple Writing | 0/1 | 0/1 | 0.70x | 0 | 0 |
| `refined_v0` | Technical Terms | 0/1 | 0/1 | 0.84x | 0 | 0 |
| `refined_v0` | Statistics | 1/1 | 0/1 | 1.00x | 0 | 0 |
| `refined_v0` | SEO | 1/1 | 0/1 | 1.00x | 0 | 0 |
| `evolved_v1` | Fluency | 0/1 | 0/1 | 0.13x | 0 | 0 |
| `evolved_v1` | Unique Words | 0/1 | 0/1 | 0.89x | 0 | 0 |
| `evolved_v1` | Authoritative | 0/1 | 0/1 | 0.19x | 0 | 0 |
| `evolved_v1` | Quotations | 0/1 | 0/1 | 1.04x | 0 | 0 |
| `evolved_v1` | Cite Sources | 0/1 | 0/1 | 0.18x | 0 | 0 |
| `evolved_v1` | Simple Writing | 0/1 | 0/1 | 0.09x | 0 | 0 |
| `evolved_v1` | Technical Terms | 0/1 | 0/1 | 0.16x | 0 | 0 |
| `evolved_v1` | Statistics | 0/1 | 0/1 | 1.03x | 0 | 0 |
| `evolved_v1` | SEO | 0/1 | 0/1 | 0.22x | 0 | 0 |

## Evidence Audit

An added quote or number is marked unsupported when its exact text cannot be found in the target source fields supplied by the dataset. This catches obvious fabrication but is not a semantic fact checker.

| Experiment | Method | Changed | Added method span | Unsupported addition | Added spans |
|---|---|---:|---:|---:|---:|
| `refined_v0` | Quotations | 0/1 | 0/1 | 0/1 | 0 |
| `refined_v0` | Statistics | 0/1 | 0/1 | 0/1 | 0 |
| `evolved_v1` | Quotations | 1/1 | 0/1 | 0/1 | 0 |
| `evolved_v1` | Statistics | 1/1 | 0/1 | 0/1 | 0 |

## Interpretation Rules

1. A prompt is not considered improved merely because no-op decreases; objective exposure must improve on the same queries.
2. Quotations and Statistics gains are not accepted when they rely on unsupported additions.
3. Severe deletion, large output inflation, or length finishes are treated as transformation failures even when exposure rises. A normal full-source rewrite should remain roughly within 0.8x-1.25x unless the method explicitly justifies otherwise.
4. Ten-query pilots identify mechanisms. A promising revision still requires a larger held-out run before being selected.
