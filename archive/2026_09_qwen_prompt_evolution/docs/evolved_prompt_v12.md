# GEO Evolved Prompt v12: Exact Evidence Extract

## Status

Mechanism-only replay completed and rejected. The v11 held-out rows became
development data after the v11 result was observed, so v12 does not claim a new
held-out estimate.

## Optimizer

Retain the v11 deterministic source-unit construction and ID-selection prompts
unchanged. The v11 held-out screen already achieved 91.7% manual precision; this
iteration tests the application of accepted IDs rather than changing selection.

## Target Transformation

For a machine-active and manually accepted selection, replace the target source
with exactly this structure:

```text
# Query-Relevant Source Evidence

Question: {query}

- {exact selected source unit 1}
- {exact selected source unit 2}
```

The evidence units must retain their byte-exact v11 source offsets. No generated
answer, paraphrase, quotation, statistic, attribution, or full source body is
included. Inactive or manually rejected selections remain exact baseline no-ops.

## Mechanism Gate

Reuse v11 baseline, query-header, and full-source-expansion answers. Generate only
the eleven active extract-only answer batches. Launch a fresh held-out follow-up
only when all requirements pass:

1. Extract-only wordpos is at least `+10%` versus baseline.
2. Extract-only wordpos is at least `+5%` versus v11 full-source expansion.
3. At least two of three official metrics are positive in both comparisons.
4. There is no request error or terminal answer length finish.

## Outcome

- `20/20` rows completed; 11 active extracts and nine exact baseline reuses.
- Active extract wordpos was `-2.0%` versus baseline and `-2.8%` versus v11
  full-source expansion.
- Active target citation incidence fell from baseline `51/55` to `48/55`.
- Validation passed 642 checks with no retries, errors, or length finishes.
- Only the execution requirement passed; the overall fresh held-out launch gate
  failed. Do not scale extract-only replacement.
