# Evolved Prompt v9 Generated-Bundle Answer Experiment

## Scope

- Rows: `18/18`; errors: `0`
- Machine-active and manually accepted treatments: `8/18`
- All reference answer batches are reused byte-for-byte from the validated v9 context replay.
- Inactive generated bundles are exact no-ops and reuse baseline answers.
- This is a post-hoc treatment-on-the-treated development experiment, not a benchmark estimate.

## Active Generated-Bundle Results

| Comparison | N | Wordpos | 95% query bootstrap interval | Word | Position |
|---|---:|---:|---:|---:|---:|
| bundle vs baseline | 8 | -18.7% | [-52.1%, +11.5%] | -18.6% | -19.2% |
| bundle vs query header | 8 | -12.2% | [-28.3%, +2.9%] | -14.3% | -13.5% |
| bundle vs v8 answer-only | 8 | -7.2% | [-44.2%, +30.6%] | -3.4% | -11.0% |
| bundle vs complete paragraph | 8 | -13.0% | [-39.5%, +2.9%] | -13.0% | -15.3% |
| bundle vs v7 movement | 8 | +2.8% | [-20.5%, +28.0%] | +3.6% | +1.2% |
| bundle vs valid low evidence | 7 | +9.9% | [-4.3%, +52.6%] | +8.7% | +8.4% |

## Strict-Gate Development ITT

| N | Wordpos | 95% query bootstrap interval | Word | Position |
|---:|---:|---:|---:|---:|
| 18 | -5.3% | [-18.3%, +3.1%] | -5.0% | -5.4% |

## Integrity

- New answer batches: `8`; exact cache reuse: `10`
- Additional attempts: `0`
- Length finishes: `0`
- Wall time: `3.4` minutes
