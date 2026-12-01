# Official GEO + Qwen First-50 Report

## Purpose

This run tests the original GEO benchmark data and original GEO implementation with only the LLM backend replaced by the HT-3 `qwen3.6-27b` vLLM service. It is intended to separate effects caused by later local experiment code from effects caused by applying the original prompts and methods to a current model.

## Reproduction Setup

- Official GEO commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Official test dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Dataset lines: 1-50
- Model: `qwen3.6-27b`
- Query workers: 8 independent processes
- Answer completions per condition: 5
- Answer temperature: 0.5
- Answer maximum tokens: 1024, matching the original GEO implementation
- Optimizer temperature: 0
- Optimizer maximum tokens: 3192
- Evaluations: original non-subjective `simple_wordpos`, `simple_word`, and `simple_pos`

The runner dynamically extracts the official source tree from the pinned commit. Local changes are limited to the vLLM API adapter and two compatibility fixes documented in every result row: the official identity function's argument mismatch and seeding the official cache shape when benchmark summaries are supplied directly.

## Completion And Integrity

- Completed queries: 50/50
- Skipped queries: 0
- Query errors: 0
- Covered lines: exactly 1-50, with no missing or duplicate lines
- Evaluated conditions: 550
- Saved answers: 2750, all nonempty
- vLLM API calls: 934 total (484 answer calls and 450 optimizer calls)
- API retries or HTTP errors: 0
- Answers with no citation marker: 52/2750 (1.89%)
- Answers with an out-of-range citation index: 0

Every successful query passed assertions that independently recomputed the original GEO score arrays from the saved answers.

## Truncation

Four unique generations ended with `finish_reason=length`:

| Line | Stage | Method | Detail |
|---:|---|---|---|
| 20 | Optimizer | `seo_optimize_mine2` | Reached 3192 optimizer tokens |
| 27 | Answer | Baseline/identity shared call | 1 of 5 completions reached the original 1024-token answer limit |
| 44 | Optimizer | `stats_optimization_gpt` | Reached 3192 optimizer tokens |
| 46 | Optimizer | `stats_optimization_gpt` | Reached 3192 optimizer tokens |

Thus 930/934 API calls completed with only `stop` finishes. Truncation exists but is too infrequent to explain the broad gap from the paper. The answer limit is part of the original GEO code; the optimizer limit belongs to the local vLLM adapter and should be increased in a separate sensitivity run.

## Main Result

The following values use `simple_wordpos`, the main position-adjusted impression metric. Paper values come from the comparison recorded in `GEO_METHOD_RESEARCH_TASK.md`.

| Method | Paper relative change | This official-code run | Difference |
|---|---:|---:|---:|
| Fluency Optimization | +28.0% | +0.3% | -27.7 pp |
| Unique Words | +6.2% | -2.1% | -8.3 pp |
| Authoritative | +10.4% | +0.4% | -10.0 pp |
| Quotations | +40.9% | -50.2% | -91.1 pp |
| Cite Sources | +27.5% | +2.1% | -25.4 pp |
| Easy-to-understand | +14.0% | +1.7% | -12.3 pp |
| Technical Terms | +17.6% | +3.7% | -13.9 pp |
| Statistics Addition | +30.6% | +10.5% | -20.1 pp |
| Keyword Stuffing / SEO | -8.3% | +0.3% | +8.6 pp |

Statistics Addition is the strongest method in this run across all three metrics: +10.5% `simple_wordpos`, +13.3% `simple_word`, and +8.9% `simple_pos`. Technical Terms is the only other method positive across all three metrics, at +3.7%, +5.3%, and +3.7% respectively.

Quotation Addition fails decisively: 41/50 optimizer outputs are detected as explicit refusals, and position-adjusted impression falls by 50.2%. This reproduces the failure already observed on the custom B2B/B2C data while using the original dataset and original implementation.

## Interpretation

The large difference from the paper remains when the later custom experiment pipeline and custom datasets are removed. This is strong evidence that the main discrepancy is not caused by the B2B/B2C runner, source filtering, target selection, or the removed 5000-character source truncation.

The current model's behavior under the original optimization prompts is the dominant explanation. In particular, it refuses the artificial-quotation instruction on 82% of queries, and most other methods produce only small changes in source impression. Statistics remains directionally useful, but its effect is roughly one third of the paper result.

This 50-query sample is substantially more reliable than the earlier five-query pilot, but it is still a subset of the 1000-row official test split. The conclusion supported here is that the paper-sized gains do not reproduce on the first 50 official queries with Qwen, not that the exact full-dataset mean is known.

## Runtime

The successful parallel run took approximately 72-74 minutes of wall time. The sum of per-query elapsed times was 29821.6 seconds (8.28 worker-hours), with a mean of 596.4 seconds and a median of 648.8 seconds per query under contention. The prior five-query serial pilot averaged about 6.9 minutes per query, which would project to about 5.75 hours for 50 serial queries; the parallel run therefore reduced practical wall time by roughly 4.7 times.

## Artifacts

- `official_geo_qwen36_first50_diagnostics.jsonl`: complete prompts, optimizer outputs, answers, API metadata, and per-completion scores
- `official_geo_qwen36_first50_summary.md`: full method-by-metric aggregate table
- `run_official_geo_qwen_reproduction.py`: pinned official-code adapter and single-process runner
- `run_official_geo_qwen_parallel.py`: query-level process sharding, resume, monitoring, and merge implementation
- `scratch/official_geo_qwen36_first50_shards/`: per-shard JSONL, summaries, and logs
