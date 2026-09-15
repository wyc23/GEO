# Grounded Quotations Findings

## Question

Can the original GEO Quotations idea approach the paper result once optimizer refusal, no-op behavior, unsupported fabrication, duplicate evidence, and answer-cache mismatches are removed?

## Controlled Evidence

| Experiment | Queries | Valid supported quotes | Quotations vs baseline | Relevance control vs baseline | Quotations vs control |
|---|---:|---:|---:|---:|---:|
| v6 fresh single quote | 10 | 10/10 | -2.4% | -2.5% | +0.1% |
| v6 replay single quote | 10 | 10/10 | +4.8% | -0.9% | +5.8% |
| v7 replay, 2-3 quotes | 10 | 23 spans on 10/10 | +8.4% | +15.1% | -5.9% |
| v7 first-50 ITT | 50 | 44 eligible spans on 14/50 active | +0.2% | +7.2% | -6.5% |
| GEO paper | full benchmark | not directly comparable | +40.9% | n/a | n/a |

All three local experiments use `qwen3.6-27b` as the answer model, five completions per unique answer prompt, the official three objective evaluators, deterministic source preservation, and exact-answer-prompt cache reuse. Replay experiments reconstruct and verify the optimizer prompt byte-for-byte before using the saved optimizer response.

## Result

The answer is no for the tested modern-model pipeline. Correct execution is necessary for a valid experiment, but it is not sufficient to recover the paper effect:

- v6 eliminates unsupported quotes and no-ops, yet the single-quote effect ranges from `-2.4%` to `+4.8%` across two answer samples.
- v7 increases the treatment to 23 supported quotations without fabrication or duplication, but reaches only `+8.4%` and loses to its plain relevance control by `5.9%`.
- The unfiltered v7 ITT run confirms the diagnosis: Quotations is only `+0.2%` on 50 queries and `-6.5%` versus relevance. On 12 jointly active queries it is `-6.6%` versus relevance, with a query-bootstrap interval of `[-19.0%, +3.8%]`.
- The original-prompt uncensored run also modified every tested source but reached only `+10.4%` on the official first ten, versus the paper's `+40.9%`.

The current evidence therefore rejects optimizer refusal as the main explanation for the paper gap. It also rejects insufficient quotation count and inactive-query dilution as the main explanations. The remaining leading mechanism is model dependence: Qwen3.6 responds more to direct query-relevant evidence placement than to quotation or attribution styling.

## Next Gate

Future prompt variants must beat the same-query extractive relevance control, not only their independently sampled baseline. Quotation-specific changes should not advance to a larger run unless they show a repeatable incremental gain over that control and pass the grounding, preservation, cache, and truncation validators.
