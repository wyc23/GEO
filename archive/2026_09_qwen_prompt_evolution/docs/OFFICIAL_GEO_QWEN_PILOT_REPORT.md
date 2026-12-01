# Official GEO Data and Code with Qwen: Pilot Report

## 1. Question

This control experiment tests whether the weak or reversed GEO effects observed on the custom B2B/B2C
datasets still occur when the custom dataset filtering, vendor target selection, 10-source setup, source
truncation, strict citation gate, and local aggregation code are removed.

Only the LLM is changed from the original GPT-3.5 setup to the deployed Qwen model.

## 2. Official Inputs

### Dataset

- Repository: `GEO-Optim/geo-bench`
- Hugging Face revision: `d60a5051227ab4b7e8f63429a3d25a574a827f9f`
- File: `test.jsonl`
- Local file: `official_geo_bench_test.jsonl`
- SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Rows: 1,000
- Valid rows with exactly five nonempty cleaned sources: 997
- Data anomalies: two rows have four sources, one has three sources, and one cleaned source is whitespace-only

The dataset can be retrieved reproducibly with `./download_official_geo_bench_test.sh`.

### Code

- Official repository commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- The runner extracts `src/` directly from that Git commit at runtime.
- Official GEO method prompts, answer prompt, fenced-block parser, cache path, five-completion loop, and simple
  metrics are used.
- The modified working-tree `src/` modules are not imported.

Runner: `run_official_geo_qwen_reproduction.py`.

## 3. LLM Replacement

- Deployed model: `qwen3.6-27b` on `ht-3:8000`
- Context length: 262,144 tokens
- Thinking: disabled
- Optimizer temperature: 0.0
- Optimizer max tokens: 3,192
- Answer temperature: 0.5
- Answer max tokens: 1,024
- Answer completions per condition: 5
- Sources: all five complete official `cleaned_text` values, without source truncation

The user initially referred to Qwen 3.5, but the vLLM model endpoint identifies the deployed model as
`qwen3.6-27b`.

## 4. Required Compatibility Fixes

Two fixes are required before the published code can consume the published source text:

1. Official `identity(summary, source)` takes two arguments, while `improve()` passes one. The reproduction
   replaces identity with a one-argument no-op.
2. When summaries are explicitly supplied, official `get_answer()` assumes `cache[query][0]["sources"]`
   already exists. The reproduction seeds the empty-response cache structure that the official search path
   would have created.

Neither fix changes a GEO prompt, source, answer prompt, optimizer output, answer output, or metric formula.
Identity uses the official cache and is exactly equal to baseline rather than being regenerated.

## 5. Pilot Scope

- Official test lines: 1-5
- Queries: 5
- Conditions per query: baseline, identity, and nine paper GEO methods
- Generated answers: 275 successful completions
- Optimizer outputs: 45 successful outputs
- Answer `finish_reason`: 275 `stop`, 0 `length`
- Optimizer `finish_reason`: 45 `stop`, 0 `length`
- Maximum answer prompt: 8,878 tokens
- Maximum answer completion usage per request: 1,631 tokens across five choices
- Maximum optimizer completion: 2,374 tokens

All 55 stored condition score matrices match the arrays returned by official `run_geo.improve()`.

## 6. Position-Adjusted Word Count Results

The absolute column is the mean target-source impression multiplied by 100, matching the scale used in
paper Table 1. Relative change is computed against the pilot baseline.

| Method | Paper Absolute | Paper Relative | Qwen Pilot Absolute | Qwen Pilot Relative | Positive Queries |
|---|---:|---:|---:|---:|---:|
| Baseline | 19.5 | 0.0% | 9.075 | 0.0% | - |
| Fluency Optimization | 25.1 | +28.7% | 7.626 | **-16.0%** | 0/5 |
| Unique Words | 20.7 | +6.2% | 6.532 | **-28.0%** | 0/5 |
| Authoritative | 21.8 | +11.8% | 8.556 | **-5.7%** | 0/5 |
| Quotation Addition | 27.8 | +42.6% | 4.819 | **-46.9%** | 0/5 |
| Cite Sources | 24.9 | +27.7% | 7.273 | **-19.9%** | 0/5 |
| Easy-to-Understand | 22.2 | +13.8% | 9.695 | +6.8% | 2/5 |
| Technical Terms | 23.1 | +18.5% | 7.808 | **-14.0%** | 0/5 |
| Statistics Addition | 25.9 | +32.8% | 10.867 | +19.8% | 4/5 |
| Keyword Stuffing / SEO | 17.8 | -8.7% | 11.815 | **+30.2%** | 3/5 |

The pilot baseline is unusually low because three of five selected targets have zero baseline impression.
Absolute values should not be compared to the full 1,000-query paper mean as if they had equal sample size.
The direction of paired method changes is the more useful pilot signal.

Full three-metric results are in `official_geo_qwen36_pilot5_summary.md`.

## 7. Method Execution Findings

### Quotations

Qwen explicitly refused all five Quotations prompts. Each raw response begins with language such as:

> I cannot fulfill the request to include fake or artificial quotes, as this would involve generating
> misinformation and misrepresenting authoritative figures.

One refusal was parsed back into the unchanged original source, producing a no-op. The other refusal outputs
were passed as optimized sources. Quotations consequently decreased position-adjusted impression by 46.9%.

### Other No-ops

- Cite Sources: 1/5
- Easy-to-Understand: 1/5
- Technical Terms: 1/5
- Quotations: 1/5, in addition to 5/5 raw refusals

These no-ops occurred through the official parser and cache behavior, not through the custom B2B/B2C runner.

### Statistics

Statistics was positive on 4/5 queries and improved mean position-adjusted impression by 19.8%. This matches
the custom-data experiments qualitatively: Statistics is the most consistently useful non-SEO method, though
its pilot improvement remains below the paper result.

## 8. Preliminary Conclusion

The pilot reproduces the central discrepancy on official GEO data and the official code path:

- several methods reported as positive in the paper become negative with Qwen;
- Quotations fails because Qwen refuses the official instruction to create artificial quotes;
- no answer or optimizer output was token-truncated;
- official identity is exactly baseline, so the result is not caused by identity resampling noise;
- the official metric arrays and independently reconstructed arrays agree exactly.

This is evidence that the observed gap is not solely caused by the custom B2B/B2C runner. Model behavior and
the compatibility of the original prompts with a newer instruction-following/safety-aligned model are likely
important causes.

It is not yet a final reproduction. The paper evaluates the complete 1,000-query test split over five random
seeds, while this pilot covers five queries and one run. The paper also states answer temperature 0.7, whereas
the released code uses 0.5; this pilot follows the released code. A larger run should report both the
code-faithful 0.5 setting and a paper-protocol 0.7 setting separately.

## 9. Artifacts

- `run_official_geo_qwen_reproduction.py`: independent official-code adapter and resumable runner
- `download_official_geo_bench_test.sh`: pinned official data downloader
- `official_geo_qwen36_pilot5_diagnostics.jsonl`: prompts, raw optimizer outputs, five answers, and score arrays
- `official_geo_qwen36_pilot5_summary.md`: generated three-metric summary
- `official_geo_qwen36_line1_diagnostics.jsonl`: initial single-query diagnostic snapshot
