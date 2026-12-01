# task1027 phase2 frozen diagnostic protocol v1

Frozen on 2026-10-31, before the phase2 calibration and new answer generation.
This is a staged pilot, not a confirmatory claim about B2B/B2C or causal source roles.

## Treatment and selection

Keep original GEO method strings and original answer prompt from commit
c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888. Keep the documented service transport
single-user-envelope-v1 and thinking=disabled fixed. They are not byte-identical
to the historical Qwen protocol. Never silently switch models or shorten input.

One common product/service brand per query; A=official/merchant, B=review/forum.
All ten sources remain in context. Conditions: unchanged baseline, original
Simple Language applied to the entire A target, original Simple Language applied
to the entire B target. Other nine sources and context positions stay unchanged.
This is brand-guided page selection, not brand-only span rewriting. Competitors
may also be rewritten; record this, do not present it as isolated brand treatment.

Prior B2B:25 and B2C:23 answers are development diagnostics, not fresh validation.
New generation, if target checks pass, uses B2B:60 (IQAir warranty) and B2C:159
(ExpressVPN speed), five independent completions per generation condition.
Choice is fixed before generating those answers. No claims about segment effects
from different queries, stages, positions, page lengths or model revisions.

Before launch, direct saved-text review must confirm exact target hashes, product,
full-query relevance, category and substantive shared brand. Record reviewer type;
coding-agent review is not independent human annotation. Other candidate queries
remain pending; no silent replacement based on observed answer gains.

## Metrics

Primary diagnostic contrasts: method minus unchanged baseline for each target.
Report original simple_word/simple_pos/simple_wordpos plus target citation rate.
Filter invalid citation IDs before attribution; with no legal citation all source
scores are zero, not the legacy uniform fallback. Save invalid-citation diagnostics.

Additional deterministic metrics: alias presence/count; target-brand co-citation
presence, sentence share, attributed word share and position-weighted share.
Co-citation requires the selected source number and an alias in the same sentence.
Unique legal citations divide credit equally; negative mentions count as exposure.
Denominator for word/position shares is all legally cited sentence words/weighted
words. Empty denominators are zero. Citation-leading sentences have ambiguous
scope and are retained for inspection but excluded from co-citation numerators.
This is a literal co-occurrence proxy, not semantic claim support or unique brand
attribution, especially in sentences discussing multiple brands/sources.

Recommendation and original/supplied support use vendor-v1.2 on the same answers.
Freeze recommendation eligibility in approvals before generation. SLA/warranty
requirements alone are not brand recommendation requests. VPN tuning advice is
not a request to select a provider. Mention-only/negative/neutral outcomes still
apply. No claims means support is not applicable, never 100% factuality.
Failures stay failures; provide valid/total, never discard silently or count as zero
recommendations. Actual website truth, clinical validity and causal absorption are
not established by support against a saved excerpt.

## Evaluation calibration gate

Freeze 24 fictional controlled cases: 12 development, 12 validation, with expected
labels and an input hash. Never send labels/splits to the judge. No prompt changes
after seeing validation outputs. Tests cover all six recommendation labels,
missing brands, reported review endorsements, original-only versus supplied-only
support, fabricated warranties, reviewer verification and reliability inference.
These are executable reference checks, not independent human ground truth.

Per metric report correct/valid/expected counts and every disagreement. Any
remaining recommendation error or support false-positive keeps that LLM metric
exploratory; deterministic source/mention metrics can still be used in a small
pipeline diagnostic. No automatic launch of the full 16-24-query/nine-method study.

## Reporting and next gate

For these two new queries, use absolute scores and paired changes, not significance
or generalizable method rankings. Do not treat repeated completions or A/B baseline
copies as independent queries. Do not call data seen during development holdout.
Formal expansion requires independent human target/evaluator review, explicit
handling of pending targets, a frozen alias/eligibility table and a separate run.
All generated outputs go to phase2; prior results and input data stay intact.

## Addendum v1.1 before new answer generation

The initial vendor-v1.2 calibration exposed an absent/neutral definition ambiguity
on development cases. The batch had completed its validation split before stopping;
therefore all 24 cases are now treated as seen regression, NOT an unseen validation
set for subsequent rubric changes. Original outputs are retained unchanged.
vendor-v1.3 explicitly defines absent=brand absent and neutral=brand present without
own endorsement. It also restates original-versus-supplied evidence separation.
This addendum supersedes the earlier v1.2 choice for new phase2 diagnostics only;
it changes no improvement/answer prompt. New rubric results remain exploratory
until tested on a separately annotated, genuinely unseen answer set. No formal
full-scale run is authorized merely by passing these controlled checks.

## Post-diagnostic consistency audit

After new answers were generated, real-answer inspection found that the judge
sometimes inferred a brand from cited-source identity even though the answer had
no frozen brand alias. An explicit-brand consistency audit now flags this, keeping
raw predictions intact and withholding inconsistent recommendation summaries.
This is a post-diagnostic quality check, not a preregistered confirmatory result.
The joint metric deduplicates IDs, unlike legacy PAWC; target_pawc_same_policy is
saved for a consistent upper bound. Do not subtract scores with different policies.
