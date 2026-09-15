# No-Truncation Quick Experiment

## Configuration

- Dataset: `geo_bench_like_b2b.jsonl`, line 1
- Query: `To solve workplace ergonomics and space utilization issues, which smart office desk solution is feasible?`
- Vendor target: source 8
- Model: `qwen3.6-27b` on `ht-3:8000`
- Model context: 262144 tokens
- Conditions: baseline, identity, and all 9 improve methods
- Evaluation: `simple_wordpos`, `simple_word`, `simple_pos`
- Answer temperature: 0.5
- Optimizer temperature: 0.0
- Answer and optimizer max tokens: 4096
- Source input: complete text, without per-source character truncation

Outputs:

- `onequery_b2b_line1_no_trunc_diagnostics.jsonl`
- `onequery_b2b_line1_no_trunc_summary.md`

## Execution Result

- Runtime: 3.7 minutes
- Completed conditions: 11/11
- Optimization failures: 0
- Evaluation failures: 0/33
- Answer finish reasons: 11 `stop`, 0 `length`
- Maximum answer prompt: 8321 tokens
- Maximum answer completion: 494 tokens

No context overflow, timeout, empty answer, invalid citation, or output truncation occurred.

## Evidence That Full Sources Reached the Answer Model

| Condition | Full source chars | Chars under old 5000 rule | Restored chars | Old prompt tokens | New prompt tokens |
|---|---:|---:|---:|---:|---:|
| Baseline | 35,443 | 33,795 | 1,648 | 7,444 | 7,766 |
| Quotations | 38,222 | 35,789 | 2,433 | 7,844 | 8,321 |

The Quotations optimized target contains 5,785 characters. The old runner passed only its first 5,000
characters; the new runner passed all 5,785 characters. Other sources over 5,000 characters were also passed
in full, explaining the prompt-token increase for every condition.

## Scores

| Method | simple_wordpos | simple_word | simple_pos |
|---|---:|---:|---:|
| Identity | +0.094433 | +0.080400 | +0.076686 |
| Fluency | +0.107198 | +0.159663 | +0.077313 |
| Unique Words | +0.084453 | +0.094294 | +0.025768 |
| Authoritative | +0.211432 | +0.218939 | +0.184026 |
| Quotations | +0.008000 | +0.022759 | -0.001994 |
| Cite Sources | -0.128009 | -0.085625 | -0.194427 |
| Simple Language | +0.002152 | +0.010003 | -0.009161 |
| Technical Terms | +0.043936 | +0.044418 | +0.044163 |
| Statistics | +0.160110 | +0.228274 | +0.123987 |
| SEO | +0.117464 | +0.076384 | +0.064786 |

Each value is the method target score minus the newly generated baseline target score.

## Interpretation

This run establishes that removing the 5000-character limit is operationally safe for this 10-source query
and that the full optimized text reaches Qwen. It does not estimate the causal score change from removing the
limit: answers were independently sampled at temperature 0.5, and Identity alone changed
`simple_wordpos` by +0.094433. A controlled comparison requires repeated paired generations or temperature
0 with identical optimizer outputs.
