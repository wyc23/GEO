# Evolved Prompt v11-v13 Conclusion

## Question

Can a modern, grounded improvement prompt recover a large GEO exposure gain with
Qwen3.6 after eliminating optimizer refusals, copied-text errors, unsupported
quotes, and invalid statistics?

## Controlled Sequence

All three answer experiments use the same official lines 51-70 and the same saved
five Qwen3.6 completions for every reference condition. Eleven treatments passed
the v11 machine gate and full manual support audit. Inactive cases are exact
baseline prompt-cache no-ops.

| Version | Active target transformation | New answer batches | Validation |
|---|---|---:|---|
| v11 | Repeat selected exact evidence above unchanged full source | 51 total across baseline/controls/treatment | 1,248 checks, PASS |
| v12 | Replace target with only query and selected exact evidence | 11 | 642 checks, PASS |
| v13 | Add audited direct answer and exact evidence above unchanged full source | 11 | 696 checks, PASS |

v13's generation screen separately passed 670 checks. All 11 direct answers were
accepted by two automated auditors and full manual review. There were no request
errors, retries, empty answers, or terminal length finishes in any answer replay.

## Results

The primary population below is the same 11 manually accepted treatments.

| Version | Wordpos vs baseline | Word | Position | Target cited |
|---|---:|---:|---:|---:|
| Baseline | reference | reference | reference | 51/55 (92.7%) |
| v11 exact-evidence expansion | +0.8% | +6.9% | +4.4% | 52/55 (94.5%) |
| v12 extract-only | -2.0% | -0.4% | +1.1% | 48/55 (87.3%) |
| v13 grounded direct-answer prefix | -1.1% | -3.5% | +2.7% | 51/55 (92.7%) |

The corresponding intention-to-treat wordpos effects over all 20 rows were
`+0.5%`, `-1.3%`, and `-0.7%`. Every predeclared fresh-held-out efficacy gate
failed. Bootstrap intervals crossed zero throughout.

## What This Rules Out

1. **Optimizer refusal is not the remaining cause.** v11 selected exact IDs and
   v13 generated all 11 direct answers without refusal or no-op.
2. **Unsupported generation is not the remaining cause.** Every active fact is
   traceable to exact source offsets; v13 achieved 100% manual acceptance.
3. **Output truncation is not the remaining cause.** All saved answer calls ended
   normally and the independent validators recomputed the official metrics.
4. **Raw evidence is not merely too long.** Removing the full source in v12 made
   citation incidence and exposure worse.
5. **The answer model does not merely need a concise answer sentence.** v13's
   explicit grounded answer restored the citation rate lost by v12 but did not
   improve it over baseline or v11.

## Mechanism

These targets were already cited in 51 of 55 baseline completions. Target-only
rewrites therefore had almost no citation-recall headroom. The remaining metric
depends on how Qwen allocates citation share and position among five competing
sources. Repeating, shrinking, or summarizing facts that competing sources also
state does not reliably displace those competitors.

The v11 per-query result also showed substantial five-completion sampling
variation: line 59 lost 23.8 absolute wordpos points under v11 despite every
completion citing the target, then gained under v12. That sensitivity does not
invalidate the aggregate, but it prevents interpreting a single favorable row or
post-hoc subset as a prompt effect.

## Decision

Close the target-only content-shape family. Another heading, repetition count, or
summary format would reuse a mechanism that has now failed three controlled
tests. The next prompt family must be contrastive: provide the query and all five
sources, identify answer-bearing target facts that are absent or materially more
specific than competitor evidence, and promote only those facts. It should first
run a screen-only development gate and then use fresh official lines for any
answer evaluation.

This conclusion is specific to grounded source optimization with the current
Qwen3.6 answer model. The separate original-prompt Qwen3.8-uncensored campaigns
remain necessary to measure how much ungrounded historical GEO instructions can
move the same evaluator.
