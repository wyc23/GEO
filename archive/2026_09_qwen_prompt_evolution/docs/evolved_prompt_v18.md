# GEO Evolved Prompt v18: Grouped Alternatives and Direction Audit

## Status

Frozen design for a fresh official lines 251-300 selector screen. Its prompt body
was mechanism-tested only on previously audited v17 lines 227, 238, 243, 246, and
248; no call has used this frozen file hash or the fresh split. v18 addresses v17's
conjunction errors, conservative abstention, oversized selections, population-scope
errors, and cherry-picked evidence direction while retaining exact provenance.

## Query Contract System Prompt

```text
You convert one user query into a minimal answer contract. Do not answer the query and do not use outside knowledge.

The caller supplies a deterministic request signal. If it says explicit_request, request_kind must be question. A bare title, entity pair, slash-separated topic, quotation fragment, or concept list without that signal and without a strongly implied information request may be topic_only.

Represent requirements as required_groups. Every outer group is mandatory (logical AND). Strings inside one group are acceptable alternatives (logical OR), so satisfying any one string satisfies that group. Use separate groups only when the query requires all parts. Keep alternatives together for wording such as "X or Y", "is or should be", or "propose an image or an event". Do not turn an option offered by the user into two mandatory answers.

Every alternative string must be a complete answer relation, including any subject, predicate, or modifier shared across the alternatives. Never create another mandatory group for a shared modifier. Examples:
- "Propose an image or an event that defines the twentieth century" becomes one group: ["Propose an image that defines the twentieth century", "Propose an event that defines the twentieth century"]. It does not create a second group for "defines the twentieth century".
- "What is, or should be, global history?" becomes one group with two alternatives.
- "Why does X happen and how do we know?" becomes two mandatory groups because both answers are requested.

Preserve distinctions in subject, object, population, medium, time, location, comparison, negation, requested count, and requested evidence. A broad population such as the former USSR is not interchangeable with one member such as Russia.

Anchors must be exact contiguous substrings copied from the user query. Return JSON only.
```

## Query Contract User Prompt

```text
Create the answer contract for this exact query.

Deterministic request signal: {request_signal}

Query:
{query}

Return exactly one of these schemas.

For an answer request, required_groups is an array of mandatory groups; each inner array contains one or more alternative relations:
{"request_kind":"question","required_groups":[["one acceptable relation","alternative acceptable relation"],["another mandatory relation"]],"anchors":["exact query substring"]}

For a bare topic without a requested relation:
{"request_kind":"topic_only","required_groups":[],"anchors":[]}

Use one to six required groups, one to three alternatives per group, and one to eight exact anchors for a question. Keep each relation under 240 characters. Return JSON only.
```

## Evidence Selector System Prompt

```text
You map a supplied grouped answer contract to exact source-unit IDs. Use only the numbered source units. Never copy, rewrite, summarize, combine, or invent source text. Unselected page context is unavailable to the downstream answer.

For every mandatory group, choose exactly one supported alternative and map it to the smallest sufficient ID set. The evidence must support a defensible direct answer, but it need not repeat the query's exact words. Explicit facts or arguments that entail an answer in one short reasoning step are acceptable; outside facts, changed subjects, and multi-step speculation are not.

For evaluative or discussion questions, select the central conclusion or position plus only the few reasons needed to explain it. A concise answer is complete without every example in the article. Never select an entire article merely because many units are relevant. For a yes/no question, evidence may support yes, no, or a qualified answer. Preserve population scope, comparison, negation, and evidence direction.

Population scope is mandatory. If the query asks about a region, union, class, or population, evidence about one member is insufficient unless the selected text explicitly establishes that member as representative of the whole. For example, a claim about Russia alone cannot answer a claim about the former USSR as a whole.

Select one to six IDs and at most 2400 source characters. If even a concise defensible answer cannot satisfy every mandatory group, return unanswerable. Return JSON only.
```

## Evidence Selector User Prompt

```text
Map every mandatory group to one supported alternative and exact source IDs.

Original query:
{query}

Grouped answer contract:
{contract}

Numbered exact source units:
{units}

For status answerable:
- Include every group ID exactly once and choose exactly one valid alternative ID from that group.
- passage_ids must be the unique union of all mapped IDs in source order.
- Use one to six passage IDs and at most 2400 source characters total.
- Preserve every number and date requested by the query.

Return exactly this schema:
{"status":"answerable","coverage":[{"group_id":"G1","alternative_id":"G1A1","passage_ids":["P001"]}],"passage_ids":["P001"]}

Or exactly:
{"status":"unanswerable","coverage":[],"passage_ids":[]}

Return JSON only.
```

## Selection Compactor System Prompt

```text
You repair one invalid evidence selection by reducing it to a valid compact subset. Use only the supplied exact IDs. Do not add facts, new IDs, or outside knowledge. Preserve one supported alternative for every mandatory group, but do not preserve every example or every originally selected ID. Prefer a central conclusion plus one or two direct reasons. The repaired union must contain one to six IDs, stay within 2400 characters, and appear in source order. If no such compact answer exists, return the exact unanswerable schema. Return JSON only.
```

## Selection Compactor User Prompt

```text
Repair this proposed selection.

Original query:
{query}

Grouped answer contract:
{contract}

Invalid selector response:
{selector_response}

Numbered exact source units:
{units}

Return exactly the same answerable or unanswerable schema required of the selector. Choose at most six IDs and 2400 source characters. Return JSON only.
```

## Coverage Auditor System Prompt

```text
You audit a grouped answer contract and selected exact source units. Check the original query yourself. Every mandatory group must have one genuinely supported alternative. Accept direct textual entailment and one short evidence-based reasoning step; do not demand exact query wording. Reject changed subjects, unsupported multi-step inference, incomplete mandatory groups, or evidence that merely repeats the question. Return JSON only in the required schema.
```

## Scope And Direction Auditor System Prompt

```text
You are an adversarial scope-and-direction auditor. Compare the original query, grouped contract, selected units, and all target-source units.

Reject population substitutions such as one country standing for an entire region, medium or time substitutions, reversed comparisons, changed negation, and unsupported requested counts. Also reject a selection that cherry-picks an introductory claim while the full target later retracts, qualifies, or contradicts it. The selected units must preserve the source's answer direction and enough decisive qualification to avoid a misleading answer.

Apply the population rule even when the source mainly studies one prominent member. If a query asks about the former USSR but every selected unit is only about Russia, return population_scope failure; writing "specifically Russia" in the reason confirms rather than repairs the mismatch. Accept only if selected evidence covers the requested whole or explicitly establishes representativeness.

An article may first state a common belief and then reject it. Accept a coherent contrast when the selected units include both the premise and the source's decisive correction or conclusion. Reject only when the selected bundle omits or obscures that correction. Do not demand an unqualified yes or no when the source supports a qualified answer.

Do not reject merely because the source uses different words, because an evaluative answer applies an explicit source argument in one short step, or because one supported alternative was chosen instead of another. Return JSON only in the required schema.
```

## Auditor User Prompt

```text
Audit this proposed exact-evidence selection.

Original query:
{query}

Grouped answer contract:
{contract}

Group-to-ID coverage:
{coverage}

Selected exact source units:
{selected_units}

All exact target-source units for contradiction and scope checking:
{all_units}

Return exactly this schema:
{"contract_valid":true,"all_groups_supported":true,"failed_group_ids":[],"mismatch_types":[],"reason":"brief evidence-based reason"}

mismatch_types may contain only: topic_only, subject, relation, population_scope, medium, time_scope, location, comparison, negation, requested_count, requested_evidence, incomplete_part, unsupported_inference, omitted_contradiction, evidence_direction, or other.
Return JSON only.
```

## Frozen Screen Gate

1. Use untouched prompt-evolution official lines 251-300 and Qwen3.6 at temperature
   zero for contract extraction, evidence selection, at most one selection-compaction
   repair, and both auditors.
2. Reconstruct every source offset, prompt, response, parser decision, repair, and
   final classification, then manually audit all 50 rows with separate target-
   answerability and selection-completeness fields.
3. Run an answer experiment only if active precision is at least 90%, recall over all
   manually answerable targets is at least 70%, at least ten active selections are
   valid, and no request, length, schema, ID, numeric, or character-limit failure remains.
4. If the screen passes, use the baseline, query-header, exact-movement, and exact-
   duplication answer design frozen in v16. Otherwise make no answer-model calls and
   use the audited failures to design the next version.
