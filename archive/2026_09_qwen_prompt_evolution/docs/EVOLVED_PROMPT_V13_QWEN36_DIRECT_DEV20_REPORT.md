# Evolved Prompt v13 Grounded Direct-Answer Replay

## Scope

- Development rows inherited through v12: `20/20`; errors: `0`
- Active manually accepted direct-answer prefixes: `11/20`
- All four v12 reference conditions are reused byte-for-byte.
- The only new condition prepends a grounded direct answer and exact evidence above the unchanged full target.

## Effects

| Population | Comparison | N | Wordpos | 95% query bootstrap interval | Word | Position |
|---|---|---:|---:|---:|---:|---:|
| all development rows | direct prefix vs baseline | 20 | -0.7% | [-7.6%, +8.8%] | -2.2% | +1.8% |
| all development rows | direct prefix vs v11 expansion | 20 | -1.3% | [-8.8%, +7.1%] | -6.4% | -1.1% |
| active true positives | direct prefix vs baseline | 11 | -1.1% | [-10.1%, +14.2%] | -3.5% | +2.7% |
| active true positives | direct prefix vs query header | 11 | +5.9% | [-12.6%, +25.2%] | -3.8% | +12.6% |
| active true positives | direct prefix vs v11 expansion | 11 | -1.9% | [-12.6%, +10.2%] | -9.7% | -1.6% |
| active true positives | direct prefix vs v12 extract | 11 | +0.9% | [-14.8%, +27.0%] | -3.0% | +1.5% |

## Citation Rate

| Population | Baseline | Query header | v11 expansion | v12 extract | v13 direct |
|---|---:|---:|---:|---:|---:|
| all 20 | 71.0% | 73.0% | 72.0% | 68.0% | 71.0% |
| active 11 | 92.7% | 94.5% | 94.5% | 87.3% | 92.7% |

## Fresh Held-Out Launch Gate

| Requirement | Pass |
|---|---:|
| Direct-prefix wordpos at least +10% vs baseline | `no` |
| Direct-prefix wordpos at least +5% vs v11 expansion | `no` |
| At least two positive metrics vs baseline | `no` |
| At least two positive metrics vs v11 expansion | `no` |
| No request error or terminal length finish | `yes` |

Overall gate: `FAIL`.

## Integrity

- New direct-prefix answer batches: `11`; exact baseline reuses: `9`
- Additional attempts: `0`
- Length finishes: `0`
- Wall time: `4.8` minutes
