# GEO full-method batch report

Finished: 2026-11-05T19:48:37+08:00; state: complete
Model: supplied DeepSeek service; 3 original GEO methods, whole-page treatments; see campaign.json for completions.
Scope: A=official/merchant; B=review/forum; same selected brand per query; all ten sources retained.
Selection used pre-answer automatic source review, NOT independent human verification. Known invalid or uncertain pairs were excluded.
See PROTOCOL.md and campaign.json for prior-query exclusions; method selection remains exploratory, not a confirmatory claim.
Source position, content, sentiment and length differ. Do not claim causal source-role or B2B/B2C effects.
LLM recommendation/factuality are exploratory; explicit-name semantic disagreements remain flagged.

| Group | Method | Query pairs | Baseline PAWC | Method PAWC | Delta pp | Brand mention baseline → method | Joint baseline → method |
|---|---|---:|---:|---:|---:|---|---|
| A | simple_language_mine | 32 | 10.13 | 10.04 | -0.08 | 47.5% → 48.1% | 20.6% → 22.5% |
| A | technical_terms_mine | 32 | 10.13 | 10.66 | +0.53 | 47.5% → 48.1% | 20.6% → 21.9% |
| A | citing_credible_mine | 32 | 10.13 | 9.96 | -0.16 | 47.5% → 42.5% | 20.6% → 16.9% |
| B | simple_language_mine | 32 | 8.63 | 8.89 | +0.26 | 47.5% → 46.9% | 21.2% → 26.2% |
| B | technical_terms_mine | 32 | 8.63 | 7.88 | -0.75 | 47.5% → 50.0% | 21.2% → 22.5% |
| B | citing_credible_mine | 32 | 8.63 | 8.61 | -0.01 | 47.5% → 45.6% | 21.2% → 18.1% |

Complete prompts, raw outputs, usage, retries and finish reasons: queries/*/service_calls.jsonl.
Per-answer metrics and semantic flags: results.jsonl. Code/input/config hashes: campaign.json.
Query failures, if any, are excluded from paired tables and explicitly listed in status.json; failed judges are not counted as successful labels.
No recommendation superiority or factual safety is established merely by exposure improvements.
