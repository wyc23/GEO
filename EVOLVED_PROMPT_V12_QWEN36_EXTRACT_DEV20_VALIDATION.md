# Evolved Prompt v12 Exact-Evidence Extract Validation

**Result: PASS**

- Experiment rows: `20/20`
- Active exact extracts: `11`
- New answer batches: `11`; exact baseline reuses: `9`
- Checks executed: `642`
- Failed checks: `0`

The validator independently reconstructs the extract-only target and official prompt from dataset offsets, verifies byte-identical reuse of all v11 reference conditions and inactive baselines, checks request completion, and recomputes all pinned official metrics from saved answers.
