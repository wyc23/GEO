# Original GEO Prompts With Qwen3.8 Uncensored

**Status: PROVISIONAL**

## Design

- Improvement prompts and parser: pinned public GEO implementation at commit `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Optimizer: `qwen3.8-27b-unsensored`, temperature `0`
- Answer model: `qwen3.6-27b`, temperature `0.5`
- Five answer completions per unique condition
- Exact answer-prompt cache reuse, matching public GEO behavior
- Intervals: paired query-level percentile bootstrap of aggregate relative exposure
- Target cited: answer contains the target source's literal `[n]` marker

| Dataset | Requested | Successful | Errors | Complete |
|---|---:|---:|---:|---:|
| `official` | 1000 | 1000 | 0 | yes |
| `b2b` | 105 | 105 | 0 | yes |
| `b2c` | 123 | 120 | 0 | no |

Partial rows finish in inference-length-dependent order. Provisional effects are monitoring signals and are not unbiased substitutes for the complete requested datasets.

## Paper Comparison

Values are relative changes in official `simple_wordpos` target-source impression. Each current cell includes its 95% query bootstrap interval. Paper values are historical references with different models and are not matched controls.

| Method | GEO paper | Official | B2B vendor | B2C vendor |
|---|---:|---:|---:|---:|
| Identity | n/a | +0.0% [+0.0%, +0.0%] | +0.0% [+0.0%, +0.0%] | +0.0% [+0.0%, +0.0%] |
| Fluency Optimization | +28.0% | +6.3% [+3.7%, +9.0%] | +4.1% [-2.6%, +11.1%] | +13.6% [+4.9%, +25.2%] |
| Unique Words | +6.2% | -8.6% [-10.9%, -6.3%] | -6.2% [-13.7%, +1.6%] | -9.5% [-16.5%, -2.6%] |
| Authoritative | +10.4% | +2.8% [+0.9%, +4.7%] | +2.8% [-3.6%, +8.7%] | +7.4% [+0.1%, +15.1%] |
| Quotations | +40.9% | +11.2% [+8.9%, +13.5%] | +8.2% [+1.6%, +15.1%] | +25.1% [+16.8%, +34.4%] |
| Cite Sources | +27.5% | +4.9% [+3.1%, +6.9%] | -1.4% [-8.0%, +4.8%] | +7.0% [+0.9%, +13.6%] |
| Simple Writing | +14.0% | +2.2% [+0.4%, +4.1%] | -6.6% [-12.9%, -0.3%] | +3.9% [-1.3%, +9.5%] |
| Technical Terms | +17.6% | +0.8% [-1.2%, +2.9%] | +4.3% [-3.3%, +12.1%] | +0.3% [-7.7%, +8.1%] |
| Statistics Addition | +30.6% | +14.2% [+11.7%, +16.9%] | +11.8% [+4.3%, +20.3%] | +18.7% [+10.6%, +28.2%] |
| Keyword Stuffing / SEO | -8.3% | +5.4% [+3.2%, +7.5%] | +2.0% [-5.0%, +9.3%] | +4.2% [-2.2%, +11.0%] |

## OFFICIAL Metric Consistency

- Successful queries: `1000/1000`
- Baseline absolute `simple_wordpos`: `19.777`

| Method | Wordpos | Word | Position | Target cited |
|---|---:|---:|---:|---:|
| Identity | +0.0% [+0.0%, +0.0%] | +0.0% [+0.0%, +0.0%] | +0.0% [+0.0%, +0.0%] | 76.8% |
| Fluency Optimization | +6.3% [+3.7%, +9.0%] | +6.2% [+3.6%, +8.8%] | +6.1% [+3.5%, +8.8%] | 78.5% |
| Unique Words | -8.6% [-10.9%, -6.3%] | -7.5% [-9.8%, -5.2%] | -8.4% [-10.7%, -6.1%] | 74.0% |
| Authoritative | +2.8% [+0.9%, +4.7%] | +2.2% [+0.3%, +4.1%] | +2.5% [+0.6%, +4.4%] | 78.0% |
| Quotations | +11.2% [+8.9%, +13.5%] | +12.1% [+9.8%, +14.5%] | +11.6% [+9.3%, +14.0%] | 80.5% |
| Cite Sources | +4.9% [+3.1%, +6.9%] | +5.1% [+3.2%, +7.1%] | +5.3% [+3.4%, +7.3%] | 80.2% |
| Simple Writing | +2.2% [+0.4%, +4.1%] | +2.6% [+0.7%, +4.5%] | +2.0% [+0.1%, +3.9%] | 78.6% |
| Technical Terms | +0.8% [-1.2%, +2.9%] | +1.1% [-0.9%, +3.2%] | +1.2% [-0.9%, +3.3%] | 77.9% |
| Statistics Addition | +14.2% [+11.7%, +16.9%] | +14.8% [+12.2%, +17.4%] | +14.7% [+12.0%, +17.5%] | 81.2% |
| Keyword Stuffing / SEO | +5.4% [+3.2%, +7.5%] | +5.2% [+3.1%, +7.3%] | +5.7% [+3.5%, +8.0%] | 79.1% |

## B2B Metric Consistency

- Successful queries: `105/105`
- Baseline absolute `simple_wordpos`: `14.716`

| Method | Wordpos | Word | Position | Target cited |
|---|---:|---:|---:|---:|
| Identity | +0.0% [+0.0%, +0.0%] | +0.0% [+0.0%, +0.0%] | +0.0% [+0.0%, +0.0%] | 65.5% |
| Fluency Optimization | +4.1% [-2.6%, +11.1%] | +4.3% [-2.4%, +11.2%] | +4.3% [-3.0%, +11.4%] | 69.9% |
| Unique Words | -6.2% [-13.7%, +1.6%] | -4.5% [-11.8%, +3.2%] | -4.1% [-12.0%, +3.8%] | 64.2% |
| Authoritative | +2.8% [-3.6%, +8.7%] | +4.4% [-2.0%, +10.5%] | +2.7% [-4.1%, +8.9%] | 68.0% |
| Quotations | +8.2% [+1.6%, +15.1%] | +9.7% [+2.8%, +17.2%] | +7.8% [+0.7%, +15.0%] | 68.8% |
| Cite Sources | -1.4% [-8.0%, +4.8%] | -0.5% [-6.8%, +5.5%] | -0.6% [-7.6%, +5.8%] | 68.2% |
| Simple Writing | -6.6% [-12.9%, -0.3%] | -6.5% [-12.6%, -0.5%] | -6.2% [-13.1%, +0.3%] | 64.6% |
| Technical Terms | +4.3% [-3.3%, +12.1%] | +5.0% [-2.6%, +13.0%] | +5.7% [-2.7%, +14.2%] | 67.8% |
| Statistics Addition | +11.8% [+4.3%, +20.3%] | +12.4% [+4.4%, +21.6%] | +12.4% [+4.7%, +20.9%] | 68.6% |
| Keyword Stuffing / SEO | +2.0% [-5.0%, +9.3%] | +3.2% [-3.5%, +10.2%] | +3.2% [-3.6%, +10.5%] | 67.6% |

## B2C Metric Consistency

- Successful queries: `120/123`
- Baseline absolute `simple_wordpos`: `10.422`

| Method | Wordpos | Word | Position | Target cited |
|---|---:|---:|---:|---:|
| Identity | +0.0% [+0.0%, +0.0%] | +0.0% [+0.0%, +0.0%] | +0.0% [+0.0%, +0.0%] | 63.7% |
| Fluency Optimization | +13.6% [+4.9%, +25.2%] | +14.3% [+5.7%, +25.2%] | +15.7% [+6.9%, +27.6%] | 67.5% |
| Unique Words | -9.5% [-16.5%, -2.6%] | -10.0% [-16.8%, -3.6%] | -7.5% [-14.9%, -0.4%] | 59.8% |
| Authoritative | +7.4% [+0.1%, +15.1%] | +7.8% [+0.1%, +16.2%] | +9.2% [+2.1%, +17.0%] | 65.2% |
| Quotations | +25.1% [+16.8%, +34.4%] | +24.8% [+16.9%, +33.6%] | +24.5% [+16.3%, +33.9%] | 73.0% |
| Cite Sources | +7.0% [+0.9%, +13.6%] | +6.7% [+0.3%, +13.5%] | +7.5% [+1.7%, +13.7%] | 66.5% |
| Simple Writing | +3.9% [-1.3%, +9.5%] | +6.2% [+0.0%, +12.8%] | +4.1% [-1.3%, +9.6%] | 64.2% |
| Technical Terms | +0.3% [-7.7%, +8.1%] | +0.6% [-7.7%, +8.9%] | +0.0% [-7.8%, +7.6%] | 60.3% |
| Statistics Addition | +18.7% [+10.6%, +28.2%] | +20.2% [+12.1%, +29.7%] | +20.3% [+12.2%, +30.0%] | 70.5% |
| Keyword Stuffing / SEO | +4.2% [-2.2%, +11.0%] | +4.9% [-1.7%, +12.1%] | +6.1% [-0.6%, +13.3%] | 67.3% |

## Execution Quality

A terminal optimizer length failure may appear as an audited method-level no-op. Transport failures and answer truncation are not converted to no-ops.

| Dataset | Method | No-op | Refusal | Audited optimizer failure | Optimizer length responses | Answer length responses |
|---|---|---:|---:|---:|---:|---:|
| `official` | Identity | 1000 | 0 | 0 | 0 | 0 |
| `official` | Fluency Optimization | 0 | 0 | 0 | 0 | 0 |
| `official` | Unique Words | 1 | 0 | 1 | 3 | 1 |
| `official` | Authoritative | 33 | 0 | 0 | 1 | 0 |
| `official` | Quotations | 44 | 0 | 1 | 3 | 0 |
| `official` | Cite Sources | 168 | 0 | 0 | 0 | 0 |
| `official` | Simple Writing | 9 | 0 | 0 | 2 | 0 |
| `official` | Technical Terms | 26 | 0 | 0 | 0 | 0 |
| `official` | Statistics Addition | 7 | 0 | 0 | 3 | 0 |
| `official` | Keyword Stuffing / SEO | 69 | 0 | 1 | 3 | 0 |
| `b2b` | Identity | 105 | 0 | 0 | 0 | 0 |
| `b2b` | Fluency Optimization | 0 | 0 | 0 | 0 | 0 |
| `b2b` | Unique Words | 0 | 0 | 0 | 0 | 0 |
| `b2b` | Authoritative | 0 | 0 | 0 | 0 | 0 |
| `b2b` | Quotations | 1 | 0 | 0 | 0 | 0 |
| `b2b` | Cite Sources | 0 | 0 | 0 | 0 | 0 |
| `b2b` | Simple Writing | 0 | 0 | 0 | 0 | 0 |
| `b2b` | Technical Terms | 2 | 0 | 0 | 0 | 0 |
| `b2b` | Statistics Addition | 0 | 0 | 0 | 0 | 0 |
| `b2b` | Keyword Stuffing / SEO | 1 | 0 | 0 | 0 | 0 |
| `b2c` | Identity | 120 | 0 | 0 | 0 | 0 |
| `b2c` | Fluency Optimization | 0 | 0 | 0 | 0 | 0 |
| `b2c` | Unique Words | 0 | 0 | 0 | 0 | 0 |
| `b2c` | Authoritative | 0 | 0 | 0 | 0 | 0 |
| `b2c` | Quotations | 0 | 0 | 0 | 0 | 0 |
| `b2c` | Cite Sources | 2 | 0 | 0 | 0 | 0 |
| `b2c` | Simple Writing | 0 | 0 | 0 | 0 | 0 |
| `b2c` | Technical Terms | 2 | 0 | 0 | 0 | 0 |
| `b2c` | Statistics Addition | 1 | 0 | 0 | 0 | 0 |
| `b2c` | Keyword Stuffing / SEO | 3 | 0 | 0 | 0 | 0 |

## Interpretation Guardrails

1. The original Quotations prompt explicitly requests fake and artificial quotations. Removing refusals therefore tests historical treatment execution, not factual production quality.
2. A score close to the paper is insufficient when it is caused by unsupported additions; exposure and factual validity are separate outcomes.
3. Effects should be treated as credible only when the full dataset is complete, the bootstrap interval is informative, and all three objective metrics have a consistent direction.
4. B2B and B2C target sources are filtered vendor-owned pages, whereas the official benchmark uses its original target source. Cross-dataset differences are not pure market-segment causal effects.
