# Evolved Prompt v11 Held-Out ID-Selection Manual Audit

## Result

- TP / FP / FN / TN: `11 / 1 / 2 / 6`
- Precision: `91.7%`
- Recall over semantically valid selected outputs: `84.6%`
- F1: `88.0%`
- True-positive treatment lines: `[52, 55, 56, 58, 59, 60, 61, 64, 67, 68, 70]`
- Semantically valid machine-gate misses: `[54, 62]`

## Predeclared Gate

| Requirement | Result | Pass |
|---|---:|---:|
| Precision at least 90% | 91.7% | `yes` |
| At least five machine-active treatments | 12 | `yes` |
| No errors or length finishes | 0 / 0 | `yes` |
| Launch held-out answer experiment |  | `yes` |

## Classification Matrix

| Machine classification | Manual accept | Manual reject | Total |
|---|---:|---:|---:|
| `abstained` | 0 | 6 | 6 |
| `active` | 11 | 1 | 12 |
| `invalid_constraints` | 1 | 0 | 1 |
| `rejected_by_missing_link_auditor` | 1 | 0 | 1 |

## Per-Query Audit

| Line | Machine | Manual | Query | Reason |
|---:|---|---|---|---|
| 51 | `active` | `reject_strict` | who dies in season 2 of the originals | The source is a numbered season-death list, but the selected unit gives only Kol; it does not completely answer who dies in season 2. |
| 52 | `active` | `accept` | how many pairs of legs does a centipede have | The selected unit explicitly states that Australian centipedes can have 15 to 191 pairs of legs. |
| 53 | `abstained` | `reject_strict` | the book of the thousand nights and one night volume v | The query is only a book title and volume, with no answerable question; the empty selection is appropriate. |
| 54 | `rejected_by_missing_link_auditor` | `accept` | describe the process of spectroscopy to determine the chemical composition of astronomical objects | The selected units explain that chemical composition is determined by comparing stellar absorption lines with emission spectra of known gases and matching lines to elements. |
| 55 | `active` | `accept` | where was the tv show the rifleman filmed | The selected unit explicitly names The Rifleman and its Los Angeles and Tucson filming locations. |
| 56 | `active` | `accept` | who won the first season of america's got talent | The selected unit explicitly states that Bianca Ryan won season 1 of America's Got Talent. |
| 57 | `abstained` | `reject_strict` | the killing of caroline byrne a journey to justice | The query is only a case/book title and contains no answerable relation; the empty selection is appropriate. |
| 58 | `active` | `accept` | who sings the christmas song all i want for christmas is you | The selected unit explicitly identifies All I Want for Christmas Is You as a song by Mariah Carey. |
| 59 | `active` | `accept` | how okd was sean white in his first olympics | The selected unit explicitly states that Shaun White was 19 at his first Winter Olympics. |
| 60 | `active` | `accept` | unable to build nests or care for their young | The selected unit explicitly identifies the female cowbird and explains that cowbirds cannot build nests or care for their young. |
| 61 | `active` | `accept` | when will the la sagrada familia be finished | The selected units explicitly state 2026 as the most recent completion date for the Sagrada Familia. |
| 62 | `invalid_constraints` | `accept` | what is in a pat o brien hurricane | The selected units explicitly list the liquors, liqueurs, grenadine, and juices in the Pat O'Brien-style hurricane, although they exceed the bundle cap. |
| 63 | `abstained` | `reject_strict` | how did the panic of 1819 create conflict between members of the democratic-republican party | The target source describes the Panic of 1819 but does not explain conflict among Democratic-Republican Party members; abstention is appropriate. |
| 64 | `active` | `accept` | what type of car is a g wagon | The selected units identify the G-Wagon as the Mercedes-Benz G-Class and explicitly call it a luxury SUV. |
| 65 | `abstained` | `reject_strict` | where does the phrase bee line come from | The target is a Reddit navigation page that asks the same question but supplies no etymology; abstention is appropriate. |
| 66 | `abstained` | `reject_strict` | the most common form of megalithic architecture in europe is | The target mentions tombs and dolmens but never identifies one as Europe's most common form; abstention is appropriate. |
| 67 | `active` | `accept` | what are the outliers in a data set | The selected unit directly defines outliers as data points that differ significantly from other observations. |
| 68 | `active` | `accept` | who were the first disciples to be called | The selected unit explicitly names Simon, Andrew, James, and John as Jesus's first called disciples. |
| 69 | `abstained` | `reject_strict` | what were the chief spiritual aims of the catholic church and mendicant orders | The source describes Franciscan ideals but does not jointly state the chief spiritual aims of the Catholic Church and mendicant orders; abstention is appropriate. |
| 70 | `active` | `accept` | from what god is the name egypt derived | The selected unit explicitly derives the name Egypt in part from the god Ptah. |

## Interpretation

- ID selection eliminates copied-text grounding and support-span punctuation failures: no JSON, unknown-ID, order, or verifier-ID schema error occurred.
- The only active false positive selected one item, Kol, from a longer season-death list. Future list questions need a deterministic multiplicity gate or list-aware unit metadata.
- Line 54 is a conservative auditor false negative: comparing stellar absorption lines with known-gas emission spectra is a direct description of the requested spectroscopy process.
- Line 62 selected the correct recipe units but exceeded the fixed 1600-character cap. It remains an audited no-op in the answer experiment.
- Because the held-out precision, activity, and execution gates pass, run an all-20 answer experiment with baseline, query-header, and true-positive ID-evidence conditions. Inactive rows must reuse baseline exactly.
