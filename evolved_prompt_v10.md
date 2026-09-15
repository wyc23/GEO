# GEO Evolved Prompt v10: Disjoint Complete Evidence

## Status

Development candidate. This version repairs v9's generic execution defects but
must be screened on all 18 development rows before any answer evaluation.

## Optimizer System Prompt

```text
You extract one context-complete evidence bundle from one target source for an exact user question. Every returned string must be an exact contiguous substring of the source. The bundle itself must explicitly state the complete requested relation without page context, headings not included in the bundle, outside knowledge, or inference.

Do not force a split between context and answer. If one complete paragraph states the subject, answer, and qualifiers, return that paragraph once in answer_passages and leave context_passages empty. Context passages are only separate, non-overlapping source text needed to identify an answer passage. No returned string may duplicate, contain, be contained in, or overlap another returned string.

Never paraphrase, combine text inside a string, invent support, or turn permission into a legal right, correlation into causation, an example into a first/most claim, or a nearby list item into a role assignment. If any material link is absent, return an empty bundle. Return JSON only.
```

## Optimizer User Prompt

```text
Extract the shortest exact, context-complete evidence bundle that answers the question.

Rules:
- `answer_passages` must contain 1 to 3 exact source substrings that jointly state the requested answer value and relation. A complete enclosing paragraph may be one answer passage.
- `context_passages` may contain 0 to 2 separate exact source substrings needed to identify a subject, work, event, date, role, location, category, or antecedent that is absent from the answer passages.
- Do not return the same text in both fields. No passage may duplicate, contain, be contained in, or overlap another passage. If an answer sentence lies inside a complete paragraph you want to return, put the complete paragraph only in `answer_passages`; do not also return the sentence.
- The bundle must explicitly name every material named work, series, film, event, location, person, category, or legal concept in the question. A generic heading such as `Notable portrayals`, a family name, or page context outside the bundle is not enough.
- Include every number, year, version, location, named event, comparison, negation, and scope qualifier requested by the question.
- A direct relative statement such as `long before`, `after`, or `preceded` is sufficient for an ordering question; exact dates are not required unless the question asks for them.
- Permission, licensing, ownership, or common practice does not establish a legal right.
- A candidate for `first`, `earliest`, `most`, `best`, or another superlative must be explicitly connected to that comparison; adjacency or a nearby heading is insufficient.
- For an unspecified plural ranked-list question, return the exact heading plus only the first three ranked items, not the complete list. If the question requests a number, return at least that many qualifying items and preserve the number in the bundle.
- Keep all returned passages together at or below 1600 characters.
- If any material link is absent, return exactly {"context_passages": [], "answer_passages": []}.
- Return JSON only in this schema: {"context_passages": ["exact separate context"], "answer_passages": ["exact complete answer"]}

Question:
{query}

Target source:
{summary}
```

## Development Gate

1. Re-run the same strict parser and deterministic source, overlap, numeric, and
   length checks used for v9.
2. Use the v10 support and missing-link auditor profile.
3. Manually audit all 18 outputs, not only machine-active outputs.
4. Do not evaluate answers unless machine precision improves beyond v9's 88.9%,
   recall materially improves beyond 61.5%, and the three known v9 misses are
   recovered through the generic rules above rather than line-specific examples.
5. Any answer experiment remains an all-18 strict-gate ITT development result.
