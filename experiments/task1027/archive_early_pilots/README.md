# task1027 execution

Start with REPORT.md and TARGET_REVIEW_PACK.md. Original user inputs stay in
task1027/. Derived files use canonical IDs B2B:n / B2C:n. No original inputs are
rewritten. Model-service credentials are read from task1027/llm_service.md and are
not copied into outputs. Do not publish that credential file.

Run from repository root using the geo Python environment:

```bash
python task1027_prepare.py
python -m unittest test_task1027 test_evaluate_geo_vendor -v
python run_task1027_pilot.py --mode review
python run_task1027_pilot.py --mode run \
  --query-ids B2B:25,B2C:23 \
  --methods simple_language_mine --completions 2
python summarize_task1027.py
```

`--mode run` requires the exact frozen target objects in target_approvals.json.
Current approvals are coding-agent direct-text checks for diagnostic use, not
independent human annotation. Approval does not verify live site ownership or the
truth of webpage claims. Do not approve the remaining pilot by copying model flags.
B2C:137 is preserved as an inspected candidate but is not in the executed experiment;
its current model review failed exact-evidence validation.

Without `--methods`, the runner selects the original nine methods. This has not
been executed on all 16 queries. With one baseline and one method on each role,
two queries at two completions produce 12 independently requested answers; the
baseline is displayed twice for A/B target metrics. Both A/B sources always remain
in context; only one source is modified per condition. Existing source position and
length differences mean this is not a causal source-identity manipulation.

Actual generation and judge model is cn:deepseek-v4.1-flash from the supplied service.
The endpoint returned deepseek-v4.1-flash. No Qwen endpoint is used. Service diagnostics
showed native system instructions were not honored in a minimal test, so
single-user-envelope-v1 explicitly carries logical messages in one user message.
The original GEO prompt strings are preserved, but the wire prompt is different.
Thinking is explicitly disabled after a successful service probe. These choices
are recorded and should remain fixed when comparing conditions.

Each completion has an independent sample ID in the cache key. Rerunning the same
sample reuses its request result; different completion IDs do not reuse generation.
The cache also binds endpoint, model, messages, transport mode, thinking mode,
temperature and initial output budget. A server-side model replacement behind the
same name is not detectable: use a new output directory then. Request failures,
empty responses and length finishes are not silently scored as successful answers.
Initial output budget is 8192 with adaptive ceiling 32768; input is never truncated.

Review JSON validation errors and judge JSON validation errors are retained. The
judge rubric is vendor-v1.2, with known factual-support reliability limitations from
the prior smoke test. No target-vendor claims is not perfect factuality. Formal
recommendation eligibility uses the approval label, not the judge's prediction.

`source_annotations.jsonl` retains provided occured_natural and independently
recomputed exact/normalized matches. Unmatched is not proof of supplementation or
of never appearing in natural search. All supplied natural searches use product
prefixes; do not describe them as verbatim original-query retrieval. CSV BOM and
the empty row are handled; normalized CSV and JSONL links have canonical query IDs.

All JSONL/JSON files are locally ignored by existing repository rules. Archive
them explicitly with an input/config/code manifest when publishing results; a git
commit alone does not capture them. No commit/push was performed for this task.
