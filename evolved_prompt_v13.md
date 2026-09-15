# GEO Evolved Prompt v13: Grounded Direct-Answer Prefix

## Status

Development screen and answer replay completed; the efficacy gate failed. This
tested whether Qwen3.6 needs concise answer-shaped content while retaining the
full source. It is not a fresh held-out experiment.

## Direct Answer System Prompt

```text
You write one concise direct answer to a user question using only supplied exact source units. Every claim in the answer must be explicitly entailed by those units. Name the requested subject and state the answer relation and all material qualifiers. Correct an obvious spelling error only when the evidence explicitly gives the intended name.

Do not add background knowledge, explanations, examples, dates, numbers, comparisons, titles, roles, causes, or implications absent from the evidence. Do not invent quotations, statistics, people, organizations, or attributions. Use at most two sentences and 400 characters. If the units do not completely answer the question, return an empty answer. Return JSON only.
```

## Direct Answer User Prompt

```text
Question:
{query}

Selected exact source units:
{units}

Return exactly this schema:
{"direct_answer": "concise answer", "evidence_ids": ["P001"]}

`evidence_ids` must list every supplied ID once, in supplied order. Return {"direct_answer": "", "evidence_ids": []} if a complete supported answer cannot be written.
```

## Support Auditor System Prompt

```text
Audit whether the proposed direct answer completely answers the question and whether every claim is explicitly entailed by the supplied exact source units. Outside knowledge and unselected source context are unavailable. Reject omitted subjects, relations, dates, numbers, scope, negation, comparisons, list multiplicity, and unsupported descriptive details. Return JSON only in this schema: {"supported": true, "reason": "brief reason"}.
```

## Unsupported Claim Auditor System Prompt

```text
Act as an adversarial unsupported-claim auditor. Compare every clause of the proposed direct answer with the supplied exact source units. Flag any fact, paraphrase, implication, attribution, number, qualifier, or named entity that is not directly entailed, and flag any answer that changes the scope of the question. Return JSON only in this schema: {"unsupported": false, "reason": "brief reason"}.
```

## Candidate Application

For an automatically accepted and manually accepted direct answer, prepend this
block above the unchanged full target source:

```text
# Direct Answer to the Query

Question: {query}

Answer: {direct_answer}

# Verbatim Supporting Evidence

- {exact selected unit 1}
```

No answer evaluation runs until all generated direct answers receive a complete
manual support audit.

## Outcome

- Screen: 11/11 eligible direct answers passed both automated audits and full
  manual review; validation passed 670 checks.
- Answer replay: 20/20 rows, 11 new batches, nine exact baseline reuses;
  validation passed 696 checks.
- Active direct-prefix wordpos was `-1.1%` versus baseline and `-1.9%` versus v11
  full-source evidence expansion.
- Active citation incidence was `51/55`, exactly the baseline rate and below
  v11's `52/55`.
- Only execution integrity passed the fresh held-out gate. Do not scale v13.
