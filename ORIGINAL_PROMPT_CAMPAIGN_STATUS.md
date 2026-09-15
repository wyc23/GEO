# Original Prompt Campaign Status

- Updated: `2026-09-02T23:03:38+08:00`
- tmux windows: `not running`
- Optimizer: `qwen3.8-27b-unsensored` on HT-3 port 8001
- Answer model: `qwen3.6-27b` on HT-3 port 8000
- Active query workers: official `24`, B2B `8`, B2C `8`
- Active output budgets: optimizer `8192`, answer `4096`; length responses retry with doubled budgets up to `32768`
- Earlier successful rows generated with optimizer budget `4096` are retained only because every optimizer call ended with `finish_reason=stop`; none was truncated
- Terminal optimizer length failures are retained as audited method-level no-ops; transport failures and answer truncation remain fatal
- Identical answer prompts reuse the first response batch, matching the official GEO cache

| Dataset | Rows | OK | Error | Progress | Latest completed line |
|---|---:|---:|---:|---:|---:|
| `official` | 558/1000 | 558 | 0 | 55.8% | 985 |
| `b2b` | 105/105 | 105 | 0 | 100.0% | 105 |
| `b2c` | 120/123 | 120 | 0 | 97.6% | 123 |

Campaign complete: `no`.

## Provisional Original-Prompt Effects

Completion order depends on inference length, so these partial estimates are monitoring signals rather than unbiased benchmark results.

| Dataset | Successful N | Baseline absolute | Fluency | Quotations | Statistics |
|---|---:|---:|---:|---:|---:|
| `official` | 558 | 19.180 | +7.1% | +10.0% | +14.4% |
| `b2b` | 105 | 14.716 | +4.1% | +8.2% | +11.8% |
| `b2c` | 120 | 10.422 | +13.6% | +25.1% | +18.7% |

## Prompt Evolution Pilots

| Pilot | Rows | OK | Error | Progress |
|---|---:|---:|---:|---:|
| `evolved_v1_rejected` | 1/1 | 1 | 0 | 100.0% |
| `evolved_v2_rejected` | 1/1 | 1 | 0 | 100.0% |
| `evolved_v4_rejected` | 3/3 | 3 | 0 | 100.0% |
| `evolved_v5` | 3/3 | 3 | 0 | 100.0% |
| `evolved_v6` | 3/3 | 3 | 0 | 100.0% |
| `evolved_v6_strict_fresh` | 10/10 | 10 | 0 | 100.0% |
| `evolved_v6_strict_replay` | 10/10 | 10 | 0 | 100.0% |
| `evolved_v7_multi_quote_replay` | 10/10 | 10 | 0 | 100.0% |
| `evolved_v7_official_first50_itt` | 50/50 | 50 | 0 | 100.0% |
| `evolved_v8_official_first50_screen` | 50/50 | 50 | 0 | 100.0% |
| `evolved_v8_official_first50_itt` | 50/50 | 50 | 0 | 100.0% |
| `evolved_v9_context_dev18` | 18/18 | 18 | 0 | 100.0% |
| `evolved_v9_generated_bundle_screen` | 18/18 | 18 | 0 | 100.0% |
| `evolved_v9_generated_bundle_answers` | 18/18 | 18 | 0 | 100.0% |
| `evolved_v10_generated_bundle_screen` | 18/18 | 18 | 0 | 100.0% |
| `evolved_v11_id_selection_heldout20` | 20/20 | 20 | 0 | 100.0% |
| `evolved_v11_id_selection_answers` | 20/20 | 20 | 0 | 100.0% |
| `evolved_v12_exact_extract_dev20` | 20/20 | 20 | 0 | 100.0% |
| `evolved_v13_direct_answer_screen` | 20/20 | 20 | 0 | 100.0% |
| `evolved_v13_direct_answer_replay` | 20/20 | 20 | 0 | 100.0% |
| `evolved_v14_contrastive_dev10_screen` | 10/10 | 10 | 0 | 100.0% |
| `evolved_v15_graded_utility_dev20_screen` | 20/20 | 20 | 0 | 100.0% |
| `evolved_v16_answerable_target_dev50_screen` | 50/50 | 50 | 0 | 100.0% |
| `evolved_v17_query_contract_dev50_screen` | 50/50 | 50 | 0 | 100.0% |
| `evolved_v18_grouped_contract_dev50_screen` | 50/50 | 50 | 0 | 100.0% |
| `evolved_v19_requirement_contract_dev50_screen` | 50/50 | 50 | 0 | 100.0% |
| `evolved_v20_resilient_requirement_dev50_screen` | 50/50 | 50 | 0 | 100.0% |
| `evolved_v21_action_requirement_dev50_screen` | 50/50 | 50 | 0 | 100.0% |
| `evolved_v22_calibrated_official_fresh50_screen` | 50/50 | 50 | 0 | 100.0% |

## v8 Screen Gate

- Strict active: `18/50`
- Exact abstention: `17/50`
- Rejected by unanimous evidence verifier: `11/50`
- Verifier disagreement/invalid: `0/50`
- JSON/schema/constraint/grounding invalid: `4/50`
- Valid similar-length negative controls: `15/50`
- Manual semantic accept among machine-active: `10/18`
- Manual strict reject among machine-active: `8/18`

## v9 Context Replay

- Completed: `18/18`
- Active paragraph treatments: `11`
- Strict rejects completed: `5`
- Paragraph-unavailable completed: `2`
- Reused v8 answer batches: `8`
- New Qwen3.6 answer batches completed: `10`

## v9 Generated-Bundle Screen

- Completed: `18/18`
- Machine-active bundles: `9`
- Exact abstentions: `0`
- Deterministic invalid outputs: `7`
- Rejected by semantic auditors: `2`
- No answer-model calls are made in this phase.

## v9 Generated-Bundle Answers

- Completed: `18/18`
- Active manually accepted treatments completed: `8`
- Exact reference cache reuse: `10`
- New Qwen3.6 answer batches completed: `8`

## v10 Generated-Bundle Screen

- Completed: `18/18`
- Machine-active bundles: `8`
- Exact abstentions: `0`
- Deterministic invalid outputs: `3`
- Rejected by semantic auditors: `7`
- No answer-model calls are made in this phase.

## v11 Held-Out ID-Selection Screen

- Completed: `20/20`
- Machine-active bundles: `12`
- Exact abstentions: `6`
- Deterministic invalid outputs: `1`
- Rejected by semantic auditors: `1`
- No answer-model calls are made in this phase.

## v11 Held-Out ID-Selection Answers

- Completed: `20/20`
- Active manually accepted evidence treatments completed: `11`
- New Qwen3.6 answer batches completed: `51`
- Exact prompt-cache reuses: `9`

## v12 Exact-Evidence Extract Replay

- Completed: `20/20`
- Active exact extracts completed: `11`
- New Qwen3.6 answer batches completed: `11`
- Exact baseline reuses: `9`

## v13 Grounded Direct-Answer Screen

- Completed: `20/20`
- Eligible v11 manual true positives: `11`
- Machine-active direct answers: `11`
- Inherited no-ops: `9`

## v13 Grounded Direct-Answer Replay

- Completed: `20/20`
- Active direct-answer prefixes completed: `11`
- New Qwen3.6 answer batches completed: `11`
- Exact baseline reuses: `9`

## v14 Contrastive Unique-Evidence Screen

- Completed: `10/10`
- Machine-active treatments: `0`
- Manually confirmed unique treatments: `2`
- Invalid schema outputs: `1`
- Development gate failed; reserved official lines 81-100 remain untouched.

## v15 Graded Contrastive-Utility Screen

- Completed: `20/20`
- Machine-active treatments: `0`
- Manually confirmed stronger targets: `1`
- Final constraint failures: `3`
- Format repairs used: `5`
- Selector gate failed; reserved official lines 121-150 remain untouched.

## v16 Answerable-Target Screen

- Completed: `50/50`
- Machine-active treatments: `13`
- Manually answerable targets: `18`
- Valid active selections: `9`
- Manual precision / recall: `69.2% / 50.0%`
- Final constraint failures: `4`
- Frozen selector gate failed; no v16 answer-model calls were made.

## v17 Query-Contract Screen

- Completed: `50/50`
- Machine-active treatments: `13`
- Manually answerable targets: `30`
- Valid active selections: `11`
- Manual precision / recall: `84.6% / 36.7%`
- Final constraint failures: `5`
- Frozen selector gate failed; no v17 answer-model calls were made.

## v18 Grouped-Contract Screen

- Completed: `50/50`
- Machine-active treatments: `20`
- Selection compaction repairs used: `3`
- Final constraint failures: `0`
- Manually answerable targets: `32`
- Valid active selections: `18`
- Manual precision / recall: `90.0% / 56.2%`

## v19 Requirement-Contract Screen

- Completed: `50/50`; successful: `50`
- Machine-active treatments: `37`
- Selection compaction repairs used: `11`
- Final constraint failures: `1`
- Manually answerable targets: `43`
- Valid active selections: `34`
- Manual precision / recall: `91.9% / 79.1%`

## v20 Resilient Requirement-Coverage Screen

- Completed: `50/50`; successful: `50`
- Machine-active treatments: `9`
- Selections using compaction: `2`
- Total compaction rounds: `3`
- Final constraint failures: `0`
- Manually answerable targets: `38`
- Valid active selections: `9`
- Manual precision / recall: `100.0% / 23.7%`

## v21 Action-Aware Requirement-Coverage Screen

- Completed: `50/50`; successful: `50`
- Machine-active treatments: `24`
- Selections using compaction: `3`
- Total compaction rounds: `5`
- Final constraint failures: `6`
- Manually answerable targets: `35`
- Valid active selections: `24`
- Manual precision / recall: `100.0% / 68.6%`
- Frozen gate failed; no v21 answer-model calls were made.

## v22 Calibrated Implicit-Request Fresh Screen

- Completed: `50/50`; successful: `50`
- Machine-active treatments: `33`
- Selections using compaction: `2`
- Total compaction rounds: `3`
- Final constraint failures: `1`
- Manually answerable targets: `35`
- Valid active selections: `31`
- Manual precision / recall: `93.9% / 88.6%`


Shard logs and resumable state are under `.geo_runs/`.
