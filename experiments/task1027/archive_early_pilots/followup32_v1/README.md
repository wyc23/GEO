# Reproduce The Follow-up

From repository root, using the geo environment:

```bash
python prepare_task1027_followup.py --output-dir experiments/task1027/followup32_v1
python -u run_task1027_campaign.py \
  --run-dir experiments/task1027/followup32_v1 \
  --workers 2 --per-cell 4 --max-screen-per-cell 40 --completions 5 \
  --methods simple_language_mine,technical_terms_mine,citing_credible_mine \
  --exclude-manifest experiments/task1027/followup32_v1/excluded_prior_queries.jsonl \
  --analysis-output-dir experiments/task1027/followup32_analysis_v1
```

Do not edit frozen code, protocol or inputs during the run. A changed configuration requires a new directory.

Files: `status.json` / `PROGRESS.md` for actual progress; `screening_decisions.jsonl` for every source-review outcome; `targets_frozen.jsonl` for final selection; `queries/*/service_calls.jsonl` for full logical/wire prompts and raw responses; `results.jsonl` for saved conditions. Credentials are not logged.

Historical audit: `../formal_audit_v1/REPORT.md`; complete worked examples: `../formal_audit_v1/EXAMPLES.md`. Historical raw data are retained in `../formal_20261031_full9/`.
