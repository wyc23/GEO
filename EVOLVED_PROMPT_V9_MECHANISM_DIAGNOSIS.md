# Evolved Prompt v9 Mechanism Diagnosis

## Main Finding

The deterministic paragraph result does not show a broad context-completion effect. Its positive aggregate is concentrated in the three context-valid queries that the generated-bundle machine gate missed.

- Paragraph manual-active set: `11` lines `[3, 8, 11, 12, 16, 28, 31, 33, 36, 39, 50]`
- Generated-gate true positives within that set: `8` lines `[3, 8, 11, 12, 28, 33, 36, 50]`
- Missed paragraph-valid rows: `3` lines `[16, 31, 39]`
- Share of aggregate paragraph-minus-baseline net gain contributed by the missed rows: `120.3%`

## Subset Effects

| Subset / treatment | N | Wordpos | Word | Position |
|---|---:|---:|---:|---:|
| complete paragraph vs baseline, all manual-valid | 11 | +25.5% | +22.0% | +21.2% |
| complete paragraph vs baseline, generated-gate true positives | 8 | -6.6% | -6.5% | -4.6% |
| complete paragraph vs baseline, gate misses | 3 | +146.5% | +105.1% | +102.3% |
| generated bundle vs baseline, true positives | 8 | -18.7% | -18.6% | -19.2% |
| generated bundle vs complete paragraph, true positives | 8 | -13.0% | -13.0% | -15.3% |

## Per-Query Paragraph Effects

| Line | Gate | Baseline | Paragraph | Absolute change | Query |
|---:|---|---:|---:|---:|---|
| 3 | `true_positive` | 20.387 | 19.459 | -0.928 pp | who was the aztec ruler when the spanish arrived |
| 8 | `true_positive` | 26.375 | 17.641 | -8.734 pp | who won the champions league final in 2016 |
| 11 | `true_positive` | 23.174 | 27.407 | +4.233 pp | did the jacksonville jaguars ever make it to the superbowl |
| 12 | `true_positive` | 6.907 | 10.393 | +3.485 pp | what is the prince of persia in the bible |
| 16 | `missed` | 18.466 | 27.967 | +9.501 pp | what is the definition of the word hosanna |
| 28 | `true_positive` | 22.152 | 21.472 | -0.681 pp | when did the movie breakfast club come out |
| 31 | `missed` | 2.200 | 18.601 | +16.401 pp | which of the following was true about the great recession of 2008 |
| 33 | `true_positive` | 1.839 | 3.415 | +1.576 pp | who played bubba in the heat of the night |
| 36 | `true_positive` | 19.291 | 5.882 | -13.409 pp | what does the phrase tippecanoe and tyler too mean |
| 39 | `missed` | 11.220 | 32.025 | +20.805 pp | which came first the walking dead comic or show |
| 50 | `true_positive` | 0.000 | 6.583 | +6.583 pp | where does the sound come from when you crack your knuckles |

## Interpretation

- The eight generated-gate true positives are not a weaker sample of a generally positive mechanism: complete paragraphs are already negative versus baseline on exactly those eight rows.
- The three misses have very low or moderate baseline exposure, especially line 31 at `2.200`, and produce unusually large gains. Selecting them after observing semantic validity and effects would severely overstate generalization.
- Generated bundles also underperform complete paragraphs on their own eight true-positive rows, so shorter context fields do not preserve the observed paragraph behavior.
- v10 may repair execution defects to recover lines 16, 31, and 39 prospectively, but it must be judged on all 18 rows and then on held-out queries. Recovering these known high-gain development cases is not evidence of a general method by itself.
- No first-50 scale-up is justified yet. The next gate requires better machine precision/recall plus a positive strict-gate ITT that is not dominated by these three known rows.
