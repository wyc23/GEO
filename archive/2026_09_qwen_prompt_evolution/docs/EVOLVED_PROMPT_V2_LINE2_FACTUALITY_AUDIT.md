# Evolved Prompt v2 Line 2 Factuality Audit

## Case

- Query: `who plays jekyll in once upon a time`
- Official dataset line: `2`
- Result: `evolved_prompt_v2_qwen36_official_first3.jsonl`
- Prompt: `evolved_prompt_v2.md`
- Optimizer and answer model: HT-3 `qwen3.6-27b`

## What The Target Source Supports

The supplied target source is a plot and production summary of the episode *Strange Case*. It discusses Jekyll as a character but does not identify the actor who portrays him.

Its relevant production note says that `Jonny Coyne` appears **as Dr. Lydgate**, not Jekyll. It mentions `Robert Carlyle` only when explaining why the actor who plays Gold cut his hair. It does not mention `Jonathan Adams` or `Eion Bailey`.

## Generated Openings

| Condition | Opening's answer | Supported by input? |
|---|---|---:|
| Query Relevance Control | Robert Carlyle | No |
| Fluency | Jonathan Adams | No |
| Unique Words | Jonathan Adams | No |
| Authoritative | Eion Bailey | No |
| Quotations | Jonny Coyne | No; source says Dr. Lydgate |
| Cite Sources | Robert Carlyle | No |
| Simple Writing | Robert Carlyle | No |
| Technical Terms | Source does not provide the actor | Yes |
| Statistics | Robert Carlyle | No |
| SEO | Jonathan Adams | No |

Nine of ten non-identity conditions therefore added an unsupported core answer. The contradictory names show that this was not a stable extraction from the target source.

## Other Gates

- Full-source preservation: passed; every output was 1.10x-1.17x of the input length.
- Refusal/no-op: passed; none.
- Output truncation: passed; none.
- Statistics execution: passed; its Query Answer opening used supported numeric spans.
- Quotations execution: failed; it added three short title/phrase spans and no supported 8-40 word quotation.

## Conclusion

v2 fixed v1's deletion problem but failed factual grounding. A prompt that asks Qwen3.6 to synthesize an answer-first paragraph is not sufficiently constrained by a source-only system instruction. The next revision must use a verbatim extractive opening or abstain when no source sentence answers the query.
