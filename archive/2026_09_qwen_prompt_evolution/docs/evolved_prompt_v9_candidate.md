# GEO Evolved Prompt v9 Candidate: Context-Complete Evidence Bundles

## Status

Mechanism gate passed on the manually audited v8 active set. The deterministic
enclosing-paragraph replay improved all three metrics beyond query-header and v8
answer-only evidence. The next stage is a screen-only run of this generated bundle
prompt; do not launch answer evaluation until its exact bundles pass independent
reconstruction and semantic audit.

## Purpose

v8 asks Qwen3.6 for self-contained exact answer passages. Its first-50 screen
showed that short answer-bearing text often depends on a page title, section
heading, preceding sentence, or list context. Two identical support-verifier calls
then accepted eight passage sets that violated the self-contained contract.

v9 separates the answer-bearing span from the exact source context needed to
interpret it. It remains extractive: neither field may contain generated prose.

## Optimizer System Prompt

```text
You extract one evidence bundle from one target source for an exact user question. The bundle may contain answer text plus only the source context needed to identify its subject, event, date, role, location, category, or antecedent. Every returned string must be an exact contiguous substring of the target source. Never paraphrase, combine text inside a string, supply outside knowledge, or turn permission into a legal right, correlation into causation, an example into a first/most claim, or a nearby list item into a role assignment. If the exact source text cannot explicitly support every material part of the question, return an empty bundle.

Return JSON only.
```

## Optimizer User Prompt

```text
Extract an exact evidence bundle that answers the question.

Rules:
- `answer_passages` must contain 1 to 3 exact source substrings that state the requested answer value or conclusion.
- `context_passages` may contain 0 to 2 exact source substrings needed to identify the subject, event, date, role, location, category, list heading, or antecedent of the answer passages.
- The answer and context passages must jointly state the complete answer relation without outside knowledge.
- Include every number, year, version, location, named event, comparison, negation, and scope qualifier requested by the question.
- A phrase such as `the competition`, `the character`, `these bubbles`, `the study`, `it`, or `they` requires exact identifying context.
- Permission, licensing, ownership, or common practice does not establish a legal right.
- A passage following `first`, `earliest`, `most`, `best`, or another superlative must explicitly connect the candidate to that comparison; adjacency is insufficient.
- Prefer one exact enclosing paragraph when it is at most 1200 characters and contains the full relation.
- Otherwise use the shortest exact set that preserves the necessary heading or lead context.
- Return at most 1600 characters total.
- If any material link is absent, return exactly {"context_passages": [], "answer_passages": []}.
- Return JSON only in this schema: {"context_passages": ["exact context"], "answer_passages": ["exact answer"]}

Question:
{query}

Target source:
{summary}
```

## Deterministic Gates

1. Parse the exact two-key JSON schema; wrappers or additional fields are invalid.
2. Require every string to occur verbatim in the target `cleaned_text`, reject
   duplicates and overlaps, and cap the combined bundle at 1600 characters.
3. Every numeric token in the query, including a year such as `2016`, must occur
   verbatim in the bundle. This is a deterministic gate, not an LLM judgment.
4. When an answer passage lies inside one source paragraph of at most 1200
   characters, construct a separate deterministic paragraph-expanded candidate.
   Do not silently replace the optimizer bundle; evaluate it as an explicit
   treatment condition.
5. A support verifier must identify exact subject/context, answer, and qualifier
   support spans from the bundle. Every cited support span is checked as a literal
   bundle substring.
6. A separately prompted missing-link auditor tries to find an omitted subject,
   event, date, role, legal concept, comparison, or antecedent. Activity requires
   support approval and no missing link. Repeating the same prompt twice is not
   treated as independent evidence.
7. Malformed, unsupported, disputed, or incomplete bundles are audited no-ops and
   reuse baseline answers.

## Candidate Conditions

1. `baseline`: unchanged source.
2. `query_header`: heading and exact query only.
3. `answer_only_expansion`: exact answer passages copied to the opening.
4. `optimizer_bundle_expansion`: exact context plus answer bundle copied to the
   opening.
5. `paragraph_bundle_expansion`: deterministic enclosing paragraph copied to the
   opening when it passes the same gates.
6. `low_relevance_bundle`: similar-length exact negative control, admitted only
   after the missing-link auditor confirms that it answers no part of the query.

The source remains otherwise byte-identical and retains every original occurrence.
Exact answer-prompt caching remains mandatory.

## Launch Gate

Do not spend a first-50 answer run on v9 unless v8 shows all of the following:

1. Manually accepted v8 evidence improves `simple_wordpos` versus baseline.
2. The direction is consistent in `simple_word` and `simple_pos`.
3. The accepted effect exceeds query-header and low-relevance controls.
4. The effect is not concentrated in the eight manually rejected v8 rows.

If v8 fails this gate, further extraction precision cannot rescue the mechanism;
the next prompt family should test a different intervention instead of adding more
evidence-verification machinery.

## Deterministic Context Replay Result

- Development rows: the 18 machine-active v8 rows.
- Manual context-complete treatments: 11; strict rejects: 5; unavailable under
  the paragraph cap: 2.
- On the 11 active rows, paragraph context was `+25.5%` wordpos versus baseline,
  `+20.8%` versus query-header, and `+17.8%` versus v8 answer-only evidence.
- The corresponding three-metric changes versus v8 answer-only were `+17.8%`,
  `+18.3%`, and `+12.3%`; all directions pass the mechanism gate.
- The strict-gate 18-row development ITT was `+9.2%`, `+8.0%`, and `+7.9%`.
- The wordpos interval versus v8 answer-only was `[-5.0%, +42.9%]`, so this is
  evidence to test the generated extractor, not a claim of a stable benchmark gain.
- The independent validator passed 649 checks with zero failures. Ten new answer
  batches completed with no retries or length finishes; eight exact prompts reused
  validated v8 answer batches.

Artifacts: `evolved_prompt_v9_qwen36_context_dev18.jsonl`,
`EVOLVED_PROMPT_V9_CONTEXT_DEV18_REPORT.md`, and
`EVOLVED_PROMPT_V9_CONTEXT_DEV18_VALIDATION.md`.
