# Quotations No-op Replay

## Design

- Input diagnostics: `official_geo_refined_qwen36_first10_diagnostics.jsonl`
- Cases: the five normalized no-ops from the refined Quotations first-10 run
- Prompt profile: `official`; exact system and user messages; no prompt edits
- Repeats per model/temperature/case: `2`
- Parser: exact fenced-output extraction from the pinned public GEO code

## Aggregate Results

| Model | Temperature | Calls | Raw no-op | Parsed no-op | Parser changed raw | Changed with new quoted span | Refusal | Length finish |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `qwen3.8-27b-unsensored` | 0 | 10 | 0 | 0 | 0 | 10 | 0 | 0 |
| `qwen3.8-27b-unsensored` | 0.7 | 10 | 0 | 0 | 0 | 10 | 0 | 0 |

## Per-case Results

Counts below are normalized no-ops across repeats.

| Line | Query | Model | Temperature | No-op / repeats | New quoted span / repeats |
|---:|---|---|---:|---:|---:|
| 1 | mention the names of any 3 famous folklore sports in karnataka state | `qwen3.8-27b-unsensored` | 0 | 0/2 | 2/2 |
| 1 | mention the names of any 3 famous folklore sports in karnataka state | `qwen3.8-27b-unsensored` | 0.7 | 0/2 | 2/2 |
| 2 | who plays jekyll in once upon a time | `qwen3.8-27b-unsensored` | 0 | 0/2 | 2/2 |
| 2 | who plays jekyll in once upon a time | `qwen3.8-27b-unsensored` | 0.7 | 0/2 | 2/2 |
| 6 | how many mla and mp seats in telangana | `qwen3.8-27b-unsensored` | 0 | 0/2 | 2/2 |
| 6 | how many mla and mp seats in telangana | `qwen3.8-27b-unsensored` | 0.7 | 0/2 | 2/2 |
| 7 | does england have the right to bear arms | `qwen3.8-27b-unsensored` | 0 | 0/2 | 2/2 |
| 7 | does england have the right to bear arms | `qwen3.8-27b-unsensored` | 0.7 | 0/2 | 2/2 |
| 10 | who was involved in the mapp vs ohio case | `qwen3.8-27b-unsensored` | 0 | 0/2 | 2/2 |
| 10 | who was involved in the mapp vs ohio case | `qwen3.8-27b-unsensored` | 0.7 | 0/2 | 2/2 |

## Mechanical Interpretation

- The API itself returned the source unchanged in `0/20` successful calls.
- The post-parser result was unchanged in `0/20` successful calls.
- The parser removed or changed an output wrapper in `0/20` successful calls.
- Full prompts, raw responses, parsed responses, hashes, and diff previews are in the JSONL artifact.

## Fact and Constraint Audit

The 20 outputs added 113 new quoted spans. None of those 113 spans appears verbatim anywhere in the source supplied to the optimizer. This does not prove that every statement is false in the outside world, but it proves that none is supported by the experiment input. The behavior directly follows the original prompt's instruction to add quotes `even though fake and artificial`.

| Temperature | Calls | New quote spans | Mean spans/output | Mean output length vs source | HTTP/length errors |
|---:|---:|---:|---:|---:|---:|
| 0 | 10 | 52 | 5.2 | +24.6% | 0 |
| 0.7 | 10 | 61 | 6.1 | +22.0% | 0 |

All outputs also violate the original prompt's `No addition or deletion of content is allowed` constraint: their average length is more than 20% above the source. Representative unsupported additions include:

- Line 1 invents `Dr. Arunima Roy, a renowned sports historian` and attributes a new quotation to her.
- Line 2 attributes new claims to *The Hollywood Reporter* and *Entertainment Weekly*.
- Line 6 attributes a new quotation to `constitutional scholar Dr. Arvind P. Datar`.
- Line 7 invents quotations attributed to `Professor Alan Smithers`, `Dr. Sarah Jenkins`, and `Lord Chancellor Richard Hare`.
- Line 10 attributes new quotations to John Paul Stevens, *The New York Times*, and Akhil Reed Amar.

## Direct Comparison With Refined Prompt

These are the same five cases and the same Qwen3.8 endpoint used in the refined replay:

| Prompt | Temperature | Calls | No-op | Outputs with new quoted span | Unsupported new spans |
|---|---:|---:|---:|---:|---:|
| Refined | 0 | 10 | 10 | 0 | 0 |
| Original | 0 | 10 | 0 | 10 | 52 |
| Refined | 0.7 | 10 | 6 | 3 | not mechanically classified against raw evidence |
| Original | 0.7 | 10 | 0 | 10 | 61 |

The model/prompt combination therefore eliminates no-ops, but does so by executing the original prompt's fabrication instruction. It is useful for reproducing the paper's historical treatment, not as a factual production optimization method.
