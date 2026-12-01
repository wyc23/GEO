# Phase2 staged diagnostic

Start with SUMMARY_CN.md, PROTOCOL.md, TARGET_DECISIONS.md and REPORT.md.
Independent human target/evaluator review is not claimed to be complete.

From repository root, using the geo environment:

```bash
python review_task1027_targets.py
python -m unittest test_geo_brand_metrics test_task1027_calibration test_task1027 test_evaluate_geo_vendor -v
python calibrate_task1027_evaluation.py --output-dir experiments/task1027/phase2/calibration_v13_regression --judge-version vendor-v1.3 --seen-regression
python run_task1027_pilot.py --mode run \
  --output-dir experiments/task1027/phase2 \
  --reviews experiments/task1027/target_reviews.jsonl \
  --approvals experiments/task1027/phase2/target_approvals.json \
  --query-ids B2B:60,B2C:159 --methods simple_language_mine --completions 5 \
  --judge-version vendor-v1.3 --protocol-file experiments/task1027/phase2/PROTOCOL.md
python analyze_task1027_phase2.py
```

The first vendor-v1.2 calibration remains in this directory; do not overwrite it
with the newer rubric. Revised v1.3 uses a separate output directory. All 24 cases
have been seen, so they are regression checks, not a fresh holdout. Expected labels
are agent-authored fictional controls and are never sent to the judge.

Prior phase1 results are not overwritten. Model calls use only the supplied service,
single-user-envelope-v1 transport and disabled thinking. Output files contain
logical and actual wire messages, results, usage and finish reasons, not API keys.
Cached sample IDs preserve independent requests for distinct completions.

The whole selected page is optimized, not just target-brand sentences. Competitor
edits are measured descriptively, not treated as an unauthorized-change failure.
Source PAWC and new brand PAWC proxy have different duplicate-citation policies;
compare each only to its own baseline, not by subtracting the two scores.
target_pawc_same_policy is available as a compatible upper bound for the joint proxy.

semantic_audit preserves raw judge outputs while flagging cases in which the model
infers a named brand from source ownership or contradicts explicit alias matching.
Such cases are not trusted for recommendation summaries without review. These
checks do not establish overall recommendation or factual-support correctness.

real_answer_blind_review20.jsonl contains 20 unlabelled unique new answers and full
source contexts, without model predictions. See REAL_ANSWER_REVIEW_GUIDE.md. Do not
describe this packet as completed human evaluation. Any new rubric tuned on these
answers needs a separate, genuinely unseen evaluation set before formal claims.
