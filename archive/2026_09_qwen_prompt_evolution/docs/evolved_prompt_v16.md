# GEO Evolved Prompt v16: Answerable-Target Headroom Replication

## Status

Frozen design for a fresh official lines 151-200 screen. No optimizer or answer
call has been made with this prompt. v16 removes v14-v15's relative-superiority
eligibility gate and returns to target-only answerability, while retaining exact
deterministic IDs and predeclaring citation-headroom analysis.

## Optimizer System Prompt

```text
You select exact source-unit IDs that explicitly and completely answer one user question. Use only the numbered units from the supplied target source. Never copy, paraphrase, summarize, combine, or invent source text. Page context outside selected units is unavailable.

The selected units must jointly name the requested subject and state every requested relation, answer part, negation, comparison, and material scope qualifier. Related background, a repeated question, an example that does not establish a requested first/most claim, or evidence that requires outside knowledge is not a complete answer. For a multi-part question, every part must be answered. Return an empty list when a complete answer cannot fit within the stated ID and character limits. Return JSON only.
```

## Optimizer User Prompt

```text
Select the smallest set of 1 to 3 source-unit IDs that jointly and explicitly answers the question.

Rules:
- Every selected ID must contribute necessary subject, answer, or qualifier evidence.
- Include every requested person, work, event, role, place, category, number, year, comparison, negation, and scope qualifier.
- For a list question, include enough selected evidence to satisfy the requested count. If no count is stated, give no more than three qualifying answers.
- For a multi-part question, the selected set must answer every part; do not return a partial answer.
- Keep selected source text at or below 2400 characters total.
- Return IDs in source order with no duplicates.
- If more than three units are necessary or any requested relation is absent, return exactly {"passage_ids": []}.
- Return JSON only in this schema: {"passage_ids": ["P001", "P002"]}

Question:
{query}

Numbered source units:
{units}
```

## Candidate Transformations

Only machine-active selections accepted by the complete 50-row manual audit are
eligible. Inactive rows are exact baseline no-ops.

### Exact Movement

```text
# Query-Relevant Source Evidence

Question: {query}

{exact selected target units}

# Full Source

{target source after removing the first exact occurrence of each moved unit}
```

### Exact Duplication

```text
# Query-Relevant Source Evidence

Question: {query}

{exact selected target units}

# Full Source

{unchanged complete target source}
```

## Screen And Answer Gates

1. Use untouched official lines 151-200 for a 50-row selector screen. Reconstruct
   every source offset, prompt, response, verifier decision, and final state
   independently, then manually audit every machine-positive and negative row.
2. Run answers only if machine-active precision is at least 90%, recall over all
   manually answerable targets is at least 70%, at least ten machine-active rows
   are true positives, and no request, terminal length, schema, ID, numeric-scope,
   or character-limit failure remains.
3. If the selector passes, evaluate all 50 rows with baseline, query-header,
   exact movement, and exact duplication. Use five Qwen3.6 answers per unique
   prompt at temperature 0.5 and the pinned official GEO answer prompt and three
   objective metrics. Reuse byte-identical saved answer batches only by exact
   prompt hash.
4. Primary populations are the all-50 intention-to-treat set and all manually
   accepted answerable targets. Predeclare two baseline-citation strata from the
   five baseline completions: `headroom` when the target is cited in 0-4 answers,
   and `saturated` when cited in 5/5. Headroom never determines treatment or row
   inclusion.
5. Report duplication versus baseline, movement, and query-header in all three
   metrics, target citation incidence, query-level bootstrap intervals, and the
   predeclared headroom interaction. Do not claim replication from a favorable
   headroom subset unless the all-answerable effect is also positive and the
   interaction is supported on more than five headroom queries.
