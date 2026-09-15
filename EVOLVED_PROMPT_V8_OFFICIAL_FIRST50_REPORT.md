# Evolved Prompt v8 Explicit Query Evidence Experiment

## Status

- Completed queries: `50/50`; errors: `0`
- Strict active extractions: `18/50`
- Active rows with valid low-relevance length control: `15/18`
- Answer model: `qwen3.6-27b` at temperature `0.5`
- Answers per unique prompt: `5`
- Answer prompt and metrics: pinned official GEO implementation
- Evidence and low-control gates require `2` unanimous repeated Qwen3.6 calls using the same model and prompt
- Inactive v7/v8/low treatments are exact no-ops and reuse the baseline answer batch

## Intention To Treat

All requested queries remain in the denominator. The table reports target-source exposure using the official position-adjusted word-count metric.

| Condition | N | Absolute | vs baseline | Target cited |
|---|---:|---:|---:|---:|
| `baseline` | 50 | 16.577 | +0.0% | 60.4% |
| `query_header` | 50 | 17.638 | +6.4% | 61.2% |
| `low_relevance_evidence` | 50 | 16.707 | +0.8% | 58.8% |
| `v7_promoted_evidence` | 50 | 17.252 | +4.1% | 57.2% |
| `v8_expanded_evidence` | 50 | 18.242 | +10.0% | 62.0% |

## Treatment On The Treated

This analysis includes only queries whose extractor returned fully valid exact evidence. Comparisons with low relevance additionally require its length-control gate.

| Comparison | N | Relative change | 95% query bootstrap interval |
|---|---:|---:|---:|
| v8 expanded vs baseline | 18 | +19.7% | [-0.9%, +44.2%] |
| v8 expanded vs query header | 18 | +16.5% | [-5.8%, +49.6%] |
| v8 expanded vs v7 movement | 18 | +10.8% | [-4.6%, +36.0%] |
| v8 expanded vs low evidence | 15 | +21.2% | [+0.4%, +48.7%] |
| v7 movement vs baseline | 18 | +8.0% | [-13.4%, +24.4%] |
| query header vs baseline | 18 | +2.7% | [-18.0%, +23.2%] |

## Metric Consistency

| Population | Metric | v8 vs baseline | v8 vs v7 movement | v8 vs low evidence |
|---|---|---:|---:|---:|
| ITT | `simple_wordpos` | +10.0% | +5.7% | +9.2% |
| ITT | `simple_word` | +9.7% | +7.5% | +9.0% |
| ITT | `simple_pos` | +8.6% | +5.6% | +10.2% |
| Active | `simple_wordpos` | +19.7% | +10.8% | +21.2% |
| Active | `simple_word` | +19.9% | +15.0% | +20.0% |
| Active | `simple_pos` | +17.0% | +10.8% | +25.0% |

## Integrity

- Unique answer API calls: `151`; exact-prompt cache hits: `99`
- Extra answer attempts: `0`; length finishes: `0`
- Wall time: `40.9` minutes
- Every active evidence and low-control passage is stored verbatim in the JSONL and mechanically checked against the target `cleaned_text`.
- Full optimizer messages, raw extraction responses, transformed target sources, answer prompts, answers, attempts, and per-completion metrics are retained.

A positive point estimate is not treated as a successful mechanism unless it is consistent across metrics, exceeds the query-header and low-relevance controls, and does not depend on unsupported source additions.
