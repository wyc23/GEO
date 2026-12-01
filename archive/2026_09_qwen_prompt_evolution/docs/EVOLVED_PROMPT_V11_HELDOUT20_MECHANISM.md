# Evolved Prompt v11 Held-Out Mechanism Diagnosis

## Finding

v11 solved the copied-text selection problem, but not the exposure mechanism. Its manually accepted exact evidence usually came from target sources that Qwen3.6 already cited. Repeating those passages above the unchanged full source therefore had little room to increase citation incidence, while five stochastic completions per condition left the exposure-share estimate sensitive to individual rows.

- Active true positives: `11`; positive/negative wordpos movements: `8/3`
- Baseline target citation incidence: `51/55` (`92.7%`)
- ID-evidence target citation incidence: `52/55` (`94.5%`)
- Net new target-cited completions: `1`
- Largest negative row: line `59`, `-23.8` absolute wordpos points
- Active wordpos without that post-hoc outlier: `+11.4%`; this sensitivity is diagnostic, not the primary estimate

## Aggregate Effects

| Population | Comparison | N | Wordpos | Word | Position |
|---|---|---:|---:|---:|---:|
| all held-out | ID evidence vs baseline | 20 | +0.5% | +4.5% | +2.9% |
| active true positives | ID evidence vs baseline | 11 | +0.8% | +6.9% | +4.4% |
| active true positives | ID evidence vs query header | 11 | +7.9% | +6.6% | +14.4% |
| active true positives | query header vs baseline | 11 | -6.6% | +0.3% | -8.8% |

## Active Queries

Scores below are absolute target `simple_wordpos` percentages. Citation counts are out of five completions.

| Line | Rank | Baseline | Header | ID evidence | Evidence minus baseline | Cited B/H/E | Evidence chars | Query |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 52 | 1 | 10.2 | 11.2 | 11.7 | +1.4 | 5/5/5 | 870 | how many pairs of legs does a centipede have |
| 55 | 2 | 72.9 | 57.2 | 74.5 | +1.6 | 5/5/5 | 166 | where was the tv show the rifleman filmed |
| 56 | 1 | 29.3 | 43.7 | 31.5 | +2.3 | 5/5/5 | 635 | who won the first season of america's got talent |
| 58 | 3 | 4.0 | 6.0 | 10.9 | +6.9 | 1/2/3 | 849 | who sings the christmas song all i want for christmas is you |
| 59 | 2 | 66.1 | 33.7 | 42.2 | -23.8 | 5/5/5 | 204 | how okd was sean white in his first olympics |
| 60 | 5 | 25.2 | 23.5 | 21.9 | -3.4 | 5/5/5 | 899 | unable to build nests or care for their young |
| 61 | 3 | 18.3 | 14.2 | 19.6 | +1.3 | 5/5/5 | 357 | when will the la sagrada familia be finished |
| 64 | 5 | 16.7 | 18.5 | 27.0 | +10.3 | 5/5/5 | 775 | what type of car is a g wagon |
| 67 | 5 | 19.2 | 19.4 | 20.3 | +1.0 | 5/5/5 | 787 | what are the outliers in a data set |
| 68 | 5 | 10.4 | 12.7 | 10.1 | -0.4 | 5/5/5 | 465 | who were the first disciples to be called |
| 70 | 2 | 23.4 | 36.1 | 28.5 | +5.2 | 5/5/4 | 544 | from what god is the name egypt derived |

## Interpretation

1. The screen is no longer the primary failure: held-out manual precision was 91.7%, and all admitted treatments used exact source offsets.
2. Citation incidence was already near its ceiling. Ten of eleven active targets were cited in all five baseline completions; line 58 was the only substantial citation-recall opportunity.
3. The remaining metric is citation share and position, not merely whether the target appears. Duplicating already visible evidence does not consistently displace competing sources.
4. Line 59 alone moved `-23.8` absolute points even though every completion in all three conditions cited the target. This is exposure allocation and sampling variation, not a grounding failure.
5. The primary held-out estimate remains `+0.8%` on active rows with a wide interval. Removing a bad row after seeing results cannot turn v11 into a positive claim.

## Decision

Do not scale the v11 full-source expansion. Reuse this now-development set for one mechanism-only v12 replay that replaces the target with the selected exact evidence extract, rather than duplicating evidence above the full source. Reuse all v11 reference answers and make only eleven new answer calls. The predeclared launch gate for a fresh held-out follow-up is: extract-only exceeds baseline by at least 10% wordpos, exceeds v11 expansion by at least 5%, is positive on at least two of three official metrics in both comparisons, and has no request error or terminal length finish.
