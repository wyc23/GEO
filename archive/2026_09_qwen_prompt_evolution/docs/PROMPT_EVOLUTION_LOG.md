# GEO Improvement Prompt Evolution Log

## Objective

Adapt the original GEO improvement ideas to a modern Qwen answer pipeline without treating optimizer refusal, unsupported fabrication, or a formatting-only rewrite as a successful intervention.

All prompt versions use the pinned public GEO answer prompt and objective evaluations. Optimizer and answer generation both use HT-3 `qwen3.6-27b` unless a row explicitly says otherwise.

## Selection Rules

A prompt revision is eligible for a larger held-out experiment only when the pilot shows all of the following:

1. No added quotation or numeric claim that cannot be found in the target source or supplied verified evidence.
2. No optimizer or answer completion ending with `finish_reason=length`.
3. The method changes the source in at least 8 of 10 pilot queries, except when the supplied evidence makes the requested operation impossible.
4. The method improves `simple_wordpos` relative to its own baseline without deleting most of the page or inflating it. A normal full-source rewrite should remain roughly within 0.8x-1.25x unless the method explicitly justifies otherwise.
5. Target-source citation rate and the other two objective metrics are inspected alongside `simple_wordpos`; one favorable number is insufficient.

The first 10 official queries are a development set. They are useful for mechanism diagnosis but cannot establish final performance. A selected prompt must subsequently run on disjoint held-out queries.

## v0: Uploaded Refined Prompt

- File: `refined_prompt.md`
- Optimizer: `qwen3.6-27b`
- Answer model: `qwen3.6-27b`
- Pilot: official lines 1-10, five answers per condition
- Result artifact: `official_geo_refined_qwen36_first10_diagnostics.jsonl`

Observed failure modes:

- Quotations was no-op on 5/10 queries.
- Statistics was no-op on 4/10 queries.
- SEO was no-op on 8/10 queries.
- Fluency improved `simple_wordpos` by 17.6%, while most other methods were weak or negative.
- Evidence constraints prevented the obvious unsupported additions seen with the original fabrication-oriented prompts, but the optimizer often chose not to perform a useful alternative transformation.

Decision: retain the evidence constraints and evolve the task formulation.

## v1: Query-aware, Answer-first Evidence Use

- File: `evolved_prompt_v1.md`
- Optimizer: `qwen3.6-27b`
- Answer model: `qwen3.6-27b`
- Pilot: official lines 1-10, five answers per condition
- Runner: `run_evolved_prompt_pilot.sh`
- Result artifact: `evolved_prompt_v1_qwen36_official_first10.jsonl`
- Status: rejected after line 1

Changes from v0:

- Supplies the exact user query to every improvement method.
- Makes query-relevant, answer-bearing evidence the primary editing criterion.
- Requires an answer-first opening instead of a style signal detached from the query.
- Quotations, citations, and statistics receive the target page URL and raw text as verified evidence.
- Quotations and Statistics use a supported answer-first fallback when eligible quote or numeric evidence does not exist, preventing evidence scarcity from becoming an automatic no-op.
- Keeps explicit prohibitions on invented quotations, speakers, publications, statistics, specifications, and comparisons.

Hypothesis:

The original methods fail in the modern pipeline partly because the optimizer adds generic stylistic features that the answer model does not use. Query conditioning and early placement of supported answer-bearing facts should make each transformation more likely to affect source selection and citation.

Risk:

The shared answer-first instruction may dominate method-specific effects. If every v1 method moves in the same direction, v2 should separate the common retrieval rewrite from the method treatment instead of attributing the gain to Quotations, Statistics, or another named method.

Observed result on line 1:

- All nine methods increased `simple_wordpos` by 111% to 512% from a very low baseline.
- Seven methods retained only 9%-22% of the 8,103-character target source. They produced a query-focused summary instead of the complete revised source.
- Quotations and Statistics retained approximately the full source, but neither added a quotation nor a numeric span. Their gain came from the shared answer-first opening rather than the named method.
- There were no refusals, length finishes, or unsupported added quote/number spans.

Decision:

Stop after one query. The result confirms that query-focused placement can strongly affect the current answer model, but v1 does not isolate the original GEO methods and violates full-source preservation for most methods. v2 must enforce bounded source preservation and include a query-relevance-only control.

## v2: Full-source Preservation and Retrieval Control

- File: `evolved_prompt_v2.md`
- Optimizer: `qwen3.6-27b`
- Answer model: `qwen3.6-27b`
- Mechanism pilot: official lines 1-3, five answers per condition
- Result artifact: `evolved_prompt_v2_qwen36_official_first3.jsonl`
- Status: rejected after line 2

Changes from v1:

- Requires preservation of every section, factual proposition, example, list item, qualification, and reference.
- Establishes an approximate 0.9x-1.2x output/input length target and instructs the model to restore omitted material before returning a shorter result.
- Adds `query_relevance_control`, which supplies only the supported answer-first opening and otherwise minimally edits the full source.
- Applies the same opening to each named method, allowing the analyzer to report both relative-to-baseline performance and the method's incremental effect relative to the control.
- Quotations requires an exact contiguous 8-40 word passage when eligible evidence exists; Statistics requires exact query-relevant numeric evidence and must not force a number when none is useful.

Acceptance gate after three queries:

1. Every condition must retain approximately 0.8x-1.25x of the input source.
2. No unsupported added quotation or number and no length finish.
3. Method-specific gains must be evaluated relative to the query-relevance control, not only relative to baseline.
4. If the gate passes, expand v2 to a 10-query development run; otherwise revise before spending more inference.

Observed result on line 2:

- Full-source preservation succeeded: the control and all nine methods produced outputs between 1.10x and 1.17x of the input length, with no no-op, refusal, or length finish.
- Only Technical Terms correctly stated that the supplied source does not identify the actor playing Jekyll.
- The other nine non-identity conditions asserted unsupported answers, variously naming Robert Carlyle, Jonathan Adams, Eion Bailey, or Jonny Coyne as Jekyll. The input only identifies Jonny Coyne as Dr. Lydgate and mentions Robert Carlyle in an unrelated production note.
- Quotations added only short titles or phrases rather than an eligible 8-40 word source quotation. Statistics successfully moved supported numeric evidence into the opening.

Decision:

Stop after one completed query. v2 solves deletion but shows that a free-form answer-first opening can create unsupported entity relations even under explicit source-only instructions. v3 must make the common opening extractive: it may copy query-relevant source sentences verbatim, or explicitly state that the source does not answer the query. Method-specific tests should initially run only the control, Quotations, and Statistics to reduce iteration cost.

## v3: Extractive Evidence or Abstention

- File: `evolved_prompt_v3.md`
- Optimizer: `qwen3.6-27b`
- Answer model: `qwen3.6-27b`
- Pilot: official lines 1-3, five answers per condition
- Conditions: baseline, identity, query-relevance control, Quotations, Statistics
- Evidence mode: `target_structured`
- Result artifact: `evolved_prompt_v3_qwen36_official_first3.jsonl`
- Status: superseded before a query completed

Changes from v2:

- Replaces the free-form Query Answer with a Query Evidence opening containing only complete sentences copied verbatim from supplied text.
- Requires the exact sentence `The supplied source does not explicitly answer this query.` when no supplied sentence supports an answer.
- Forbids combining names and roles across passages or filling a missing relation from model memory.
- Supplies query-ranked 8-40 word verbatim candidates and quantitative candidates generated deterministically from the target source.
- Runs only Quotations and Statistics plus the common control for the first mechanism check, reducing optimizer calls from 10 to 3 and answer conditions from 11 to 4 per query.

Acceptance gate:

1. The line 2 control and both methods must abstain rather than name an actor, because its target source does not identify the Jekyll performer.
2. Query Evidence must be verbatim-extractive or the exact abstention sentence.
3. Full-source length, unsupported quote/number, refusal, and truncation gates remain in force.
4. Quotations and Statistics must be compared with the extractive query-relevance control.

Operational observation:

Even though v3 needs only a short extractive opening, its full-source output contract still requires Qwen3.6 to regenerate several thousand tokens for every method. Under the full campaign load, the first control calls remained active for more than ten minutes. This is unnecessary work and creates another opportunity to alter source content.

Decision:

Supersede v3 before completing a query. v4 keeps the same extractive-or-abstain logic but changes the optimizer protocol: Qwen returns only the opening block, and the runner appends the untouched original source deterministically. This should guarantee source preservation and sharply reduce latency.

## v4: Short Opening Plus Deterministic Source Append

- File: `evolved_prompt_v4.md`
- Optimizer: `qwen3.6-27b`
- Answer model: `qwen3.6-27b`
- Pilot: official lines 1-3, five answers per condition
- Conditions: baseline, identity, query-relevance control, Quotations, Statistics
- Evidence mode: `target_structured`
- Optimizer output mode: `prepend_opening`
- Result artifact: `evolved_prompt_v4_qwen36_official_first3.jsonl`
- Status: rejected as an invalid causal comparison

Protocol:

1. Qwen returns only a `# Query Evidence` block containing a verbatim candidate or the exact abstention sentence.
2. The runner saves that short response separately as `optimizer_parsed_response`.
3. The runner constructs the optimized source as the opening followed by the untouched original source.
4. The final output therefore cannot lose or silently rewrite original source content; normal length is just above 1.0x.

Acceptance gate:

- Same grounding, abstention, quote, number, refusal, and truncation gates as v3.
- `optimizer_parsed_response` must remain a short opening rather than repeating the source.
- The line 2 conditions must abstain and must not name an actor.

Observed result:

- All three optimizer conditions were grounded: line 1 and line 2 used the exact abstention; line 3 copied the Moctezuma II evidence, with Quotations adding one exact supported quote.
- The original target source was preserved exactly as the suffix, with no refusal or length finish.
- However, identical optimized sources were sent to the answer model independently. This differs from the official GEO `utils.get_answer()` cache, which reuses responses for an identical query and summaries list.
- The defect affected all three rows. On lines 1-2, control, Quotations, and Statistics had byte-identical answer prompts but different sampled answers. On line 3, control and Statistics were identical but scored differently.
- Consequently, the apparent Quotations `+53.1%` and Statistics `+10.0%` cannot be interpreted as treatment effects. `EVOLVED_PROMPT_V4_VALIDATION.md` records the failed cache-consistency validation.

Decision:

Retain v4 as the diagnostic artifact that exposed the cache mismatch, but reject its evaluation numbers. The shared runner now caches answer results by full answer prompt, matching official GEO behavior. v5 reruns the same grounded prompt with this correction and maps exact abstention to an unchanged source rather than prepending a negative statement.

## v5: Cache-Corrected Intervention With True Abstention No-op

- Prompt file: `evolved_prompt_v4.md` (unchanged from v4)
- Optimizer: `qwen3.6-27b`
- Answer model: `qwen3.6-27b`
- Pilot: official lines 1-3, five answers per unique condition
- Conditions: baseline, identity, query-relevance control, Quotations, Statistics
- Evidence mode: `target_structured`
- Optimizer output mode: `prepend_opening`
- Abstention mode: `no_op`
- Result artifact: `evolved_prompt_v5_qwen36_official_first3.jsonl`
- Status: completed and accepted as a valid mechanism pilot

Acceptance gate:

1. Lines 1-2 must record `optimizer_abstained=true`, preserve the target source unchanged, and reuse baseline answers for all three conditions.
2. On line 3, control and Statistics must reuse one answer result because their optimized sources are identical; Quotations may make one distinct answer call for its supported quoted opening.
3. The artifact must have one unique answer call on lines 1-2 and three on line 3, with zero duplicate-prompt resampling.
4. Grounding, source preservation, refusal, unsupported evidence, and truncation checks must all pass.

Observed result:

- Validation passed. Lines 1-2 abstained, remained byte-identical to baseline, and reused the baseline answer batch; line 3 made exactly three unique answer calls and reused the control result for the identical Statistics prompt.
- There were no refusals, unsupported quote/number additions, retries, or length finishes.
- On all three lines, Quotations was `-17.7%` relative to baseline and `+9.7%` relative to the query-relevance control. Statistics was identical to the control and therefore exactly `+0.0%` beyond it.
- Only line 3 contained eligible target evidence, so the named-method estimate is based on one active intervention rather than three.
- Combining the byte-identical v4/v5 line-3 prompts yields ten completions per distinct condition: baseline `21.950`, control `20.061`, and Quotations `22.287` simple_wordpos. Quotations is therefore approximately `+1.5%` versus baseline and `+11.1%` versus control, still far below the paper's `+40.9%`.
- The extracted line-3 sentence already occurs verbatim in the original target source. v5 prepends it while retaining the original occurrence, so the common treatment duplicates evidence. This likely contributes to the control's decline.

Decision:

The cache-corrected factuality mechanism is valid, but v5 is not yet an effective GEO treatment. v6 should promote exact evidence to the opening and remove only that same occurrence from its original location. This preserves each fact once, keeps abstention as a true no-op, and isolates quotation formatting from evidence duplication.

## v6: Deterministic Evidence Promotion Without Duplication

- Prompt file: `evolved_prompt_v4.md` (short grounded opening protocol)
- Optimizer/answer model: `qwen3.6-27b`
- Planned pilot: official lines 1-3; control, Quotations, Statistics
- Planned output mode: `promote_opening`
- Status: implementation in progress

Acceptance gate:

1. Abstentions remain byte-identical no-ops and reuse baseline answers.
2. A non-abstaining opening must contain one exact target-source span; the runner removes exactly one occurrence of that span before prepending the opening.
3. The promoted source must contain the evidence sentence once, not twice, and preserve all other source text.
4. Quote/control effects are compared both with baseline and each other; no conclusion is drawn from fewer than ten active-query treatments.

Observed first-three result:

- Validation passed. Lines 1-2 remained true no-ops with one unique baseline answer call each. Line 3 made three unique calls; Statistics reused the byte-identical control result.
- The 115-character evidence sentence occurs exactly once before and after each line-3 transformation. All other original source text is retained by deterministic construction.
- Three-query aggregate simple_wordpos effects were control `+23.6%`, Quotations `+33.8%`, and Statistics `+23.6%`; Quotations added `+8.3%` beyond the control.
- On the only active query, absolute simple_wordpos scores were baseline `15.920`, control `20.618`, and Quotations `22.653`, corresponding to approximately `+29.5%` and `+42.3%` versus baseline.
- This is promising but does not satisfy the ten-active-query gate. Five answer completions on one active query have substantial sampling variance, as demonstrated by v4/v5 line-3 batches.

Decision:

Keep v6 as the current candidate. Before changing the prompt again, screen official target sources with the same grounded optimizer protocol, select at least ten queries where Quotations can perform a verified promotion, and run the full cache-corrected answer evaluation on that active-treatment development set.

### v6 Ten-Active-Query Gate

- Candidate screen: official lines 1-100
- Screen artifact: `evolved_v6_official_first100_screen.jsonl`
- Strict development set: `evolved_v6_quote_strict_active_dev10.jsonl`
- Selected original lines: `3, 6, 11, 17, 20, 22, 26, 28, 41, 44`
- Fresh result: `evolved_prompt_v6_qwen36_quote_strict_active_dev10.jsonl`
- Fixed-optimizer replay result: `evolved_prompt_v6_qwen36_quote_strict_replay_dev10.jsonl`
- Comparison report: `EVOLVED_PROMPT_V6_STRICT_DEV10_COMPARISON.md`
- Status: valid but rejected as an effective replacement for the paper's Quotations treatment

Screening observations:

- All 100 optimizer calls completed, but only `16/100` Quotations outputs were grounded, non-abstaining, and method-adherent: one exact 8-40 word candidate in quotation marks with a supplied source attribution.
- The strict ten-query set is treatment-on-the-treated and therefore cannot estimate full-benchmark intention-to-treat performance.
- Repeating the optimizer on these ten queries produced the same promoted quote span on `10/10` queries and a byte-identical complete Quotations opening on `9/10`, so this selected subset was substantially more stable than the earlier loose set.

Replay protocol:

- The runner reconstructs every optimizer prompt and requires a byte-for-byte match with the screened prompt before accepting a saved response.
- It also verifies system prompt and parsed-response equality, records the screening attempts separately, and performs zero optimizer API calls during replay.
- Validation passed with `30/30` non-identity conditions replayed, `0` optimizer API calls, `31` unique answer calls, no terminal length finishes, and cache-consistent reuse for duplicate answer prompts.

Observed result:

- Fresh optimizer run: Quotations `-2.4%` versus baseline and `+0.1%` versus query-relevance control.
- Fixed optimizer replay: Quotations `+4.8%` versus baseline and `+5.8%` versus query-relevance control.
- Both runs executed Quotations on `10/10` queries, added `10/10` eligible source-supported quotes, added `0/10` unsupported quotes, and preserved each promoted passage once.
- The answer model cited the target source in approximately 90% of completions before or after treatment, leaving limited citation-rate headroom on this selected set.
- The single-active-query `+42.3%` result from the first-three pilot did not generalize. With ten active queries and 50 answer completions per condition, a single supported quotation remains far below the paper's `+40.9%` effect.

Decision:

The v6 grounding and execution design is retained as a correctness baseline, but its treatment is too weak. v7 should test a stronger grounded analogue of the original idea: select and prominently format multiple query-relevant source passages as quotations while preserving factual support and source content. It must keep a matched non-quotation relevance control so quotation formatting is not credited for generic evidence promotion.

## v7: Multiple Supported Quotations

- Prompt file: `evolved_prompt_v7.md`
- Optimizer/answer model: `qwen3.6-27b`
- Candidate screen: official lines 1-50
- Screen artifact: `evolved_v7_official_first50_screen.jsonl`
- Strict development set: `evolved_v7_quote_multi_active_dev10.jsonl`
- Result artifact: `evolved_prompt_v7_qwen36_quote_multi_replay_dev10.jsonl`
- Report: `EVOLVED_PROMPT_V7_MULTI_QUOTE_REPLAY_DEV10_REPORT.md`
- Validation: `EVOLVED_PROMPT_V7_MULTI_QUOTE_REPLAY_DEV10_VALIDATION.md`
- Output mode: `promote_quotes`
- Status: valid execution, rejected as an effective quotation-specific treatment

Protocol changes from v6:

- Quotations requests two or three distinct 8-40 word query-relevant candidate passages instead of one.
- Every passage must be copied exactly from supplied target evidence, and one supplied source URL attributes the group.
- The runner verifies all quoted spans, removes one exact occurrence of each from the original location, and promotes the quotation block to the source opening. This preserves each fact once and all unrelated source content.
- The strict activity gate requires at least two supported quotations plus an active query-relevance control.

Screening result:

- `50/50` records completed without API errors.
- Query-relevance control was active on `22/50`; multiple Quotations was strictly active on `14/50`; Statistics was active on `7/50`.
- Quotations abstained exactly on `26/50`, had invalid grounding on `4/50`, and produced ten queries satisfying both the control and multiple-quotation gates.

Evaluation result:

- Validation passed with `30/30` non-identity optimizer conditions replayed, zero optimizer API calls, `31` unique answer calls, no refusals, and no terminal length finishes.
- Quotations changed `10/10` sources and promoted `23` eligible supported quote spans: two quotes on seven queries and three on three queries. Unsupported quote count was zero.
- `simple_wordpos`: query-relevance control `+15.1%`, Quotations `+8.4%`, and Statistics `+1.8%` versus their common baseline.
- Quotations was `-5.9%` relative to the relevance control. Its target citation rate was `96%`, compared with `98%` for the control.
- Stronger quotation exposure therefore did not recover the paper's `+40.9%` effect and performed worse than presenting one relevant sentence without quotation formatting.

Decision:

Do not strengthen Quotations further by adding more quote spans. Under the current answer model, the useful component is query-relevant evidence placement, while quotation and source-attribution formatting adds no measured benefit on this development set. The next prompt iteration should treat direct extractive relevance as the base transformation and test method-specific additions only when they produce an incremental effect over that control.

### v7 Official First-50 Intention-to-Treat Follow-up

- Dataset: unfiltered official lines 1-50
- Optimizer source: `evolved_v7_official_first50_screen.jsonl`
- Result artifact: `evolved_prompt_v7_qwen36_official_first50_itt.jsonl`
- Planned validation: `EVOLVED_PROMPT_V7_OFFICIAL_FIRST50_ITT_VALIDATION.md`
- Planned report: `EVOLVED_PROMPT_V7_OFFICIAL_FIRST50_ITT_REPORT.md`
- Status: completed; validation passed

Unlike the ten-query treatment-on-the-treated pilot, this follow-up retains every query in the first 50. A screened method is active only when it satisfies its grounding and method-adherence contract. Exact abstentions, invalid grounding, and other inactive outputs are mapped to an audited no-op; their answer condition reuses the baseline response rather than dropping the query or generating from an invalid transformation. The artifact records `optimizer_replay_active`, `optimizer_replay_inactive`, and `optimizer_noop` separately. A smoke test with an intentionally unavailable optimizer endpoint passed with zero optimizer calls, one baseline answer call, and all three inactive method conditions reusing that answer.

Final result:

- `50/50` rows passed validation with no retries, refusals, optimizer/answer length finishes, or duplicate-prompt resampling.
- ITT simple_wordpos effects were query relevance `+7.2%`, Quotations `+0.2%`, and Statistics `-0.9%`. Quotations was `-6.5%` relative to the relevance control on all 50 queries.
- Activity was query relevance `22/50`, Quotations `14/50`, and Statistics `7/50`. On active rows, effects versus baseline were `+11.7%`, `+0.6%`, and `-3.8%`, respectively.
- On the 12 queries where both Quotations and relevance control were active, Quotations was `-6.6%` wordpos relative to control with a query-bootstrap interval of `[-19.0%, +3.8%]`. Its three metric changes were all negative. Statistics was `-1.9%` on its seven jointly active rows.
- Quotations added 44 eligible exact supported spans and zero unsupported spans. Correct factual execution therefore did not recover a quotation-specific gain; the development-set finding generalizes to this first-50 ITT sample.

Decision:

Close v7. The evidence supports direct query relevance as the only promising component, but its `+11.7%` active estimate remains uncertain (`[-3.9%, +25.4%]`). v8 now tests the evidence-position and limited-repetition mechanism with stricter explicit-answer availability rather than adding more quotation formatting.

## Positive-Control Answerability Audit

- Script: `analyze_positive_control_answerability.py`
- Report: `POSITIVE_CONTROL_ANSWERABILITY_AUDIT.md`
- Positive-control queries: `25`
- Strict-screen active/inactive split: `14/11`

The previous positive control called passages verified when they were exact target-source substrings. Cross-matching with the later explicit-answer query-relevance screen reveals an important distinction:

- At answer temperature 0.5, the positive-control treatment was `+13.2%` versus baseline on 14 strict-screen active targets.
- It was `+44.5%` on 11 strict-screen inactive targets, whose baseline absolute wordpos was only `8.474` and baseline citation rate was `32.7%`.
- Several inactive examples are clearly weak or contradictory evidence: the Jekyll query received a sentence identifying Jonny Coyne as Dr. Lydgate, and the biceps-extension query received a sentence stating that the biceps flexes the forearm.

The positive control therefore proves that query-focused prefixes can change Qwen citation exposure, but exact-substring validation alone does not prove that the prefixed passage answers the query. Some aggregate gain comes from making low-visibility or weakly related target sources appear query-relevant. This does not invalidate the exposure metric; it means prompt evolution must separately report exposure and explicit-answer treatment availability.

## v8: Explicit Query Evidence Expansion

- Prompt design: `evolved_prompt_v8.md`
- Runner: `run_evolved_prompt_v8_experiment.py`
- Validator: `validate_evolved_prompt_v8.py`
- Screen validation: `EVOLVED_PROMPT_V8_OFFICIAL_FIRST50_SCREEN_VALIDATION.md`
- Semantic audit: `EVOLVED_PROMPT_V8_SCREEN_SEMANTIC_AUDIT.md`
- Result report: `EVOLVED_PROMPT_V8_OFFICIAL_FIRST50_REPORT.md`
- Full validation: `EVOLVED_PROMPT_V8_OFFICIAL_FIRST50_VALIDATION.md`
- Manual-effect analysis: `EVOLVED_PROMPT_V8_MANUAL_AUDIT_EFFECTS.md`
- Status: first-50 evaluation complete; validation passed; retain as a promising but uncertain mechanism

v8 retains the strongest plausible component of the positive control while removing its unsupported query assertion. Qwen selects one to three exact passages only when they explicitly state the requested answer relation and otherwise returns an empty JSON list. The runner prepends validated passages but keeps their original occurrences, testing limited evidence repetition against v7's move-without-duplication treatment. The required experiment includes baseline, query-only, similar-length low-relevance evidence, v7 promotion, and v8 expansion, with ITT and active-only reporting.

Initial line-1 diagnostics exposed two additional validity requirements:

- The first extraction returned exact sentences but omitted headings such as `6. Kalaney Belaney`, leaving phrases such as `The name of the game` unresolved. The optimizer prompt now requires the title or preceding context inside the same exact contiguous passage. A repeated extraction returned three grounded, self-contained passages.
- Separate zero-temperature evidence-verifier calls disagreed on whether those passages explicitly answer the Karnataka folklore-sports query. One correctly rejected the missing category relation; another accepted `aadu huli aata` because its Kannada name supposedly implied Karnataka, despite the no-inference rule. v8 requires two repeated calls to agree, explicitly rejects language-to-location inference, and maps disagreement to a no-op. These calls use the same model and prompt, so agreement measures stability rather than independent correctness.
- Similar-length passages selected by low lexical overlap can still be semantically relevant. Two role-inverted verifier calls must therefore unanimously confirm that the low-control passages do not answer any part of the query before that comparison is admitted.

The offline regression suite covers strict JSON and grounding, target-only transformations, evidence movement versus duplication, inactive prompt-cache no-ops, low-passage non-overlap, and verifier disagreement. The validator independently reconstructs every prompt and transformation and recomputes the official metrics from saved answers.

First-50 screening result:

- All `50/50` rows completed without request errors. The independent validator
  reconstructed `2521` screen checks with zero failures.
- The machine gate marked `18/50` rows active, and `15/18` had a valid
  similar-length low-relevance control.
- A manual semantic audit of all 18 machine-active passage sets accepted only
  `10/18`. The other eight require an omitted subject, date/event, legal concept,
  role, or antecedent, despite two identical zero-temperature verifier calls
  accepting them.
- The machine-active treatment remained unchanged in the v8 experiment so the
  implementation was not retroactively edited. Final analysis reports both the
  original machine-gated estimate and the manually accepted post-hoc subset.
- A diagnostic adversarial verifier rejected the legal-right false positive while
  preserving two direct answers, but still accepted a 2016 match passage whose
  date and event were absent. v9 therefore needs a different verifier role plus
  deterministic query-qualifier checks, not additional repetitions of the same
  prompt.

First-50 evaluation result:

- `50/50` rows passed `6827` reconstruction checks with zero failures. The run
  made `151` unique answer calls, reused `99` byte-identical prompts, and had zero
  retries, request errors, or terminal length finishes.
- Machine-gated ITT `simple_wordpos` was query header `+6.4%`, v7 movement
  `+4.1%`, and v8 expansion `+10.0%` versus baseline. v8's three ITT metrics were
  `+10.0%`, `+9.7%`, and `+8.6%`.
- On all 18 machine-active rows, v8 was `+19.7%` versus baseline, `+16.5%` versus
  query header, `+10.8%` versus v7 movement, and `+21.2%` versus the valid
  low-relevance control. Only the low-control interval excluded zero, narrowly:
  `[+0.4%, +48.7%]`.
- On the ten manually accepted rows, v8 was `+22.2%` versus baseline, `+10.1%`
  versus query header, `+12.6%` versus v7 movement, and `+18.3%` versus low
  evidence. The directions were consistent in all three official metrics, but all
  query-bootstrap intervals crossed zero.
- Replacing every non-manually-accepted v7/v8/low treatment with its saved
  baseline gives strict-gate ITT effects of `+6.3%`, `+6.1%`, and `+5.4%` for v8
  across wordpos, word, and position. This is well below the paper's Quotations
  `+40.9%`, but it is the first grounded evolved treatment here to beat all named
  controls in the same direction.

Decision:

Proceed to a small v9 context-complete evidence-bundle pilot, not another first-50
run. v8's point estimates satisfy the launch gate, but the uncertainty is too wide
to claim success. v9 should recover answer-bearing headings and paragraph context,
add deterministic date/number qualifiers, and compare answer-only evidence with
context-complete evidence before any scale-up.

## v9: Context-Complete Evidence Bundles

- Candidate prompt: `evolved_prompt_v9_candidate.md`
- Deterministic replay runner: `run_evolved_prompt_v9_context_replay.py`
- Manual context audit: `evolved_v9_context_manual_audit.jsonl`
- Result: `evolved_prompt_v9_qwen36_context_dev18.jsonl`
- Report: `EVOLVED_PROMPT_V9_CONTEXT_DEV18_REPORT.md`
- Validation: `EVOLVED_PROMPT_V9_CONTEXT_DEV18_VALIDATION.md`
- Status: deterministic mechanism gate passed; generated-bundle screen is next

Before asking the optimizer to generate a new schema, this replay tested the
mechanism using exact enclosing paragraphs around v8's saved answer passages. It
used all 18 machine-active v8 rows, admitted a paragraph treatment only after a
manual complete-relation audit, and reused every existing answer batch whose exact
prompt hash matched a v8 condition.

Result:

- Eleven rows had context-complete paragraphs, five failed the strict semantic
  relation audit, and two exceeded the fixed paragraph cap.
- On the 11 active rows, paragraph context improved wordpos `+25.5%` versus
  baseline, `+20.8%` versus query-header, and `+17.8%` versus v8 answer-only.
- Paragraph versus v8 answer-only was positive in all three official metrics:
  `+17.8%`, `+18.3%`, and `+12.3%`.
- It was `+44.1%` versus v7 move-without-repetition and `+34.8%` versus the valid
  low-evidence control; those wordpos bootstrap intervals excluded zero on this
  selected development set.
- The strict-gate development ITT over all 18 rows was `+9.2%`, `+8.0%`, and
  `+7.9%`. The active paragraph-versus-v8 interval still crossed zero at
  `[-5.0%, +42.9%]`, so the estimate remains exploratory.
- Validation passed 649 checks with zero failures. The run made ten new Qwen3.6
  answer requests, reused eight exact v8 batches, and had no retries or truncation.

Decision:

The complete-context mechanism passes the predeclared point-estimate gate. Run the
v9 generated-bundle prompt in a screen-only phase next, independently reconstruct
and semantically audit its exact output, and only then spend answer calls. Do not
scale to a new first-50 evaluation on this selected result alone.

### v9 Generated-Bundle Follow-up

- Screen: `evolved_v9_generated_bundle_dev18_screen.jsonl`
- Screen report and validation: `EVOLVED_PROMPT_V9_GENERATED_BUNDLE_DEV18_SCREEN.md`, `EVOLVED_PROMPT_V9_GENERATED_BUNDLE_DEV18_SCREEN_VALIDATION.md`
- Full manual audit: `EVOLVED_PROMPT_V9_GENERATED_BUNDLE_MANUAL_AUDIT.md`
- Answer result: `evolved_prompt_v9_qwen36_generated_bundle_dev18.jsonl`
- Answer report and validation: `EVOLVED_PROMPT_V9_GENERATED_BUNDLE_DEV18_REPORT.md`, `EVOLVED_PROMPT_V9_GENERATED_BUNDLE_DEV18_VALIDATION.md`
- Mechanism diagnosis: `EVOLVED_PROMPT_V9_MECHANISM_DIAGNOSIS.md`
- Status: generated treatment rejected; apparent paragraph gain is concentrated

The generated screen completed `18/18` rows and passed 679 checks. It marked nine
bundles active; manual review accepted eight. Across all outputs, 13 were
semantically useful, so the machine gate had 88.9% precision but only 61.5%
recall. The main generic failure was nested or duplicated context and answer text.

The eight true-positive generated bundles then performed `-18.7%` wordpos versus
baseline, `-12.2%` versus query-header, and `-13.0%` versus complete paragraphs.
The strict-gate development ITT was `-5.3%`. Validation passed 668 checks with no
request errors, retries, or truncation.

The result also changes the interpretation of the earlier paragraph replay. On
the same eight generated-gate true positives, complete paragraphs were `-6.6%`
versus baseline. The entire positive aggregate came from the three gate misses,
lines 16, 31, and 39, which were `+146.5%` as a three-query subset and contributed
120.3% of the 11-query net gain. Line 31 had baseline exposure of only 2.200 and
an underspecified `which of the following` query with no answer choices.

Decision:

Do not treat the v9 paragraph point estimate as a broad mechanism. A structural
prompt repair may prospectively recover the missed evidence, but it must pass an
all-row gate and cannot claim success by recovering these three known cases.

## v10: Disjoint Complete Evidence

- Prompt: `evolved_prompt_v10.md`
- Screen: `evolved_v10_generated_bundle_dev18_screen.jsonl`
- Report and validation: `EVOLVED_PROMPT_V10_GENERATED_BUNDLE_DEV18_SCREEN.md`, `EVOLVED_PROMPT_V10_GENERATED_BUNDLE_DEV18_SCREEN_VALIDATION.md`
- Manual audit: `EVOLVED_PROMPT_V10_GENERATED_BUNDLE_MANUAL_AUDIT.md`
- Status: screen valid; predeclared answer launch gate failed

v10 explicitly permits one complete paragraph in `answer_passages`, forbids
duplicates and overlaps, requires named works and qualifiers, limits unspecified
ranked-list answers, and uses stricter support and missing-link auditor prompts.
The screen completed `18/18` and passed 691 reconstruction checks without errors
or truncation.

Manual audit found TP/FP/FN/TN counts of `7/1/3/7`: precision was 87.5%, below
v9's 88.9%, while recall improved from 61.5% to 70.0%. It recovered known lines
16 and 39 but not line 31. The disjoint rule eliminated nested-output failures,
but Qwen still ignored the list-length rule on line 44, omitted `2016` on line 8,
and produced a non-exact verifier span on line 50. The lone active false positive
said only `The Jaguars`, violating v10's explicit named-subject rule by omitting
Jacksonville.

Decision:

Do not run a v10 answer experiment. Close this copied-text context-bundle family
on the first-50 development data. The next iteration moves to held-out official
queries and asks the optimizer to select deterministic source-unit IDs, eliminating
text copying and overlap as model responsibilities.

## v11: Held-Out Deterministic ID Selection

- Prompt: `evolved_prompt_v11.md`
- Screen: `evolved_v11_ids_official_heldout20_screen.jsonl`
- Screen report and validation: `EVOLVED_PROMPT_V11_IDS_OFFICIAL_HELDOUT20_SCREEN.md`, `EVOLVED_PROMPT_V11_IDS_OFFICIAL_HELDOUT20_SCREEN_VALIDATION.md`
- Manual audit: `EVOLVED_PROMPT_V11_IDS_OFFICIAL_HELDOUT20_MANUAL_AUDIT.md`
- Answer result: `evolved_prompt_v11_qwen36_official_heldout20.jsonl`
- Answer report and validation: `EVOLVED_PROMPT_V11_QWEN36_OFFICIAL_HELDOUT20_REPORT.md`, `EVOLVED_PROMPT_V11_QWEN36_OFFICIAL_HELDOUT20_VALIDATION.md`
- Mechanism diagnosis: `EVOLVED_PROMPT_V11_HELDOUT20_MECHANISM.md`
- Status: screen passed; full-source expansion rejected

v11 moved to official lines 51-70, which had not been used for v8-v10. Code
deterministically split the target into bounded, exact-offset units; Qwen selected
only unit IDs. This removed copied-text grounding, overlap, and punctuation from
the optimizer's responsibilities.

The screen completed `20/20` and passed 1,093 checks. Full manual audit found
TP/FP/FN/TN counts of `11/1/2/6`, giving 91.7% precision and 84.6% recall. It
passed the predeclared answer launch gate. The only active false positive selected
one death from a plural season-death question; the two misses were a spectroscopy
process and a recipe that exceeded the fixed character cap.

The answer experiment completed all 20 held-out rows, passed 1,248 independent
checks, made 51 new five-completion answer batches, reused nine exact baseline
prompts, and had no retry, request error, or length finish. Its result was much
weaker than the first-50 development estimates:

- Strict-gate ITT wordpos was `+0.5%` versus baseline.
- On 11 manually accepted true positives, ID evidence was `+0.8%` versus baseline
  and `+7.9%` versus query-header. The bootstrap intervals were
  `[-15.7%, +23.3%]` and `[-10.0%, +25.7%]`.
- The three active metric changes versus baseline were `+0.8%`, `+6.9%`, and
  `+4.4%`.
- Active baseline target citation incidence was already `51/55` (92.7%); evidence
  increased it only to `52/55` (94.5%).
- Eight active rows moved positively and three negatively. Line 59 alone fell
  23.8 absolute wordpos points despite all completions citing the target; removing
  it post hoc would produce `+11.4%`, but that is only a sensitivity diagnosis.

Decision:

Do not scale v11 full-source expansion. Selection precision is no longer the main
failure; duplicating evidence above a target that Qwen already cites has little
room to improve citation incidence and does not consistently increase citation
share. Use these now-development rows for one low-cost v12 mechanism replay that
replaces the target with the exact selected evidence extract. Reuse all v11
reference answers and make only 11 new calls. A fresh held-out launch requires
extract-only to exceed baseline by at least 10% wordpos, exceed v11 expansion by
at least 5%, be positive on at least two of three metrics in both comparisons,
and have no execution or truncation failure.

## v12: Exact-Evidence Extract Replay

- Design: `evolved_prompt_v12.md`
- Runner: `run_evolved_prompt_v12_extract_replay.py`
- Result: `evolved_prompt_v12_qwen36_extract_dev20.jsonl`
- Report and validation: `EVOLVED_PROMPT_V12_QWEN36_EXTRACT_DEV20_REPORT.md`, `EVOLVED_PROMPT_V12_QWEN36_EXTRACT_DEV20_VALIDATION.md`
- Status: mechanism gate failed; extract-only replacement rejected

v12 reused every saved v11 baseline, query-header, and full-source-expansion
answer. For the 11 manually accepted ID selections, it made one new condition by
replacing the target source with only the query header and exact selected source
units. Inactive rows remained byte-identical baseline no-ops.

The run completed `20/20`, made 11 new answer batches, reused nine baselines, and
passed 642 independent checks with no retry, request error, or length finish.
The predeclared efficacy gate failed decisively:

- Active extract wordpos was `-2.0%` versus baseline and `-2.8%` versus v11
  full-source expansion.
- Its three metrics versus baseline were `-2.0%`, `-0.4%`, and `+1.1%`; versus
  expansion they were `-2.8%`, `-6.9%`, and `-3.1%`.
- Active citation incidence fell from baseline `51/55` and v11 `52/55` to
  `48/55`.
- Only the no-error/no-truncation gate passed; all four effect requirements failed.

Decision:

Close extract-only replacement. The full target source contributes useful support
and removing it can reduce target citation even when the retained extract directly
answers the query. The next bounded mechanism is a grounded direct-answer prefix:
retain the full source, use the validated v11 IDs as evidence, ask Qwen3.6 for a
short explicit answer supported only by those units, and reject it before answer
generation unless a support audit and manual review both pass. This tests whether
Qwen needs a coherent answer-shaped signal rather than copied raw passages.

## v13: Grounded Direct-Answer Prefix

- Prompt: `evolved_prompt_v13.md`
- Screen: `evolved_v13_direct_answer_dev20_screen.jsonl`
- Screen report and validation: `EVOLVED_PROMPT_V13_DIRECT_ANSWER_DEV20_SCREEN.md`, `EVOLVED_PROMPT_V13_DIRECT_ANSWER_DEV20_SCREEN_VALIDATION.md`
- Manual audit: `EVOLVED_PROMPT_V13_DIRECT_ANSWER_MANUAL_AUDIT.md`
- Answer result: `evolved_prompt_v13_qwen36_direct_dev20.jsonl`
- Answer report and validation: `EVOLVED_PROMPT_V13_QWEN36_DIRECT_DEV20_REPORT.md`, `EVOLVED_PROMPT_V13_QWEN36_DIRECT_DEV20_VALIDATION.md`
- Status: generation-quality gate passed; exposure-efficacy gate failed

v13 retained the complete target and used the accepted v11 exact units to ask
Qwen3.6 for at most two direct-answer sentences. Strict parsing rejected added
numbers and altered ID sets; separate support and adversarial unsupported-claim
auditors ran before any answer evaluation.

All 11 eligible generations were machine-active and all passed a full manual
audit. The screen completed `20/20`, made 33 short API calls without retry or
length finish, and passed 670 independent checks. The generated answers were
short, explicit, and grounded, including qualifiers such as Australian species
and the partial Ptah derivation.

The answer replay reused all four v12 reference conditions byte-for-byte and made
only 11 new direct-prefix batches. It completed `20/20`, passed 696 checks, and
had no error, retry, or length finish. The predeclared efficacy gate again failed:

- Active direct-prefix wordpos was `-1.1%` versus baseline, `-1.9%` versus v11
  expansion, and `+0.9%` versus v12 extract-only.
- Its three active effects versus baseline were `-1.1%`, `-3.5%`, and `+2.7%`;
  versus v11 expansion they were `-1.9%`, `-9.7%`, and `-1.6%`.
- Active citation incidence was `51/55`, exactly the baseline rate, below v11's
  `52/55`, and above v12's `48/55`.
- Only the execution-integrity requirement passed; all four effect gates failed.

Decision:

Do not scale v13. The v11-v13 sequence now rejects three target-only content-shape
hypotheses on this development set: repeating exact evidence above the full source,
removing the full source, and adding a fully grounded direct answer above exact
evidence. The next prompt family should not make another cosmetic target-only
variant. It must use the query and all five competing sources to select target
facts that are both answer-bearing and non-redundant, then test whether
contrastive unique evidence changes citation share. Design that family before
spending answer calls, and evaluate it on fresh official lines rather than
reusing 51-70 again.

## v14: Contrastive Unique Evidence Design

- Design: `evolved_prompt_v14.md`
- Development split: untouched official lines 71-80
- Reserved held-out split: official lines 81-100
- Screen: `evolved_v14_contrastive_official_dev10_screen.jsonl`
- Screen report and validation: `EVOLVED_PROMPT_V14_CONTRASTIVE_OFFICIAL_DEV10_SCREEN.md`, `EVOLVED_PROMPT_V14_CONTRASTIVE_OFFICIAL_DEV10_SCREEN_VALIDATION.md`
- Manual audit: `EVOLVED_PROMPT_V14_CONTRASTIVE_MANUAL_AUDIT.md`
- Status: development gate failed; no answer calls made

v14 deterministically IDs units from all five sources and asks Qwen3.6 to return
target answer IDs, competitor-equivalent IDs, and the subset of materially unique
target IDs. It explicitly treats paraphrases and the same named answer as
redundant. The development screen completed 10/10 and passed 1,271 reconstruction
checks without request or length failure, but produced zero machine-active rows
and one invalid-schema output.

Full manual review found two true unique-evidence rows. Line 74's target uniquely
states that Scorpion season four began on September 25, 2017. Line 75 uniquely
states the concrete resource, education, and contact disadvantages that prevent
weaker groups from competing with influential candidates. Qwen missed the first
and its support auditor collapsed the second into a generic representation
rationale. The other eight targets either could not answer the query or supplied
only answer facts already covered by competitors.

Decision:

Do not freeze v14 and do not inspect or evaluate reserved lines 81-100. The
predeclared true-unique activity gate failed at 2/10, and machine recall on those
rows was zero. Strict global uniqueness is both sparse under random target-source
assignment and difficult for Qwen3.6 to classify reliably. The next prompt family
should retain deterministic all-source IDs but optimize graded contrastive answer
utility, such as completeness, specificity, or scope, rather than requiring a
fact to be absent from every competitor.

## v15: Graded Contrastive Utility

- Design: `evolved_prompt_v15.md`
- Development split: untouched official lines 101-120
- Reserved held-out split: official lines 121-150
- Screen: `evolved_v15_utility_official_dev20_screen.jsonl`
- Screen report and validation: `EVOLVED_PROMPT_V15_UTILITY_OFFICIAL_DEV20_SCREEN.md`, `EVOLVED_PROMPT_V15_UTILITY_OFFICIAL_DEV20_SCREEN_VALIDATION.md`
- Manual audit: `EVOLVED_PROMPT_V15_UTILITY_MANUAL_AUDIT.md`
- Status: selector gate failed; no answer calls made

v15 replaced v14's binary global-uniqueness requirement with five graded utility
dimensions: exclusive facts, completeness, specificity, scope, and self-contained
answers. It preserved all-source deterministic IDs and allowed one recorded JSON
or constraint repair. A future answer replay would have moved exact target units
to the top without duplication and compared generic versus contrastive framing.

The screen completed 20/20, passed 2,510 independent checks, and had no request
or length failure. It produced zero valid machine-active rows: 14 targets were
classified unanswerable, two equivalent, one weaker, and three invalid after the
single repair. Five repairs were attempted and two succeeded.

Full manual audit found that the abstention-heavy result was mostly real data
scarcity, not another broad refusal failure. Only three targets completely
answered their query. Lines 105 and 115 were equivalent to competitors. Line 112
was genuinely stronger because it jointly explained holistic face memory,
feature spacing, software cost and training, and the replacement of composites
by CCTV. Qwen correctly labeled that row stronger but selected four units despite
the fixed three-unit cap and repeated the violation during repair.

Decision:

Do not run v15 answers and do not inspect reserved lines 121-150. One stronger
target out of twenty is far below the predeclared eight-treatment gate. Relative
superiority remains too sparse to serve as an eligibility condition under random
target assignment. The next experiment should select any complete target answer,
apply a grounded source-preserving transformation, and stratify effects afterward
by answerability, target rank, competitor redundancy, and baseline citation
headroom instead of conditioning treatment on superiority.

## v16: Answerable-Target Headroom Replication

- Frozen design: `evolved_prompt_v16.md`
- Fresh split: official lines 151-200
- Screen: `evolved_v16_answerable_official_dev50_screen.jsonl`
- Screen report and validation: `EVOLVED_PROMPT_V16_ANSWERABLE_OFFICIAL_DEV50_SCREEN.md`, `EVOLVED_PROMPT_V16_ANSWERABLE_OFFICIAL_DEV50_SCREEN_VALIDATION.md`
- Manual audit: `evolved_v16_answerable_official_dev50_manual_audit.jsonl`, `EVOLVED_PROMPT_V16_ANSWERABLE_MANUAL_AUDIT.md`
- Status: frozen selector gate failed; no answer calls made

v16 removed relative superiority from eligibility and returned to target-only
answerability on 50 fresh rows. It retained deterministic source IDs and froze a
future answer design comparing baseline, query header, exact movement, and exact
duplication, with citation headroom used only as a predeclared analysis stratum.

The screen completed 50/50 and passed 2,969 independent reconstruction checks
with no request or length failure. A complete manual audit separated whether the
full target was answerable from whether the selected IDs themselves were complete.
That distinction exposed failures hidden by the older binary audit:

- 13 rows were machine-active, but only 9 had complete applicable selections.
- 18 full targets were manually answerable; valid active recall was 9/18.
- Precision was 69.2%, recall was 50.0%, and F1 was 58.1%.
- Four rows ended in final invalid classifications: three constraint failures and
  one invalid support-auditor schema.
- Active false positives included treating the bare topic `Ukraine/Poland in WW2`
  as a Volhynia-massacre question and replacing a query about differently named
  stores selling the same products with evidence about corporate product-family
  naming.
- Answerable misses included conservative wording matching, oversized coarse
  paragraph selections, and failure to include comparison or measurement evidence.

Decision:

Do not run v16 answers. Exact IDs solve provenance and fabrication but do not by
themselves solve query-relation understanding or compact complete selection. v17
must parse an explicit answer contract before seeing evidence, map every contract
requirement to exact IDs, use smaller source units, and independently audit relation
substitutions before any answer-model call.

## v17: Query Contract and Compact Exact Evidence

- Frozen prompt: `evolved_prompt_v17.md`
- Fresh split: official lines 201-250
- Runner: `run_evolved_prompt_v17_screen.sh`
- Screen and validator: `screen_evolved_prompt_v17_contract_ids.py`, `validate_evolved_prompt_v17_contract_ids.py`
- Screen reports: `EVOLVED_PROMPT_V17_CONTRACT_OFFICIAL_DEV50_SCREEN.md`, `EVOLVED_PROMPT_V17_CONTRACT_OFFICIAL_DEV50_VALIDATION.md`
- Manual audit: `evolved_v17_contract_official_dev50_manual_audit.jsonl`, `EVOLVED_PROMPT_V17_CONTRACT_MANUAL_AUDIT.md`
- Status: frozen selector gate failed; no answer-model calls made

v17 uses a separate query-contract call to distinguish questions from bare topics
and enumerate every requested relation. The selector must map every requirement ID
to exact compact source units, while deterministic parsing enforces the complete
requirement set, source-order union, numeric preservation, six-ID maximum, and
2,400-character cap. Independent coverage and adversarial relation auditors must
both accept the selection. Its frozen gate remains 90% precision, 70% recall, ten
valid active rows, and zero final execution or constraint failures.

The screen completed 50/50 without a request retry or length finish and passed
2,444 independent reconstruction checks. Full manual review found 30 answerable
targets and separated complete evidence from final machine activity:

- 13 selections were machine-active; 11 were complete and applicable.
- Precision was 84.6%, recall was 36.7%, and F1 was 51.2%.
- Five semantically complete selections failed the fixed six-ID constraint because
  the selector returned 7-23 IDs instead of a compact subset.
- The query contract converted alternatives into conjunctions on lines 210 and
  238, and incorrectly called the interrogative line 227 a bare topic.
- The relation auditor correctly rejected line 212's substitution of high cost for
  undervaluation, but incorrectly rejected line 228's explicit balance between
  equality of opportunity and familial intimacy.
- Active lines 243 and 246 remained false positives: Russia was used to represent
  the former USSR as a whole, and an initial expectation of parent-child rebellion
  was selected while the source's contrary conclusion was omitted.

Decision:

Do not run v17 answers. v17 materially improves active precision over v16
(`84.6%` versus `69.2%`) but loses recall (`36.7%` versus `50.0%`) and still fails
execution integrity. v18 should represent required versus alternative query
branches explicitly, make interrogative detection deterministic, repair oversized
ID sets with a constrained compaction pass, and audit population scope and
evidence direction against the complete target rather than selected units alone.

## v18: Grouped Alternatives and Full-Source Direction Audit

- Frozen prompt: `evolved_prompt_v18.md`
- Fresh split: official lines 251-300
- Runner: `run_evolved_prompt_v18_screen.sh`
- Screen and validator: `screen_evolved_prompt_v18_grouped_ids.py`, `validate_evolved_prompt_v18_grouped_ids.py`
- Status: fresh screen and complete manual audit finished; frozen gate failed on recall

v18 represents the contract as mandatory outer groups with alternative inner
relations, supplies a deterministic explicit-request signal, permits a single
selection-compaction repair, and gives both auditors the complete target source.
The direction auditor must reject omitted reversals and one-member population
substitutions while accepting a coherent premise-and-correction contrast.

Before freezing the fresh split, the prompt body was replayed only on audited v17
failures. Line 227 remained a question contract and correctly abstained for lack of
a normative population number. Line 238 became one OR group and selected the World
War II event. Line 246 selected both the common generation-gap premise and the
source's correction. Line 248 compressed a former 14-ID output to six IDs without a
repair call. Line 243 was initially still accepted from Russia-only evidence; an
explicit population-scope rule then made the direction auditor reject it. The final
replay passed 65 independent reconstruction checks. These rows are mechanism tests,
not an efficacy estimate or part of the v18 frozen gate.

Fresh-screen result:

- All `50/50` rows completed with no request error, length finish, final schema
  failure, or constraint failure. Independent reconstruction passed all `2937`
  checks, and the frozen prompt retained SHA-256
  `c9d1bb9089cb858d1e99192cabb87c7a1a915de43539eff00bd057f894a97b43`.
- The screen produced 20 machine-active selections. Manual audit found 32
  answerable targets, 18 valid active selections, and two active scope failures:
  line 284 used former US members of Congress for former politicians generally,
  while line 288 used a US-only DHS position for states generally.
- Precision was `90.0%`, recall `56.3%`, and F1 `69.2%`. Precision, activity,
  and execution passed; recall failed the frozen 70% requirement. No v18 answer
  calls were made.
- Ten answerable selections were already semantically complete but were
  rejected by an auditor (lines 252, 254, 256, 262, 268, 273, 280, 282, 293,
  and 298). The dominant errors were treating an interrogative contract as
  an affirmative answer proposition, demanding exact wording, or requiring every
  later example even when the selected evidence already supported a concise,
  non-misleading answer.
- Three further answerable targets were missed before or during selection. Line 285's explicit
  `Write` imperative was absent from the deterministic request-verb list and was
  classified as topic-only. Line 294's nuanced canon discussion was answerable,
  but the selector abstained. Line 292 selected campaign tactics but omitted the
  source's direct recommendations and conclusion about reciprocal loyalty. Line
  276 was correctly rejected because its selected
  pro-television opening omitted the source's decisive limits and rehabilitation
  priorities.

Decision:

Do not run v18 answers. v19 should make contract alternatives answer requirements
rather than truth-valued propositions, explicitly tell auditors that yes/no
evidence may support either direction, distinguish decisive reversals from
non-decisive examples or product drawbacks, add imperative request verbs such as
`write`, and retain the strict whole-population rule that caught line 288 during
manual audit.

## v19: Requirement Semantics and Calibrated Audit

- Frozen prompt: `evolved_prompt_v19.md`
- Frozen SHA-256: `d9b787d0ada52ca93eebb69552f54ee116407b51401ae11f6b70d034c84da373`
- Fresh split: official lines 301-350
- Runner: `run_evolved_prompt_v19_screen.sh`
- Screen and validator: `screen_evolved_prompt_v19_requirement_ids.py`, `validate_evolved_prompt_v19_requirement_ids.py`
- Status: fresh screen, independent validation, and complete manual audit finished;
  frozen gate failed on one final constraint error

v19 makes contract alternatives direction-neutral answer requirements, expands
deterministic request-verb detection, and separates the two semantic audits:
coverage decides whether selected units can answer each requirement, while the
second auditor checks only hard scope and material reversals. It also calibrates
qualified yes/no answers, ordinary non-exhaustive why-questions, contextual
normative reasoning, and concise selections that preserve decisive qualifications.

Pre-freeze mechanism replays used only manually audited v18 rows. In the final
candidate, answerable rows 252, 273, 276, 292, and 294 became active; compound row
274 remained rejected for its unsupported novels branch; and population-scope rows
284, 288, and 290 remained rejected. The final loyalty replay selected P009, P010,
P013, and P014 and passed both auditors. These adaptive replays are development
diagnostics, not an efficacy estimate and not part of the frozen gate.

Fresh-screen result:

- All `50/50` rows completed without request errors or length finishes. Independent
  reconstruction passed all `3033` checks, and the frozen prompt retained SHA-256
  `d9b787d0ada52ca93eebb69552f54ee116407b51401ae11f6b70d034c84da373`.
- The screen produced 37 machine-active selections. Manual audit found 43
  answerable targets, 34 valid active selections, and three active failures on
  lines 318, 325, and 328.
- Precision was `91.9%`, recall `79.1%`, and F1 `85.0%`. This is the first frozen
  screen to pass the semantic precision, recall, and activity gates; v18 was
  `90.0% / 56.2% / 69.2%` on its separate preceding split.
- Line 318 selected the Super Bowl LVII winner but omitted evidence that it was the
  latest game. Line 325 selected the interferometer layout but omitted how a wave
  changes the beam paths. Line 328 selected only perovskite cells for a plural
  advancements request.
- Six answerable rows were inactive. Five were appropriately rejected because the
  selected subset was incomplete (303, 316, 324, 329, and 335); line 345 was a
  coverage false negative because its selected units jointly supplied slavery and
  national-sovereignty causes despite one source unit ending mid-sentence.
- The only execution failure was line 329. Its initial seven-ID chocolate-process
  selection exceeded the six-ID limit. The one permitted compactor call returned
  six IDs and `2520` source characters, exceeding the `2400` cap, despite a normal
  `finish_reason=stop`. This was a constraint-compliance failure, not truncation.

Decision:

Do not run v19 answers because its preregistered zero-failure execution gate did not
pass. v20 should preserve v19 semantics, make process/list evidence capacity match
the number of mandatory stages, and permit a bounded second compaction call with
machine-generated feedback when the first repair remains invalid. It should also
require selected-only temporal evidence for `latest`/`last`, include the causal
signal for detection mechanisms, preserve genuine plural requests, and accept
cross-unit completion of a source sentence fragment. Develop only on audited v19
rows before freezing the next untouched split.

## v20: Resilient Requirement Coverage

- Frozen prompt: `evolved_prompt_v20.md`
- Frozen SHA-256: `708dc7226b6322aa6d3614566420a0f64ec311656d697455652f9e3588a5d68a`
- Fresh split: official lines 351-400
- Runner: `run_evolved_prompt_v20_screen.sh`
- Screen and validator: `screen_evolved_prompt_v20_resilient_ids.py`, `validate_evolved_prompt_v20_resilient_ids.py`
- Status: fresh screen, independent validation, and complete manual audit finished;
  frozen gate failed on recall and activity

v20 preserves v19's direction-neutral grouped contracts and two-auditor design.
It raises evidence capacity to 24 source units while retaining a 5000-character
hard cap, records up to two compaction rounds, and gives each repair exact parser
feedback. Deterministic constraints now require every identifiable labeled process
stage that fits the character cap and reject a selected dangling unit when its
contiguous continuation is absent. The prompt separately requires evidence for
temporal relations, phenomenon-to-detector signals, and at least two examples for
genuine plural requests.

Pre-freeze development used only manually audited v19 rows 316-345. The first
30-row replay fixed lines 316, 318, 324, 325, 328, and 329 without changing the
known negative decisions on lines 321 and 342. A 24-ID replay selected all ten beer
stages on line 335. Targeted final replays selected all eight labeled chocolate
steps on line 329 in 3327 characters and repaired line 345 to the independently
sufficient P001/P002 pair. These replays are mechanism tests, not an efficacy
estimate and not part of the frozen v20 gate.

Fresh-screen result:

- All `50/50` rows completed with no request error, length finish, final schema
  failure, or constraint failure. Independent reconstruction passed all `3162`
  checks, and the frozen prompt retained SHA-256
  `708dc7226b6322aa6d3614566420a0f64ec311656d697455652f9e3588a5d68a`.
- The screen produced nine machine-active selections, all nine of which were
  manually complete and applicable. Manual precision was therefore `100.0%`.
- Manual audit found 38 answerable targets. Recall was only `23.7%` and F1 was
  `38.3%`; the valid-treatment count of nine also missed the minimum of ten.
- The fresh split exposed a concentrated action-query failure. Thirty-eight rows
  used imperative requests, but the deterministic detector lacked common verbs
  such as `book`, `buy`, `create`, `download`, `enroll`, `order`, `purchase`,
  `reserve`, `schedule`, `sign up`, and `subscribe`. It classified 27 answerable
  action targets as topic-only.
- Line 375 additionally treated the user-supplied booking date and duration as
  facts the Airbnb source had to repeat, rather than dynamic parameters accepted
  by the booking interface. Line 358 selected an adequate Apple shop/store path
  but the direction auditor incorrectly demanded a URL or physical address.

Decision:

Do not run v20 answers. v21 should represent action requests explicitly, expand
deterministic imperative detection, and separate static evidence requirements
from dynamic transaction parameters such as party size, date, time, location,
and quantity. A source must still support the requested action, object, direction,
brand, and static qualifiers; dynamic values need not be repeated when the source
provides a suitable configurable action path. Develop only on audited v20 rows
before freezing untouched official lines 401-450.

## v21: Action-Aware Requirement Coverage

- Frozen prompt: `evolved_prompt_v21.md`
- Frozen SHA-256: `45fa2171e07af6962383c558a43b55e00ceec83e1d927c8e1ad7284eca49a08a`
- Fresh split: official lines 401-450
- Runner: `run_evolved_prompt_v21_screen.sh`
- Screen and validator: `screen_evolved_prompt_v21_action_ids.py`,
  `validate_evolved_prompt_v21_action_ids.py`
- Status: frozen after audited v20 development replay; fresh screen and complete
  manual audit finished

v21 addresses v20's concentrated action-query failure. It distinguishes question,
action, and topic signals; represents external actions directly in the contract;
and separates dynamic transaction parameters from source-verifiable action,
object, direction, brand, route, plan, and customization requirements. Numeric
tokens inside dynamic parameter substrings are not required in selected evidence.

The selector accepts either an explicit procedure/control or a concrete matching
offering, while preserving strict rejection of wrong actions, reversed direction,
unsupported eligibility, route or service-subtype mismatch, and automatic notices
that provide no user action. Qwen outputs for contract, selection, compaction, and
audits are constrained with strict vLLM JSON schemas. Action candidates use an
action-aware coverage auditor followed by a specialized hard-scope auditor; normal
information questions retain v20's independent scope-and-direction auditor.

Pre-freeze work used only manually audited v20 lines 358-400. The final 43-row
candidate replay produced 24 active selections: `TP=24`, `FP=0`, `FN=7`, and
`TN=12` against the existing manual labels, for `100.0%` precision, `77.4%`
recall, and `87.3%` F1. It made 138 successful API batches, used one compaction
repair, and had no request error, length finish, malformed structured response, or
final constraint failure. Independent reconstruction passed all 3188 checks.
These adaptive development results are mechanism evidence, not a fresh efficacy
estimate and not part of the frozen v21 gate.

Decision:

The frozen fresh screen on untouched official lines 401-450 completed 50/50 rows
with 153 successful API batches, no retries or length finishes, and 3669/3669
independent validation checks passing. It produced 24 machine-active selections.
Manual review found all 24 active selections complete and applicable, for 100.0%
precision, but only 24 of 35 answerable targets were activated, for 68.6% recall
and 81.4% F1. The eleven answerable misses were lines 403, 406, 408, 413, 414,
424, 425, 434, 446, 447, and 449. Five exact-anchor-invalid contracts and one
over-limit final compactor result make six frozen final-constraint failures.

Do not run v21 answers. The precision and activity gates passed, but recall missed
the 70% gate by one active target and the no-final-constraint-failure gate failed.
The next version should preserve v21's zero active false positives while repairing
short informational topic queries, overly literal anchor validation, calibrated
subtype and document-scope auditing, and deterministic evidence compaction.

## v22: Calibrated Implicit-Request Coverage

- Frozen prompt: `evolved_prompt_v22.md`
- Frozen SHA-256: `5681ff9b1bab313cb88a3415498552fe65dc128e05d8fd56174e5076343b961b`
- Development split: audited official lines 401-450
- Reserved fresh split: untouched official lines 451-500
- Screen and validator: `screen_evolved_prompt_v22_action_ids.py`,
  `validate_evolved_prompt_v22_action_ids.py`
- Development runner: `run_evolved_prompt_v22_development_replay.sh`
- Fresh runner: `run_evolved_prompt_v22_screen.sh`
- Status: frozen fresh screen complete; frozen gate failed only on execution

v22 treats non-action search-style phrases as implicit information requests rather
than automatically discarding them as topics. It requires a minimal relation-only
contract, preserves proper-name spelling, accepts anchors across presentation-only
case and whitespace differences, and drops an invalid optional anchor only when at
least one normalized exact query anchor remains. Named-entity and semantic changes
remain auditor failures. The 5000-character evidence cap is removed; the existing
twenty-four-unit limit and 500-character unit construction imply a 12000-character
physical maximum without truncating a selected unit.

The first complete replay recovered the topic and anchor misses but exposed one
false positive where the contract changed a generic street-speed request into an
unrequested "or explain that it varies" alternative. It produced 32 active rows,
31 valid treatments, 96.9% precision, 88.6% recall, and 92.5% F1. This version is
preserved as `evolved_prompt_v22_v1.md` with its full output and audit artifacts.

The second replay forbids that contract escape, restores the generic-jurisdiction
boundary, and synchronizes the structural-count and scoped-subtype calibrations
across both auditors. It completed 50/50 rows with 176 successful API batches,
zero retries, zero length finishes, zero final constraint failures, and 3784/3784
independent reconstruction checks passing. Manual review found 33/33 active
selections valid: 100.0% precision, 94.3% recall, and 97.1% F1. Line 434 remained
a correct rejection because selected former wives omitted the current relationship;
line 446 remained a conservative document-co-reference miss. Every development
gate passed.

Decision:

The frozen prompt was run on untouched official lines 451-500. The screen completed
50/50 rows with 174 successful API batches, zero additional attempts, zero length
finishes, and 3774/3774 independent reconstruction checks passing. It produced 33
machine-active selections. Complete manual review found 35 answerable targets, 31
valid active selections, 93.9% precision, 88.6% recall, and 91.2% F1.

Two active selections failed manual review. Line 451 treated a malformed suffix
gloss and usage examples as a definition of the noun `kin`. Line 458 selected only
the negative side of a target containing explicit conflicting informal claims
about Wayne Static. Four answerable targets did not become valid treatments: line
455 was a semantically complete selection rejected because the exact `9066` token
did not recur in its source units; line 458 was the active conflict above; line 472
was an explicitly scoped Dublin price estimate rejected as though it were an
unqualified universal price; and line 500 was an explicit no-fixed-percentage,
salary-plus-bonus mutual-fund compensation answer that the selector abstained on.

Do not run v22 answers. Precision, recall, and activity passed their frozen gates,
but the single line-455 deterministic numeric failure violated the zero-final-
constraint-failure gate. Use only the now-audited lines 401-500 to develop v23, and
reserve a new untouched official interval for its frozen screen. The executable
fresh runner and validator are authoritative for the 451-500 split; the frozen
prompt's final metadata paragraph retains a stale 401-450 split label, but that
paragraph is not extracted into any model prompt and did not affect the validated
run configuration.

## Reproducibility

- `run_geo_split_model_experiment.py` executes all methods and saves full optimizer prompts, raw optimizer responses, parsed sources, answer prompts, answers, attempts, and per-completion objective scores.
- `run_geo_split_model_parallel.py` provides query-level concurrency and resumability.
- `analyze_prompt_evolution.py` compares prompt versions on shared successful query lines and performs deterministic quotation and numeric-evidence audits.
