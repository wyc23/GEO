# Generated Evidence-Bundle Screen: evolved_prompt_v10

## Scope

- Development rows: `18/18`; errors: `0`
- Selection: the 18 machine-active v8 rows; this is not a benchmark sample.
- Model: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Verifier profile: `v10`
- This phase makes no answer-model calls.

## Classification

| State | Count |
|---|---:|
| `active` | 8 |
| `invalid_constraints` | 1 |
| `invalid_numeric_qualifier` | 1 |
| `invalid_support_verifier` | 1 |
| `rejected_by_missing_link_auditor` | 4 |
| `rejected_by_support_verifier` | 3 |

## Active Candidates

- Machine-active bundles: `8/18`

| Line | Query | Context / answer passages | Bundle chars |
|---:|---|---:|---:|
| 3 | who was the aztec ruler when the spanish arrived | 0 / 1 | 115 |
| 11 | did the jacksonville jaguars ever make it to the superbowl | 0 / 1 | 50 |
| 12 | what is the prince of persia in the bible | 0 / 2 | 440 |
| 16 | what is the definition of the word hosanna | 0 / 1 | 465 |
| 28 | when did the movie breakfast club come out | 0 / 1 | 56 |
| 36 | what does the phrase tippecanoe and tyler too mean | 0 / 1 | 374 |
| 39 | which came first the walking dead comic or show | 0 / 1 | 293 |
| 42 | where did the violin get its name from | 0 / 1 | 403 |

## Execution

- Successful API batches: `46`
- Additional attempts: `0`
- Length finishes: `0`

No generated bundle should advance to answer evaluation until an independent validator reconstructs this artifact and every machine-active bundle receives a manual complete-relation audit.
