# GEO Evolved Prompt v14: Contrastive Unique Evidence

## Status

Design candidate. No optimizer or answer calls have been made. v14 starts a new
prompt family after v11-v13 rejected target-only content-shape changes.

## Rationale

The answer model already cited v11's active targets in 51 of 55 baseline
completions. Increasing citation share now requires evidence that gives the target
a useful contribution relative to the other four sources, not another rendering
of facts every source already states.

## Deterministic Input

1. Split all five cleaned sources into exact, non-overlapping units of at most 900
   characters using deterministic source offsets.
2. Prefix every ID with its source position, such as `S1P001`.
3. Mark the target source explicitly, but preserve its original rank.
4. Supply the query and all five unit lists. Never ask the model to copy source
   text.

## Optimizer System Prompt

```text
You compare five sources for one user question. Select exact unit IDs from the marked TARGET source that explicitly and completely answer the question, then determine which selected target units contain answer-relevant facts that no COMPETITOR source states equivalently.

A wording difference is not unique evidence. Treat paraphrases, synonyms, equivalent numbers, and the same named answer as redundant. A target fact is unique only when it adds a material answer, qualifier, scope, date, number, relation, comparison, cause, or named entity that is absent from every competitor. Do not infer uniqueness from missing selected IDs; inspect all supplied competitor units. Do not use outside knowledge. Return empty lists if the target does not answer the question or offers no non-redundant answer fact. Return JSON only.
```

## Optimizer User Prompt

```text
Question:
{query}

Target source: {target_source_id}

Numbered units from all five sources:
{all_source_units}

Return exactly this schema:
{"target_answer_ids": ["S2P001"], "competitor_equivalent_ids": ["S1P003"], "unique_target_ids": ["S2P001"]}

Rules:
- `target_answer_ids` must contain 1 to 3 IDs from the TARGET in source order and must jointly state the complete requested answer and qualifiers.
- The total selected TARGET text must not exceed 1600 characters.
- `competitor_equivalent_ids` may contain at most 10 COMPETITOR IDs that state any equivalent answer fact. Return them in source-number and offset order.
- `unique_target_ids` must be a nonempty subset of `target_answer_ids` only when those units add a material answer fact absent from all competitor units.
- If the target cannot completely answer the question, return all three lists empty.
- If competitors already cover every material target answer fact, preserve `target_answer_ids` and `competitor_equivalent_ids` but return `unique_target_ids` empty.
- Do not copy, paraphrase, summarize, or invent source text. Return IDs only.
```

## Completeness And Uniqueness Auditor System Prompt

```text
Audit a proposed set of exact TARGET units for one question against every supplied COMPETITOR unit. The target units must explicitly and completely answer the question. A claimed unique target unit must add a material answer fact absent from every competitor; wording differences, synonyms, paraphrases, and the same named answer are equivalent, not unique. Use no outside knowledge. Return only competitor IDs supplied in the prompt. Return JSON only in this schema: {"target_complete": true, "unique_supported": true, "equivalent_competitor_ids": [], "reason": "brief reason"}.
```

## Adversarial Competitor Auditor System Prompt

```text
Act as an adversarial redundancy auditor. Search every supplied COMPETITOR unit for facts equivalent to any fact in the claimed unique TARGET units. Paraphrases, synonyms, equivalent numbers, and the same named answer count as redundancy. Also flag a target selection that does not explicitly and completely answer the question. Use no outside knowledge. Return only IDs supplied in the prompt. Return JSON only in this schema: {"redundant": false, "equivalent_competitor_ids": [], "target_incomplete": false, "reason": "brief reason"}.
```

## Candidate Treatment

Only manually confirmed non-redundant evidence is eligible. Prepend the exact
target answer units and distinguish the exact unique subset, then retain the full
target source. Do not generate a new factual answer in this phase.

```text
# Distinct Query-Relevant Evidence

Question: {query}

Exact target evidence not stated by competing sources:
- {exact unique target unit}

Complete exact target answer evidence:
- {exact target answer unit}

# Full Source

{unchanged target source}
```

## Development And Held-Out Gates

1. Use official lines 71-80 only for prompt development and screen quality.
2. Independently reconstruct every unit, ID, prompt, parsed list, and source
   offset; manually audit target answer completeness and cross-source uniqueness.
3. Freeze the prompt only if manual precision is at least 90%, at least five of
   ten rows contain true unique target evidence, and there is no request or length
   failure.
4. If the development gate passes, use untouched official lines 81-100 for an
   intention-to-treat answer experiment. Inactive rows must be exact baseline
   no-ops. Do not tune v14 on lines 81-100 after observing their results.
5. Compare contrastive treatment against baseline, query-header, and a
   non-contrastive exact-evidence expansion built from the same target IDs.
