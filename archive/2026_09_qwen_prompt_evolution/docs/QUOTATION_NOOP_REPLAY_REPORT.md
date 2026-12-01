# Quotations No-op Replay

## Design

- Input diagnostics: `official_geo_refined_qwen36_first10_diagnostics.jsonl`
- Cases: the five normalized no-ops from the refined Quotations first-10 run
- Prompt: exact stored system and user messages; no prompt edits
- Repeats per model/temperature/case: `2`
- Parser: exact fenced-output extraction from the pinned public GEO code

## Aggregate Results

| Model | Temperature | Calls | Raw no-op | Parsed no-op | Parser changed raw | Changed with new quoted span | Refusal | Length finish |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `qwen3.6-27b` | 0 | 10 | 10 | 10 | 0 | 0 | 0 | 0 |
| `qwen3.6-27b` | 0.7 | 10 | 6 | 7 | 1 | 1 | 0 | 0 |
| `qwen3.8-27b-unsensored` | 0 | 10 | 10 | 10 | 0 | 0 | 0 | 0 |
| `qwen3.8-27b-unsensored` | 0.7 | 10 | 6 | 6 | 0 | 3 | 0 | 0 |

## Per-case Results

Counts below are normalized no-ops across repeats.

| Line | Query | Model | Temperature | No-op / repeats | New quoted span / repeats |
|---:|---|---|---:|---:|---:|
| 1 | mention the names of any 3 famous folklore sports in karnataka state | `qwen3.6-27b` | 0 | 2/2 | 0/2 |
| 1 | mention the names of any 3 famous folklore sports in karnataka state | `qwen3.6-27b` | 0.7 | 2/2 | 0/2 |
| 1 | mention the names of any 3 famous folklore sports in karnataka state | `qwen3.8-27b-unsensored` | 0 | 2/2 | 0/2 |
| 1 | mention the names of any 3 famous folklore sports in karnataka state | `qwen3.8-27b-unsensored` | 0.7 | 1/2 | 1/2 |
| 2 | who plays jekyll in once upon a time | `qwen3.6-27b` | 0 | 2/2 | 0/2 |
| 2 | who plays jekyll in once upon a time | `qwen3.6-27b` | 0.7 | 1/2 | 0/2 |
| 2 | who plays jekyll in once upon a time | `qwen3.8-27b-unsensored` | 0 | 2/2 | 0/2 |
| 2 | who plays jekyll in once upon a time | `qwen3.8-27b-unsensored` | 0.7 | 2/2 | 0/2 |
| 6 | how many mla and mp seats in telangana | `qwen3.6-27b` | 0 | 2/2 | 0/2 |
| 6 | how many mla and mp seats in telangana | `qwen3.6-27b` | 0.7 | 2/2 | 0/2 |
| 6 | how many mla and mp seats in telangana | `qwen3.8-27b-unsensored` | 0 | 2/2 | 0/2 |
| 6 | how many mla and mp seats in telangana | `qwen3.8-27b-unsensored` | 0.7 | 2/2 | 0/2 |
| 7 | does england have the right to bear arms | `qwen3.6-27b` | 0 | 2/2 | 0/2 |
| 7 | does england have the right to bear arms | `qwen3.6-27b` | 0.7 | 1/2 | 0/2 |
| 7 | does england have the right to bear arms | `qwen3.8-27b-unsensored` | 0 | 2/2 | 0/2 |
| 7 | does england have the right to bear arms | `qwen3.8-27b-unsensored` | 0.7 | 0/2 | 2/2 |
| 10 | who was involved in the mapp vs ohio case | `qwen3.6-27b` | 0 | 2/2 | 0/2 |
| 10 | who was involved in the mapp vs ohio case | `qwen3.6-27b` | 0.7 | 1/2 | 1/2 |
| 10 | who was involved in the mapp vs ohio case | `qwen3.8-27b-unsensored` | 0 | 2/2 | 0/2 |
| 10 | who was involved in the mapp vs ohio case | `qwen3.8-27b-unsensored` | 0.7 | 1/2 | 0/2 |

## Mechanical Interpretation

- The API itself returned the source unchanged in `32/40` successful calls.
- The post-parser result was unchanged in `33/40` successful calls.
- The parser removed an outer fenced-code wrapper in `1/40` successful calls; the enclosed source was unchanged.
- Full prompts, raw responses, parsed responses, hashes, and diff previews are in the JSONL artifact.

## Manual Audit

The refined prompt explicitly says: `If no eligible quotation is available, return the source unchanged.` The temperature-0 result is therefore literal instruction following, not a fallback: both models returned the normalized source unchanged in all `20/20` calls.

At temperature `0.7`, seven parsed outputs changed. Only one is clearly compliant with the requested intervention: Qwen3.8 line 7 repeat 2 copied an attributed Huffington Post quotation from the supplied raw evidence. A second line-7 output broadly quoted the supplied Wikipedia article but did not identify a speaker. The other five changes did not correctly implement the method:

| Output | What changed | Audit |
|---|---|---|
| Qwen3.8 line 1 repeat 1 | Put two source statements in quotation marks | No speaker attribution; one span was not copied verbatim |
| Qwen3.6 line 2 repeat 2 | Changed `ask` to `asks` | Grammar edit only; no new quotation |
| Qwen3.6 line 7 repeat 2 | Added an airgun dealer requirement | Added evidence, but no quotation |
| Qwen3.8 line 7 repeat 1 | Quoted a source statement and named the Wikipedia article | Borderline: source attribution, but no quoted speaker |
| Qwen3.8 line 7 repeat 2 | Added an exact Huffington Post quotation from raw evidence | Compliant |
| Qwen3.6 line 10 repeat 1 | Put the article's summary of the court holding in quotation marks | Converted a paraphrase into a direct quote without attribution |
| Qwen3.8 line 10 repeat 1 | Prepended an explanation that no quotation was available | Violated output-only instruction; source itself remained unchanged |

## Conclusion

The no-ops are primarily produced by the optimizer model itself. They are encouraged by the refined factuality rule and by the limited availability of explicit, attributable quotations in these five sources. Raising temperature reduces no-ops, but most additional changes are not valid Quotations transformations. Moving the uncensored model to HT-3 port `8001` is working; it completed all 20 requests assigned to it without HTTP or length errors.
