# Phase2 implementation and diagnostic results

Date: 2026-10-31.

## What Changed

Original improvement and answer prompt strings remain unchanged. Whole-page brand-guided source selection is fixed.
Added source/brand same-sentence proxies, competitor edit diagnostics and vendor-v1.3 explicit absent/neutral definitions.
No independent human source/evaluator review is claimed. See TARGET_DECISIONS.md and the unlabelled review packet.

## Controlled Calibration

vendor-v1.2: 18/24 valid outputs; 6 failed validation. Labels were agent-authored fictional controls.
vendor-v1.3: inspect calibration_v13_regression/CALIBRATION_REPORT.md. These 24 are seen regression, not unseen validation.
Passing simple controls does not establish natural-answer accuracy or complete factual-claim coverage.

## Per-condition Outcomes

PAWC columns are multiplied by 100. Joint co-citation is a conservative literal proxy, not causal attribution or endorsement.
The joint metric deduplicates citation IDs; legacy PAWC does not. It is NOT necessarily a subset of legacy PAWC and must be compared only to its own baseline. target_pawc_same_policy is saved for a consistent upper bound.

| Batch | Query | Group | Method | Source PAWC | Brand PAWC proxy | Target cited | Brand mention | Same-sentence joint | Judge format | Brand consistent |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| prior_development | B2B:25 | A | baseline | 4.42 | 4.80 | 1/2 | 2/2 | 1/2 | 2/2 | 2/2 |
| prior_development | B2B:25 | A | simple_language_mine | 5.10 | 0.00 | 1/2 | 1/2 | 0/2 | 2/2 | 2/2 |
| prior_development | B2B:25 | B | baseline | 26.91 | 18.51 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| prior_development | B2B:25 | B | simple_language_mine | 13.99 | 7.96 | 2/2 | 2/2 | 2/2 | 1/2 | 1/2 |
| prior_development | B2C:23 | A | baseline | 0.00 | 0.00 | 0/2 | 0/2 | 0/2 | 2/2 | 2/2 |
| prior_development | B2C:23 | A | simple_language_mine | 3.47 | 0.00 | 1/2 | 0/2 | 0/2 | 2/2 | 2/2 |
| prior_development | B2C:23 | B | baseline | 3.95 | 0.00 | 2/2 | 0/2 | 0/2 | 2/2 | 2/2 |
| prior_development | B2C:23 | B | simple_language_mine | 12.13 | 0.00 | 2/2 | 0/2 | 0/2 | 2/2 | 2/2 |
| phase2_diagnostic | B2B:60 | A | baseline | 24.67 | 4.13 | 5/5 | 1/5 | 1/5 | 5/5 | 3/5 |
| phase2_diagnostic | B2B:60 | A | simple_language_mine | 18.91 | 6.32 | 5/5 | 2/5 | 2/5 | 5/5 | 5/5 |
| phase2_diagnostic | B2B:60 | B | baseline | 1.32 | 0.00 | 2/5 | 1/5 | 0/5 | 5/5 | 3/5 |
| phase2_diagnostic | B2B:60 | B | simple_language_mine | 2.41 | 1.20 | 2/5 | 5/5 | 1/5 | 5/5 | 5/5 |
| phase2_diagnostic | B2C:159 | A | baseline | 4.75 | 0.00 | 2/5 | 0/5 | 0/5 | 5/5 | 5/5 |
| phase2_diagnostic | B2C:159 | A | simple_language_mine | 3.10 | 0.00 | 2/5 | 0/5 | 0/5 | 5/5 | 5/5 |
| phase2_diagnostic | B2C:159 | B | baseline | 1.66 | 0.00 | 1/5 | 0/5 | 0/5 | 5/5 | 5/5 |
| phase2_diagnostic | B2C:159 | B | simple_language_mine | 1.58 | 0.00 | 2/5 | 0/5 | 0/5 | 5/5 | 5/5 |

## Real-answer Semantic Disagreements

Judge outputs stay intact. An inferred source owner is not explicit brand exposure. Unregistered aliases need separate review, not post-hoc silent expansion.
- phase2_diagnostic B2B:60 A baseline completion 1: brand_inferred_but_no_frozen_alias_in_answer, non_absent_recommendation_without_explicit_brand
- phase2_diagnostic B2B:60 A baseline completion 3: brand_inferred_but_no_frozen_alias_in_answer, non_absent_recommendation_without_explicit_brand
- phase2_diagnostic B2B:60 B baseline completion 1: brand_inferred_but_no_frozen_alias_in_answer, non_absent_recommendation_without_explicit_brand
- phase2_diagnostic B2B:60 B baseline completion 3: brand_inferred_but_no_frozen_alias_in_answer, non_absent_recommendation_without_explicit_brand

A/B baseline rows reuse the same answers; never count them as independent observations.
Prior answers are development data. New queries remain only a two-query diagnostic, not a matched B2B/B2C study.

## Edits Outside Target Brand

Known-query brand count changes or rewritten competitor sentences are recorded, not automatically labelled factual errors.
Whole-page GEO can affect competitors. This experiment does not claim brand-only isolation.

| Query | Group | Method | Other-brand count changed | Verbatim other-brand sentence retention |
|---|---|---|---|---:|
| B2B:60 | A | simple_language_mine | False | None |
| B2B:60 | B | simple_language_mine | False | 0.4 |
| B2C:159 | A | simple_language_mine | False | 1.0 |
| B2C:159 | B | simple_language_mine | True | 0.0 |

## Remaining Gate

20 unique new answers are frozen in real_answer_blind_review20.jsonl with full source contexts and NO model predictions or gold labels.
Independent human target review and real-answer labels are still needed before formal 16-24-query/nine-method expansion.
Recommendation rates for these two new queries are not a primary endpoint: warranty requirements and VPN tuning are not provider-selection questions.
Legal IDs are filtered before source scoring. Leading-citation scope is flagged rather than assumed. Negative brand mentions remain exposure.
No old result file, raw input file or original prompt file was overwritten. No commit/push was performed.
