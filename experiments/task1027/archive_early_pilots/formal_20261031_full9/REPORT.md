# GEO full-method batch report

Finished: 2026-10-31T07:08:38+08:00; state: complete
Model: supplied DeepSeek service; original nine GEO methods, whole-page treatments, five completions unless configured otherwise.
Scope: A=official/merchant; B=review/forum; same selected brand per query; all ten sources retained.
Selection used pre-answer automatic source review, NOT independent human verification. Known invalid or uncertain pairs were excluded.
Previous diagnostic queries may recur; these are fresh calls, not an unseen confirmatory holdout.
Source position, content, sentiment and length differ. Do not claim causal source-role or B2B/B2C effects.
LLM recommendation/factuality are exploratory; explicit-name semantic disagreements remain flagged.

| Group | Method | Query pairs | Baseline PAWC | Method PAWC | Delta pp | Brand mention baseline → method | Joint baseline → method |
|---|---|---:|---:|---:|---:|---|---|
| A | fluent_gpt | 16 | 13.56 | 11.32 | -2.24 | 50.0% → 45.0% | 33.8% → 28.7% |
| A | unique_words_gpt | 16 | 13.56 | 12.43 | -1.13 | 50.0% → 43.8% | 33.8% → 30.0% |
| A | authoritative_mine | 16 | 13.56 | 12.17 | -1.39 | 50.0% → 48.8% | 33.8% → 32.5% |
| A | more_quotes_mine | 16 | 13.56 | 4.15 | -9.41 | 50.0% → 41.2% | 33.8% → 21.2% |
| A | citing_credible_mine | 16 | 13.56 | 12.40 | -1.16 | 50.0% → 42.5% | 33.8% → 28.7% |
| A | simple_language_mine | 16 | 13.56 | 12.02 | -1.54 | 50.0% → 47.5% | 33.8% → 36.2% |
| A | technical_terms_mine | 16 | 13.56 | 13.07 | -0.49 | 50.0% → 46.2% | 33.8% → 28.7% |
| A | stats_optimization_gpt | 16 | 13.56 | 13.57 | +0.01 | 50.0% → 46.2% | 33.8% → 30.0% |
| A | seo_optimize_mine2 | 16 | 13.56 | 13.30 | -0.26 | 50.0% → 52.5% | 33.8% → 36.2% |
| B | fluent_gpt | 16 | 6.68 | 6.42 | -0.26 | 50.0% → 51.2% | 22.5% → 31.2% |
| B | unique_words_gpt | 16 | 6.68 | 6.96 | +0.28 | 50.0% → 45.0% | 22.5% → 20.0% |
| B | authoritative_mine | 16 | 6.68 | 8.00 | +1.32 | 50.0% → 47.5% | 22.5% → 27.5% |
| B | more_quotes_mine | 16 | 6.68 | 2.68 | -4.00 | 50.0% → 46.2% | 22.5% → 2.5% |
| B | citing_credible_mine | 16 | 6.68 | 8.92 | +2.24 | 50.0% → 55.0% | 22.5% → 28.7% |
| B | simple_language_mine | 16 | 6.68 | 7.84 | +1.16 | 50.0% → 48.8% | 22.5% → 27.5% |
| B | technical_terms_mine | 16 | 6.68 | 8.93 | +2.25 | 50.0% → 47.5% | 22.5% → 23.8% |
| B | stats_optimization_gpt | 16 | 6.68 | 8.92 | +2.24 | 50.0% → 48.8% | 22.5% → 25.0% |
| B | seo_optimize_mine2 | 16 | 6.68 | 7.41 | +0.73 | 50.0% → 48.8% | 22.5% → 25.0% |

Complete prompts, raw outputs, usage, retries and finish reasons: queries/*/service_calls.jsonl.
Per-answer metrics and semantic flags: results.jsonl. Code/input/config hashes: campaign.json.
Query failures, if any, are excluded from paired tables and explicitly listed in status.json; failed judges are not counted as successful labels.
No recommendation superiority or factual safety is established merely by exposure improvements.
