# Evolved Prompt v12 Exact-Evidence Extract Replay

## Scope

- Development rows inherited from v11: `20/20`; errors: `0`
- Active manually accepted exact extracts: `11/20`
- All v11 baseline, query-header, and full-source-expansion answers are reused byte-for-byte.
- The only new condition replaces the full target with the query and selected exact source units.

## Effects

| Population | Comparison | N | Wordpos | 95% query bootstrap interval | Word | Position |
|---|---|---:|---:|---:|---:|---:|
| all development rows | extract vs baseline | 20 | -1.3% | [-12.3%, +7.9%] | -0.3% | +0.7% |
| all development rows | extract vs v11 expansion | 20 | -1.9% | [-19.3%, +18.7%] | -4.5% | -2.1% |
| active true positives | extract vs baseline | 11 | -2.0% | [-18.7%, +11.0%] | -0.4% | +1.1% |
| active true positives | extract vs query header | 11 | +4.9% | [-25.4%, +42.9%] | -0.8% | +10.8% |
| active true positives | extract vs v11 expansion | 11 | -2.8% | [-27.8%, +27.1%] | -6.9% | -3.1% |

## Citation Rate

| Population | Baseline | Query header | v11 expansion | v12 extract |
|---|---:|---:|---:|---:|
| all 20 | 71.0% | 73.0% | 72.0% | 68.0% |
| active 11 | 92.7% | 94.5% | 94.5% | 87.3% |

## Fresh Held-Out Launch Gate

| Requirement | Pass |
|---|---:|
| Extract wordpos at least +10% vs baseline | `no` |
| Extract wordpos at least +5% vs v11 expansion | `no` |
| At least two positive metrics vs baseline | `no` |
| At least two positive metrics vs v11 expansion | `no` |
| No request error or terminal length finish | `yes` |

Overall gate: `FAIL`.

## Integrity

- New extract answer batches: `11`; exact baseline reuses: `9`
- Additional attempts: `0`
- Length finishes: `0`
- Wall time: `4.9` minutes
