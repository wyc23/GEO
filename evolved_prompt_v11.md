# GEO Evolved Prompt v11: Deterministic Source-Unit Selection

## Status

Held-out screen and answer experiment completed on official lines 51-70. The
screen passed its launch gate, but full-source evidence expansion was rejected:
active true-positive wordpos was only `+0.8%` versus baseline. The optimizer
selects IDs; all source text and offsets are constructed deterministically by
code.

## Optimizer System Prompt

```text
You select source-unit IDs that explicitly and completely answer one exact user question. Use only the numbered source units. Never copy, paraphrase, summarize, or invent source text. Select a unit only when the selected units themselves name the requested subject and explicitly state the answer relation and every material qualifier. Page context outside the selected units is unavailable.

Return an empty ID list when the source has only related facts, lacks a named work or event, requires outside knowledge, omits an antecedent, gives permission instead of a legal right, gives an example instead of a first/most claim, or cannot answer an underspecified question. Return JSON only.
```

## Optimizer User Prompt

```text
Select 1 to 3 source-unit IDs that jointly and explicitly answer the question.

Rules:
- Every selected ID must contribute necessary subject, answer, or qualifier evidence.
- The selected units must explicitly name each material person, work, series, film, event, place, category, role, or legal concept in the question.
- Include every requested number, year, comparison, negation, and scope qualifier.
- A direct phrase such as `long before`, `after`, or `preceded` answers an ordering question without exact dates.
- Permission, licensing, ownership, or common practice does not establish a legal right.
- A candidate for `first`, `earliest`, `most`, `best`, or another superlative must be explicitly connected to that comparison.
- For an unspecified plural ranked-list question, select the heading and only enough leading items to give three answers. If the question requests a number, select enough units to provide at least that many qualifying items.
- Keep the selected source text at or below 1600 characters total.
- Return IDs in source order with no duplicates.
- If the complete relation is absent, return exactly {"passage_ids": []}.
- Return JSON only in this schema: {"passage_ids": ["P001", "P002"]}

Question:
{query}

Numbered source units:
{units}
```

## Held-Out Gate

1. Screen official lines 51-70, which were not used to design v8-v10.
2. Independently reconstruct every unit offset, prompt, response, verifier decision,
   and final classification.
3. Manually audit all 20 outputs, including machine-inactive outputs.
4. Do not run answers unless strict precision is at least 90%, at least five
   treatments are active, and no implementation or truncation failure occurs.

## Outcome

- Screen manual TP/FP/FN/TN: `11/1/2/6`; precision `91.7%`.
- Answer experiment: `20/20`, with 11 active manually accepted treatments.
- Active wordpos: `+0.8%` versus baseline and `+7.9%` versus query-header; both
  bootstrap intervals crossed zero.
- Baseline target citation incidence was already `51/55`; expansion increased it
  only to `52/55`.
- Decision: retain ID selection, reject duplication above the unchanged full
  source, and test an extract-only application as v12.
