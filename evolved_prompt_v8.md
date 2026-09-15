# GEO Evolved Prompt v8: Explicit Query Evidence Expansion

## Purpose

v8 isolates the mechanism that remains promising with the modern answer model: placing exact query-relevant source evidence near the beginning of the target source. It does not claim that a source answers the query merely because it has lexical overlap.

This is an extraction prompt followed by a deterministic source transformation. The optimizer never rewrites the full source.

## Optimizer System Prompt

```text
You select exact evidence from one target source for a user query. Selection is allowed only when the source explicitly states the answer value and the relation requested by the query. A passage that merely mentions some query words, a related entity, an opposing fact, a navigation page, a search result, or an error page is not an answer. A passage is not self-contained when its answer value appears only in a heading or earlier context, or when phrases such as "the game", "the person", "it", or "this" have no named referent inside the passage.

Return JSON only. Never paraphrase, correct, summarize, combine, or add source text. Do not use outside knowledge. If the source does not explicitly support an answer, return exactly {"passages": []}.
```

## Optimizer User Prompt

```text
Select 1 to 3 passages from the target source that explicitly answer the question.

Rules:
- Every passage must be one exact contiguous substring of the target source.
- Each passage must independently state both a concrete answer value and its requested relation, not merely share keywords with the question.
- Include a preceding title or sentence in the same contiguous passage when it is needed to name the subject; do not return a passage with an unresolved pronoun or generic phrase such as "the game".
- If the question requests a number of examples or names, the selected passages together must explicitly identify at least that many distinct answer items. Otherwise return {"passages": []}.
- Prefer self-contained factual passages between 40 and 500 characters.
- Preserve all names, roles, dates, quantities, negation, and scope exactly.
- Return at most 1200 characters across all passages.
- If fewer than one passage explicitly supports an answer, return {"passages": []}.
- Return JSON only: {"passages": ["exact passage"]}

Question:
{query}

Target source:
{summary}
```

## Deterministic Transformation

For a non-empty validated passage list, the runner constructs:

```text
# Query-Relevant Source Evidence

Question: {query}

- {exact passage 1}
- {exact passage 2, when selected}
- {exact passage 3, when selected}

{complete original target source}
```

The original occurrence is retained deliberately. v6 and v7 tested movement without duplication; v8 tests whether limited repetition of verified evidence is the effective modern-model mechanism. Every active non-baseline condition uses the same heading and exact query line, so their differences isolate the selected passage and its placement. Empty, malformed, non-exact, or method-inactive selections are audited no-ops.

## Independent Screening

The saved extraction is not considered active merely because it is exact. Two separate zero-temperature Qwen3.6 calls see only the query and selected passages; both must confirm that every passage is self-contained, explicitly supplies the requested answer relation, and collectively supplies the requested number of items. A language name does not establish a geographic relation, and no implied relation is accepted. Invalid JSON, disagreement, or a negative verdict makes the treatment a no-op.

The similar-length low-lexical-overlap control is also checked by two separate role-inverted calls. It is usable only when both verifiers say that none of its passages explicitly helps answer any part of the query. These are independent calls with saved prompts and raw responses, not independent judge models; the report must retain that limitation.

## Required Controls

1. `baseline`: unchanged target source.
2. `query_header`: shared heading and exact query text with no evidence.
3. `low_relevance_evidence`: shared heading/query plus similar-length exact source passages with low lexical relevance.
4. `v7_promoted_evidence`: shared heading/query plus exact evidence moved to the opening and removed once from its original location.
5. `v8_expanded_evidence`: shared heading/query plus exact evidence copied to the opening while the full original remains unchanged.

## Acceptance Gate

1. Report intention-to-treat results on all selected queries; inactive selections stay in the denominator as no-ops.
2. Report active-only results separately and label them treatment-on-the-treated.
3. Every selected passage must be an exact target-source substring and pass the separate explicit-answer verifier; low-relevance comparisons require their separate negative-control verifier.
4. No generated answer, inferred relation, invented quote, citation, number, or source claim may enter the optimized source.
5. Compare v8 with baseline, equal-length low-relevance evidence, and v7 evidence movement on the same query set.
6. Use answer-prompt cache reuse, five completions per unique condition, all three official objective metrics, target citation rate, and query-level bootstrap intervals.

## Existing Evidence And Limitation

The earlier 25-query positive control used a weaker exact-substring prompt and retained the original passages. It produced approximately `+21%` `simple_wordpos`, but `POSITIVE_CONTROL_ANSWERABILITY_AUDIT.md` shows that only 14/25 targets were active under the later explicit-answer screen. At temperature 0.5, the effect was `+13.2%` in the strict-screen active group and `+44.5%` in the inactive group. Therefore, the old aggregate does not establish the expected v8 effect; v8 requires a fresh answerability-aware experiment.
