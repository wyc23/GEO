# New vendor evaluator smoke test

This is a two-query workflow test, not an effect estimate or matched B2B/B2C comparison.
Inputs are frozen excerpts from geo_v2.zip. Coffee Machine / first Decision queries
are selected before generation. Targets are WMF and Philips manufacturer domains,
not the dataset's old sugg_idx. Ownership is based on the supplied domain/body;
this run does not independently verify live website ownership.

Original GEO improvement and answer prompts remain unchanged. Optimizer:
qwen3.8-27b-unsensored; answer and judge: qwen3.6-27b. All nine original improvements
plus identity, two answers per condition. Identity reuses baseline answers and is
not additional independent evidence. Inputs and outputs must not be combined with
older experiments whose source sets differ.

## Evaluation contract

`evaluate_geo_vendor.py` evaluates the saved answers rather than generating new ones.
It preserves the existing source metrics and adds:

- Alias mention presence and non-overlapping occurrence count, citation validity.
- Judge mention, neutral/positive/top/negative/mixed recommendation with exact answer quotes.
- Target-vendor claim support against original AND supplied source texts. This is
  model-judged support, not independent full-answer factuality certification.
- Judge parse/validation failures and raw attempts, never silently counted as success.

Recommendation eligibility is frozen in dataset.jsonl: B2B service requirements
false, B2C product selection true. Judge eligibility is retained for disagreement
audit, but does not determine the recommendation denominator. Alias matching and
judge mention can disagree; review these cases rather than automatically merging.
List position alone is not a top recommendation. No claims means support is not
applicable, not 100% factuality. Same answer model and judge can share biases; this
smoke test requires manual review before scaling.

## Reproduce

Run from the repository root in the geo environment, with model endpoints available
at localhost:18000 and localhost:18001. Scripts do not configure SSH credentials.

```bash
python prepare_geo_vendor_pilot.py
python -m unittest test_evaluate_geo_vendor -v
python run_geo_split_model_experiment.py \
  --dataset experiments/geo_v2_vendor_pilot/dataset.jsonl \
  --output-jsonl experiments/geo_v2_vendor_pilot/answers.jsonl \
  --output-md experiments/geo_v2_vendor_pilot/GENERATION.md \
  --num-completions 2 --optimizer-max-tokens 8192 \
  --answer-max-tokens 4096 --adaptive-max-tokens 32768 --timeout 600
python evaluate_geo_vendor.py \
  --dataset experiments/geo_v2_vendor_pilot/dataset.jsonl \
  --results experiments/geo_v2_vendor_pilot/answers.jsonl \
  --output experiments/geo_v2_vendor_pilot/evaluation_v1_2.jsonl
```

Outputs include dataset, original optimizer prompts/responses and final answers,
full judge inputs/raw responses, source metrics, and automatic summaries. The judge
uses one combined rubric per answer; identical full judge inputs share a result.
Truncated judge output is retried with increasing budget up to 16384 tokens.
Three failed attempts produce judge_error. On rerun, successful exact-input judge
results are reused from the existing output; failures are retried. A changed model,
endpoint, rubric or input changes the cache key. Preserve a completed batch before
changing configuration. Cache keys do not detect server-side model replacement;
use a new output file if the endpoint model changes behind the same name.

`evaluation.jsonl` preserves initial vendor-v1 evaluation, including exact-quote
validation failures. `evaluation_v1_1.jsonl` uses explicit Markdown-preserving
quote instructions and validation-error feedback on retry. The source generation
answers are identical between these evaluator runs. Every retry stores its actual
messages and raw response. The change is confined to the evaluation prompt.

`evaluation_v1_2.jsonl` additionally separates reported reviewer endorsement from
answer endorsement and disallows inferring reliability/verified-reviewer status
from ratings. See REPORT.md and MANUAL_AUDIT.json: factual support false positives
still exist, so the judge is a screening aid, not a validated final factuality score.
