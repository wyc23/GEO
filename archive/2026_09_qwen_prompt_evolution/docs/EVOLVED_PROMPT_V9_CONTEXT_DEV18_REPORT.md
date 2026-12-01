# Evolved Prompt v9 Context-Complete Paragraph Replay

## Scope

- Rows: `18/18`; errors: `0`
- Human-gated paragraph treatments: `11/18`
- Strict semantic rejects: `5/18`
- Paragraph unavailable under cap: `2/18`
- Baseline, query-header, low-relevance, v7 movement, and v8 answer-only results are reused byte-for-byte from the validated v8 artifact.
- Only the exact enclosing-paragraph condition can make a new answer call.
- This is a treatment-on-the-treated development mechanism test, not an unbiased benchmark estimate.

## Active Paragraph Results

| Comparison | N | Wordpos | 95% query bootstrap interval | Word | Position |
|---|---:|---:|---:|---:|---:|
| paragraph vs baseline | 11 | +25.5% | [-12.3%, +93.3%] | +22.0% | +21.2% |
| paragraph vs query header | 11 | +20.8% | [-7.0%, +65.4%] | +16.3% | +17.6% |
| paragraph vs v8 answer-only | 11 | +17.8% | [-5.0%, +42.9%] | +18.3% | +12.3% |
| paragraph vs v7 movement | 11 | +44.1% | [+6.6%, +120.1%] | +46.0% | +40.7% |
| paragraph vs valid low evidence | 10 | +34.8% | [+9.1%, +85.8%] | +32.8% | +31.3% |

## Integrity

- New answer calls: `10`; reused validated v8 answer batches: `8`
- Additional attempts: `0`; length finishes: `0`
- Wall time: `4.9` minutes
- Every paragraph is retained verbatim and the complete original target source remains unchanged after the prefix.

## Strict-Gate Development ITT

Rejected or unavailable paragraph treatments reuse baseline answers.

| N | Wordpos | 95% query bootstrap interval | Word | Position |
|---:|---:|---:|---:|---:|
| 18 | +9.2% | [-5.0%, +32.0%] | +8.0% | +7.9% |

Context completion is worth moving into a generated v9 prompt only if paragraph evidence improves all three metrics beyond both query-header and v8 answer-only evidence on the same human-accepted rows.
