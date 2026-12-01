# Evolved v5 Line 3 Combined Analysis

## Scope

- Query: `who was the aztec ruler when the spanish arrived`
- Target source: History.com article containing the exact Moctezuma II answer sentence
- Inputs: v4 and v5 answer batches for byte-identical baseline, query-control, and Quotations prompts
- Completions: `10` per distinct prompt
- Metric: target-source `simple_wordpos` impression share multiplied by 100

## Results

| Condition | Mean | Sample SD | Relative vs baseline | Relative vs control |
|---|---:|---:|---:|---:|
| Baseline | 21.950 | 5.563 | 0.0% | +9.4% |
| Query-relevance control | 20.061 | 6.332 | -8.6% | 0.0% |
| Quotations | 22.287 | 5.769 | +1.5% | +11.1% |

The quotation wrapper recovers the loss caused by the duplicated evidence opening and slightly exceeds baseline, but it does not approach the paper's `+40.9%`. This remains one active query with high completion-level variance, so it is a mechanism observation rather than a benchmark estimate.

Statistics is excluded from this combined table because its prompt is byte-identical to the control. Under corrected official-cache semantics it has exactly the control result; v4's separately sampled Statistics answers are not a distinct treatment.
