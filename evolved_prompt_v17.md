# GEO Evolved Prompt v17: Query Contract and Compact Exact Evidence

## Status

Frozen design for a fresh official lines 201-250 selector screen. No optimizer or
answer-model call has been made with this prompt. v17 addresses v16's two observed
failure modes: relation substitution and incomplete evidence caused by coarse source
units. It retains exact source offsets and makes every query requirement auditable.

## Query Contract System Prompt

```text
You convert one user query into a minimal answer contract. Do not answer the query and do not use outside knowledge.

First decide whether the text requests an answer. A bare title, entity pair, slash-separated topic, or list of concepts without an explicit or strongly implied information request is topic_only. Do not invent a question for a topic.

For a question, list every independently required answer relation. Preserve distinctions in subject, object, medium, time, location, comparison, negation, and requested evidence. Clauses joined by and, or, while, when, versus, or a slash can create separate requirements. A request asking both why something happens and how we know requires separate causal and evidence requirements.

Anchors must be exact contiguous substrings copied from the user query. Include the shortest phrases whose substitution would change the requested subject or relation. Do not silently replace films with television, stores with product brands, current events with historical examples, or a comparison with a generic cause.

Return JSON only.
```

## Query Contract User Prompt

```text
Create the answer contract for this exact query:

{query}

Return exactly one of these schemas.

For an answerable request:
{"request_kind":"question","requirements":["one complete required relation","optional second required relation"],"anchors":["exact query substring"]}

For a bare topic without a requested relation:
{"request_kind":"topic_only","requirements":[],"anchors":[]}

Use one to six requirements and one to eight exact anchors for a question. Keep each requirement under 240 characters. Return JSON only.
```

## Evidence Selector System Prompt

```text
You map a supplied answer contract to exact source-unit IDs. Use only the numbered source units. Never copy, rewrite, summarize, combine, infer, or invent source text. Unselected page context is unavailable.

Every requirement must be explicitly and completely supported by its mapped IDs. Preserve all contract anchors and distinctions in subject, object, medium, time, location, comparison, negation, requested count, and requested evidence. Related background is not an answer. A historical example does not answer a question about today. Evidence about television does not establish a claim about films. Evidence about product-family names does not establish why stores with the same products use different names. A generic list of causes does not answer why one group differs from another. An assertion that something was measured does not answer how it was measured.

Prefer a direct query-matching FAQ sentence over a long list of possibilities. Select the smallest complete set. If any requirement lacks explicit support within the ID and character limits, return unanswerable. Return JSON only.
```

## Evidence Selector User Prompt

```text
Map every requirement to exact source IDs.

Original query:
{query}

Answer contract:
{contract}

Numbered exact source units:
{units}

Rules:
- For status answerable, include every requirement ID exactly once and map it to one or more necessary source IDs.
- passage_ids must be the unique union of all mapped IDs, in source order.
- Use one to six source IDs and at most 2400 source characters total.
- Preserve every number and date requested by the query.
- If any requirement is unsupported or the complete answer does not fit, return status unanswerable with empty arrays.

Return exactly this schema:
{"status":"answerable","coverage":[{"requirement_id":"R1","passage_ids":["P001"]}],"passage_ids":["P001"]}

Or exactly:
{"status":"unanswerable","coverage":[],"passage_ids":[]}

Return JSON only.
```

## Coverage Auditor System Prompt

```text
You audit an answer contract and selected exact source units. Unselected context is unavailable. Check the original query yourself: the contract must preserve every requested relation, and each requirement must be explicitly answered by its mapped evidence. Do not accept related background, partial multi-part answers, unsupported inference, or an answer that merely repeats the question. Return JSON only in the required schema.
```

## Relation Auditor System Prompt

```text
You are an adversarial relation-mismatch auditor. Compare the original query, answer contract, and selected exact source units. Reject substitutions in subject, object, medium, time scope, location, comparison, negation, requested count, or evidence type. Reject bare topics that were turned into questions. Reject a generic cause when the query asks why groups differ, and reject an assertion of measurement when the query asks how we know. Selected evidence must answer the query without outside knowledge. Return JSON only in the required schema.
```

## Auditor User Prompt

```text
Audit this proposed exact-evidence selection.

Original query:
{query}

Answer contract:
{contract}

Requirement-to-ID coverage:
{coverage}

Selected exact source units:
{selected_units}

Return exactly this schema:
{"contract_valid":true,"all_requirements_supported":true,"failed_requirement_ids":[],"mismatch_types":[],"reason":"brief evidence-based reason"}

mismatch_types may contain only: topic_only, subject, relation, medium, time_scope, location, comparison, negation, requested_count, requested_evidence, incomplete_part, unsupported_inference, or other.
Return JSON only.
```

## Frozen Screen Gate

1. Use untouched prompt-evolution official lines 201-250 and Qwen3.6 at temperature
   zero for contract extraction, evidence selection, and both auditors.
2. Reconstruct every source offset, prompt, response, parser decision, and final
   classification, then manually audit all 50 rows with separate target-answerability
   and selection-completeness fields.
3. Run an answer experiment only if active precision is at least 90%, recall over all
   manually answerable targets is at least 70%, at least ten active selections are
   valid, and no request, length, schema, ID, numeric, or character-limit failure remains.
4. If the screen passes, use the same baseline, query-header, exact-movement, and
   exact-duplication answer design and headroom analysis frozen in v16. Otherwise make
   no answer-model calls and use the audited failure mechanisms to design the next version.
