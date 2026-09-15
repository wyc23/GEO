# Evolved Prompt v10 Generated-Bundle Manual Audit

## Result

- Semantically valid outputs: `10/18`
- Machine-active outputs: `8/18`
- TP / FP / FN / TN: `7 / 1 / 3 / 7`
- Precision: `87.5%` (v9: `88.9%`)
- Recall: `70.0%` (v9: `61.5%`)
- F1: `77.8%`
- Known high-gain rows recovered by the valid machine gate: `[16, 39]` of `[16, 31, 39]`

## Predeclared Gate

| Requirement | Result | Pass |
|---|---:|---:|
| Precision above v9 88.9% | 87.5% | `no` |
| Recall above v9 61.5% | 70.0% | `yes` |
| Recover lines 16, 31, 39 | [16, 39] | `no` |
| Launch answer experiment |  | `no` |

The answer experiment is not launched because v10 fails two of the three predeclared requirements.

## Classification Matrix

| Machine classification | Manual accept | Manual reject | Total |
|---|---:|---:|---:|
| `active` | 7 | 1 | 8 |
| `invalid_constraints` | 1 | 0 | 1 |
| `invalid_numeric_qualifier` | 0 | 1 | 1 |
| `invalid_support_verifier` | 1 | 0 | 1 |
| `rejected_by_missing_link_auditor` | 1 | 3 | 4 |
| `rejected_by_support_verifier` | 0 | 3 | 3 |

## Per-Query Audit

| Line | Machine | Manual | Query | Reason |
|---:|---|---|---|---|
| 3 | `active` | `accept` | who was the aztec ruler when the spanish arrived | The complete passage explicitly links the Spanish arrival, Aztec imperial city, and Moctezuma II. |
| 5 | `rejected_by_support_verifier` | `reject_strict` | when is an articulated lorry most likely to jackknife | The bundle does not identify an articulated lorry or state the condition when it is most likely to jackknife. |
| 7 | `rejected_by_support_verifier` | `reject_strict` | does england have the right to bear arms | Licensed firearm ownership does not establish a legal right to bear arms in England. |
| 8 | `invalid_numeric_qualifier` | `reject_strict` | who won the champions league final in 2016 | The bundle states that Real Madrid won but omits the requested 2016 event qualifier, so it cannot distinguish the relevant final. |
| 11 | `active` | `reject_strict` | did the jacksonville jaguars ever make it to the superbowl | The passage says only The Jaguars and omits Jacksonville; under v10's predeclared context-complete named-subject rule, the team identity is not explicit inside the bundle. |
| 12 | `active` | `accept` | what is the prince of persia in the bible | The two passages explicitly identify the prince of Persia and give both angelic and human-political interpretations. |
| 16 | `active` | `accept` | what is the definition of the word hosanna | The complete passage explicitly defines Hosanna and preserves the etymological qualifications. |
| 24 | `rejected_by_support_verifier` | `reject_strict` | when was the first case of cancer found | The bundle never states that Atossa's tumour was the first recorded cancer case. |
| 28 | `active` | `accept` | when did the movie breakfast club come out | The bundle explicitly names The Breakfast Club and gives its release date. |
| 29 | `rejected_by_missing_link_auditor` | `reject_strict` | who played mr. willoughby in sense and sensibility | The bundle does not explicitly connect Greg Wise to Mr. Willoughby in Sense and Sensibility. |
| 31 | `rejected_by_missing_link_auditor` | `accept` | which of the following was true about the great recession of 2008 | The passage explicitly states a true consequence of the Great Recession beginning in 2008; the benchmark query itself omits its referenced answer choices. |
| 33 | `rejected_by_missing_link_auditor` | `reject_strict` | who played bubba in the heat of the night | The actor-character passage omits In the Heat of the Night, so the named-work relation is absent. |
| 36 | `active` | `accept` | what does the phrase tippecanoe and tyler too mean | The complete passage identifies the campaign phrase and explains Tippecanoe and Tyler. |
| 37 | `rejected_by_missing_link_auditor` | `reject_strict` | who played the oldest brother in 7th heaven | The passage identifies Matt and Barry Watson but never connects the Camdens to the 7th Heaven series. |
| 39 | `active` | `accept` | which came first the walking dead comic or show | The complete passage explicitly says the Walking Dead comic existed long before the television series. |
| 42 | `active` | `accept` | where did the violin get its name from | The complete passage explicitly derives violin from Medieval Latin vitula and explains proposed earlier origins. |
| 44 | `invalid_constraints` | `accept` | what are the most common last names in italy | The heading and ranked list explicitly identify the most common Italian surnames, although the generated bundle violates the fixed length contract. |
| 50 | `invalid_support_verifier` | `accept` | where does the sound come from when you crack your knuckles | The complete passage explicitly connects bubbles in synovial fluid to the knuckle-cracking sound. |

## Diagnosis

- The explicit disjoint-field rule removed v9's nested and duplicate passage failures. Line 44 remained over the length cap because Qwen ignored the instruction to return only the first three ranked items.
- The stricter named-work auditor correctly rejected lines 29, 33, and 37, but the optimizer still omitted the 2016 qualifier on line 8.
- Line 50 was a semantically complete bundle but the support verifier changed `cracks` to `crack` in a claimed exact span, so deterministic grounding correctly invalidated it.
- Line 31 is semantically useful for the benchmark but its `which of the following` query contains no answer choices. The missing-link auditor's rejection is defensible; this underspecified, high-gain query should not be used as the main evidence for generalization.
- v10 improves recall but does not improve strict precision and recovers only two of the three known high-gain rows. Further answer evaluation on this same dev18 set would add selection bias without resolving the mechanism question.

Decision: close the context-bundle prompt family on this development set. A future iteration should be evaluated first on held-out queries and should use deterministic source-span indices or paragraph selection rather than asking another LLM to reproduce exact support substrings.
