# Evolved Prompt v11 Held-Out Answer Experiment

## Scope

- Official held-out lines: `51-70`
- Rows: `20/20`; errors: `0`
- True-positive ID-evidence treatments: `11/20`
- Conditions: unchanged baseline, query-only header, and exact selected-unit expansion.
- Machine-inactive or manually rejected evidence conditions are exact baseline prompt-cache no-ops.

## Effects

| Population | Comparison | N | Wordpos | 95% query bootstrap interval | Word | Position |
|---|---|---:|---:|---:|---:|---:|
| all held-out rows | id evidence vs baseline | 20 | +0.5% | [-11.7%, +14.6%] | +4.5% | +2.9% |
| all held-out rows | query header vs baseline | 20 | -1.6% | [-18.8%, +19.6%] | +3.3% | -3.3% |
| all held-out rows | id evidence vs query header | 20 | +2.2% | [-10.4%, +16.3%] | +1.1% | +6.5% |
| active true positives | id evidence vs baseline | 11 | +0.8% | [-15.7%, +23.3%] | +6.9% | +4.4% |
| active true positives | query header vs baseline | 11 | -6.6% | [-26.3%, +25.4%] | +0.3% | -8.8% |
| active true positives | id evidence vs query header | 11 | +7.9% | [-10.0%, +25.7%] | +6.6% | +14.4% |

## Citation Rate

| Population | Baseline | Query header | ID evidence |
|---|---:|---:|---:|
| all 20 | 71.0% | 73.0% | 72.0% |
| active 11 | 92.7% | 94.5% | 94.5% |

## Integrity

- New answer batches: `51`; exact prompt-cache reuse: `9`
- Additional attempts: `0`
- Length finishes: `0`
- Wall time: `24.0` minutes
