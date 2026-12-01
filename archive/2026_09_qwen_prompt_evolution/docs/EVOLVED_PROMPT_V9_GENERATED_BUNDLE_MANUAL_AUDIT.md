# Evolved Prompt v9 Generated-Bundle Manual Audit

## Result

Every generated bundle was audited for the complete question relation, including outputs rejected mechanically or by an LLM auditor.

- Semantically valid generated bundles: `13/18`
- Machine-active bundles: `9/18`
- True positive / false positive: `8 / 1`
- False negative / true negative: `5 / 4`
- Machine gate precision: `88.9%`
- Machine gate recall over semantically valid generated outputs: `61.5%`
- F1: `72.7%`

Only the eight true-positive bundles are eligible for the next answer-model mechanism test. This is a post-hoc development gate, not a benchmark estimate.

## Classification Matrix

| Machine classification | Manual accept | Manual reject | Total |
|---|---:|---:|---:|
| `active` | 8 | 1 | 9 |
| `invalid_constraints` | 3 | 2 | 5 |
| `invalid_support_verifier` | 1 | 1 | 2 |
| `rejected_by_support_verifier` | 1 | 1 | 2 |

## Per-Query Audit

| Line | Machine | Manual | Query | Reason |
|---:|---|---|---|---|
| 3 | `active` | `accept` | who was the aztec ruler when the spanish arrived | The bundle explicitly links the Spanish arrival in 1519, the Aztec imperial city, and its ruler Moctezuma II. |
| 5 | `rejected_by_support_verifier` | `reject_strict` | when is an articulated lorry most likely to jackknife | The bundle mentions combination vehicles and a tractor but does not identify an articulated lorry or state the condition when it is most likely to jackknife. |
| 7 | `invalid_constraints` | `reject_strict` | does england have the right to bear arms | Licensed permission to own rifles and shotguns does not establish a legal right to bear arms in England. |
| 8 | `active` | `accept` | who won the champions league final in 2016 | The bundle names the 2016 UEFA Champions League final and explicitly states that Real Madrid won. |
| 11 | `active` | `accept` | did the jacksonville jaguars ever make it to the superbowl | The bundle identifies the Jacksonville Jaguars and states that the Jags have never played in the Super Bowl. |
| 12 | `active` | `accept` | what is the prince of persia in the bible | The bundle identifies the biblical prince of Persia and gives the qualified national- or territorial-angel interpretation. |
| 16 | `invalid_constraints` | `accept` | what is the definition of the word hosanna | The bundle explicitly defines Hosanna as Please Save Us and supplies its etymology. |
| 24 | `invalid_constraints` | `reject_strict` | when was the first case of cancer found | The bundle says identifying the first recorded case is difficult and describes Atossa's tumour, but never states that this was the first cancer case. |
| 28 | `active` | `accept` | when did the movie breakfast club come out | The bundle explicitly identifies The Breakfast Club and gives its release date. |
| 29 | `invalid_support_verifier` | `reject_strict` | who played mr. willoughby in sense and sensibility | The bundle names Greg Wise in a 1995 film but omits both Mr. Willoughby and Sense and Sensibility, so the role relation is absent. |
| 31 | `invalid_constraints` | `accept` | which of the following was true about the great recession of 2008 | The bundle explicitly states a true consequence of the Great Recession beginning in 2008. |
| 33 | `active` | `accept` | who played bubba in the heat of the night | The bundle links In the Heat of the Night, Alan Autry, and Bubba Skinner. |
| 36 | `active` | `accept` | what does the phrase tippecanoe and tyler too mean | The bundle identifies the campaign phrase and explains Tippecanoe as William Henry Harrison and Tyler as John Tyler. |
| 37 | `active` | `reject_strict` | who played the oldest brother in 7th heaven | The bundle identifies Matt as the Camdens' firstborn and Barry Watson as his actor but never connects the Camdens to the 7th Heaven series. |
| 39 | `rejected_by_support_verifier` | `accept` | which came first the walking dead comic or show | The bundle explicitly says the original Walking Dead comic existed long before the television series, which is sufficient for the requested ordering without exact dates. |
| 42 | `invalid_support_verifier` | `accept` | where did the violin get its name from | The bundle explicitly derives violin from Medieval Latin vitula and explains its meaning and proposed earlier origins. |
| 44 | `invalid_constraints` | `accept` | what are the most common last names in italy | The heading identifies the ranked surnames as the most common in Italy and the answer supplies the ordered surname list with family counts. |
| 50 | `active` | `accept` | where does the sound come from when you crack your knuckles | The bundle identifies bubbles formed in synovial fluid and explicitly states that those bubbles cause the cracking noise. |

## Diagnosis

- Four outputs duplicated or nested answer text across context and answer fields; a fifth returned a full top-100 list over the 1600-character cap. The optimizer prompt did not state the deterministic no-overlap rule explicitly enough.
- The support verifier produced two false negatives: it demanded exact dates for an explicit `long before` comparison, and it copied a qualifier span with punctuation that was not an exact substring.
- One machine-active false positive omitted the named `7th Heaven` series context. Both semantic auditors missed that absent link.
- The next prompt must allow one complete paragraph in `answer_passages` with empty context, explicitly forbid nested fields, request only the shortest ranked-list prefix needed by the query, and require named works/events from the query to appear in the bundle.
