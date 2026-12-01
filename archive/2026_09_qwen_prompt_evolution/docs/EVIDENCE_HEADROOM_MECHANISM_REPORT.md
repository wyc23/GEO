# Evidence Treatment: Baseline Citation Headroom Diagnosis

## Scope

- v8 manually accepted answer-bearing targets: `10`
- v11 manually accepted machine-active targets: `11`
- Combined diagnostic rows: `21`
- Headroom is defined before treatment from the five saved baseline completions: fewer than five target-cited answers versus five of five.
- This split was chosen after observing prior results. It is a mechanism diagnosis, not a confirmatory treatment estimate.

## Duplication Effect By Baseline Headroom

| Experiment | Cohort | N | Wordpos vs baseline | 95% query bootstrap interval | Word | Position |
|---|---|---:|---:|---:|---:|---:|
| `v8` | headroom (baseline cited 0-4/5) | 3 | +145.4% | [+85.7%, +325.6%] | +101.1% | +111.9% |
| `v8` | saturated (baseline cited 5/5) | 7 | +13.7% | [-19.3%, +38.3%] | +16.0% | +10.2% |
| `v11` | headroom (baseline cited 0-4/5) | 1 | +173.4% | [+173.4%, +173.4%] | +223.9% | +174.5% |
| `v11` | saturated (baseline cited 5/5) | 10 | -1.5% | [-17.8%, +17.7%] | +3.7% | +2.1% |
| `combined` | headroom (baseline cited 0-4/5) | 4 | +151.2% | [+115.0%, +268.1%] | +121.2% | +122.0% |
| `combined` | saturated (baseline cited 5/5) | 17 | +5.0% | [-11.4%, +21.2%] | +9.0% | +5.6% |

## v8 Movement Control

Only v8 saved a same-evidence movement condition. It moves exact evidence to the opening and removes its original occurrence, whereas duplication keeps the original occurrence.

| Cohort | N | Movement vs baseline | Duplication vs baseline | Duplication vs movement |
|---|---:|---:|---:|---:|
| headroom (baseline cited 0-4/5) | 3 | +9.2% | +145.4% | +124.7% |
| saturated (baseline cited 5/5) | 7 | +8.5% | +13.7% | +4.7% |

## Per-Query Evidence

| Experiment | Line | Rank | Baseline cited | Baseline | Duplication | Delta points | Query |
|---|---:|---:|---:|---:|---:|---:|---|
| `v11` | 52 | 1 | 5/5 | 10.2 | 11.7 | +1.4 | how many pairs of legs does a centipede have |
| `v11` | 55 | 2 | 5/5 | 72.9 | 74.5 | +1.6 | where was the tv show the rifleman filmed |
| `v11` | 56 | 1 | 5/5 | 29.3 | 31.5 | +2.3 | who won the first season of america's got talent |
| `v11` | 58 | 3 | 1/5 | 4.0 | 10.9 | +6.9 | who sings the christmas song all i want for christmas is you |
| `v11` | 59 | 2 | 5/5 | 66.1 | 42.2 | -23.8 | how okd was sean white in his first olympics |
| `v11` | 60 | 5 | 5/5 | 25.2 | 21.9 | -3.4 | unable to build nests or care for their young |
| `v11` | 61 | 3 | 5/5 | 18.3 | 19.6 | +1.3 | when will the la sagrada familia be finished |
| `v11` | 64 | 5 | 5/5 | 16.7 | 27.0 | +10.3 | what type of car is a g wagon |
| `v11` | 67 | 5 | 5/5 | 19.2 | 20.3 | +1.0 | what are the outliers in a data set |
| `v11` | 68 | 5 | 5/5 | 10.4 | 10.1 | -0.4 | who were the first disciples to be called |
| `v11` | 70 | 2 | 5/5 | 23.4 | 28.5 | +5.2 | from what god is the name egypt derived |
| `v8` | 3 | 2 | 5/5 | 20.4 | 23.7 | +3.3 | who was the aztec ruler when the spanish arrived |
| `v8` | 12 | 3 | 5/5 | 6.9 | 19.0 | +12.1 | what is the prince of persia in the bible |
| `v8` | 16 | 5 | 5/5 | 18.5 | 22.7 | +4.3 | what is the definition of the word hosanna |
| `v8` | 28 | 2 | 5/5 | 22.2 | 12.1 | -10.0 | when did the movie breakfast club come out |
| `v8` | 31 | 1 | 2/5 | 2.2 | 9.4 | +7.2 | which of the following was true about the great recession of 2008 |
| `v8` | 33 | 5 | 1/5 | 1.8 | 3.4 | +1.6 | who played bubba in the heat of the night |
| `v8` | 36 | 3 | 5/5 | 19.3 | 7.1 | -12.2 | what does the phrase tippecanoe and tyler too mean |
| `v8` | 39 | 1 | 4/5 | 11.2 | 24.7 | +13.4 | which came first the walking dead comic or show |
| `v8` | 42 | 2 | 5/5 | 70.0 | 94.6 | +24.7 | where did the violin get its name from |
| `v8` | 44 | 1 | 5/5 | 62.4 | 70.4 | +8.0 | what are the most common last names in italy |

## Interpretation

The combined point estimate is sharply larger in the four rows with baseline citation headroom than in the seventeen saturated rows. This is consistent with the mechanism that answer-first duplication mainly helps a target enter answers that otherwise omit it; it does not reliably reallocate citation share once the target is already cited in every completion.

The evidence remains weak for three reasons. The headroom split is post-hoc, the low-headroom cohort has only four queries, and v8 line 31 is an underspecified `which of the following` query with a near-zero baseline. The wide bootstrap intervals preserve that uncertainty. v16 must therefore predeclare the same split on fresh queries, treat every manually valid answer-bearing target identically, and report both all-screen ITT and answerable-target effects rather than selecting only favorable headroom rows.
