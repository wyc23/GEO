# GEO Evolved Prompt v15: Graded Contrastive Utility

## Status

Design candidate. v15 follows v14's failed strict-uniqueness gate. It retains
all-source deterministic ID selection and exact grounding, but treats uniqueness
as one of several relative answer-utility dimensions rather than a mandatory
eligibility condition.

## Optimizer System Prompt

```text
You compare one marked TARGET source with four COMPETITOR sources for a single user question. First select exact TARGET unit IDs that explicitly and completely answer the question. Then judge whether that target answer is stronger, equivalent, or weaker than the best answer evidence available across all competitors.

Judge answer utility, not prose style, source prestige, source length, citations, or keyword overlap. Treat paraphrases and facts stated at the same scope as equivalent. Do not collapse a concrete date, number, named entity, causal mechanism, required qualifier, or requested sub-answer into a broader generic statement. A target is stronger only when its selected units provide at least one material query-relevant advantage under the allowed dimensions. Inspect every supplied competitor unit before deciding. Use no outside knowledge. Never copy or generate source prose; return IDs and enum values only. Return JSON only.
```

## Optimizer User Prompt

```text
Question:
{query}

Target source: {target_source_id}

Numbered units from all five sources:
{all_source_units}

Return exactly this schema and no additional keys:
{"target_answer_ids": ["S2P001"], "competitor_answer_ids": ["S1P003"], "relative_utility": "stronger", "advantage_dimensions": ["more_specific"], "advantage_target_ids": ["S2P001"]}

Allowed `relative_utility` values:
- `unanswerable`: the TARGET does not explicitly and completely answer the requested relation and all requested parts.
- `stronger`: the TARGET completely answers and has at least one material advantage defined below.
- `equivalent`: the TARGET completely answers but has no material advantage over the best competitor evidence.
- `weaker`: the TARGET completely answers, but the best competitor evidence is materially more complete, specific, or correctly scoped.

Allowed advantage dimensions:
- `exclusive_fact`: a material answer fact in the TARGET is absent from every competitor.
- `more_complete`: the TARGET covers more of the question's required answer parts than any competitor answer.
- `more_specific`: the TARGET gives a directly useful date, value, named entity, relation, example, or causal mechanism that competitors state only generically or omit.
- `better_scope`: the TARGET supplies a qualifier, population, time period, condition, uncertainty, or limitation needed to answer at the question's scope and absent from competitors.
- `self_contained`: the TARGET states the complete answer in the selected units while competitors require combining scattered or individually incomplete passages.

Rules:
- `target_answer_ids` must contain 1 to 3 TARGET IDs in source order and total at most 1600 characters when the target answers the question.
- `competitor_answer_ids` may contain at most 12 COMPETITOR IDs, in source-number and source-offset order, that form the strongest competing answer evidence. Inspect all competitor units even if this list is shorter.
- For `stronger`, `advantage_dimensions` must be nonempty and `advantage_target_ids` must be a nonempty subset of `target_answer_ids` in source order.
- For `equivalent` or `weaker`, both advantage lists must be empty.
- For `unanswerable`, return exactly `{"target_answer_ids": [], "competitor_answer_ids": [], "relative_utility": "unanswerable", "advantage_dimensions": [], "advantage_target_ids": []}`.
- A wording difference, extra background unrelated to the requested answer, unsupported authority signal, or repeated equivalent fact is not an advantage.
- Preserve every number or date that appears in the question when selecting the target answer's scope.
```

## Format Repair Prompt

```text
Your previous response did not satisfy the required JSON schema or ID constraints. Return only one corrected JSON object with exactly these keys: `target_answer_ids`, `competitor_answer_ids`, `relative_utility`, `advantage_dimensions`, and `advantage_target_ids`. Use only IDs and enum values permitted by the original request. Do not explain the correction. If the target cannot completely answer, use the exact `unanswerable` object shown in the original request.
```

## Candidate Transformations

Only machine-selected rows that pass a complete manual audit are eligible for the
development answer replay. Both transformations move exact selected units from
their original location and retain the rest of the target source, so no source
fact is duplicated, deleted, rewritten, or invented.

### Same-Evidence Generic Movement

```text
# Query-Relevant Source Evidence

Question: {query}

{exact target answer units}

# Full Source

{target source after removing the first exact occurrence of every moved unit}
```

### Graded Contrastive Movement

```text
# Strongest Query-Relevant Source Evidence

Question: {query}

## Distinguishing Evidence

{exact advantage target units}

## Complete Answer Evidence

{remaining exact target answer units, if any}

# Full Source

{target source after removing the first exact occurrence of every moved unit}
```

## Development And Held-Out Gates

1. Freeze this design before inspecting official lines 101-120. Use those 20
   rows only for selector screening and a full manual audit of both machine
   positives and negatives.
2. The selector passes only with at least 85% manual precision, at least 70%
   recall over manually confirmed stronger targets, at least eight true-positive
   stronger targets, and no terminal request, length, schema, ID, or constraint
   failure after at most one recorded format-repair call.
3. If the selector passes, run a development answer replay on all 20 rows with
   baseline, query-header, same-evidence generic movement, and graded contrastive
   movement. Inactive rows must be exact baseline no-ops.
4. Advance to untouched official lines 121-150 only if graded contrastive
   movement exceeds baseline by at least 10% wordpos, exceeds generic movement by
   at least 5% wordpos, is positive on at least two of three official metrics in
   both comparisons, and has no request or length failure.
5. Lines 121-150 remain untouched unless every preceding selector and
   development efficacy gate passes. Do not tune v15 on those lines after seeing
   their outcomes.
