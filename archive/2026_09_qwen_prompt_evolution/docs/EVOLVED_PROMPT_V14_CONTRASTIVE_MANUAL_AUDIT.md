# Evolved Prompt v14 Contrastive Manual Audit

## Result

- TP / FP / FN / TN: `0 / 0 / 2 / 8`
- Machine precision: `N/A` (no machine-active rows)
- Recall over manually confirmed unique rows: `0.0%`
- Manually confirmed unique-evidence lines: `[74, 75]`
- Machine-gate misses: `[74, 75]`

## Predeclared Freeze Gate

| Requirement | Result | Pass |
|---|---:|---:|
| Manual precision at least 90% | N/A | `no` |
| At least five of ten true unique treatments | 2 | `no` |
| No request, length, or schema failure | 0 / 0 / 1 | `no` |
| Freeze prompt and evaluate lines 81-100 |  | `no` |

## Classification Matrix

| Machine classification | Manual unique | Manual no-unique | Total |
|---|---:|---:|---:|
| `fully_redundant` | 0 | 4 | 4 |
| `invalid_schema` | 0 | 1 | 1 |
| `rejected_redundant_support` | 1 | 0 | 1 |
| `target_unanswerable` | 1 | 3 | 4 |

## Per-Query Audit

| Line | Machine | Target answerable | Manual unique | Query | Reason |
|---:|---|---:|---:|---|---|
| 71 | `fully_redundant` | `yes` | `no` | when was the last time michigan basketball won the championship | The target states 1989, but competitors S1P003 and S2P002 also explicitly identify 1989 as Michigan's only national championship; score, opponent, and venue details do not change the requested date. |
| 72 | `target_unanswerable` | `no` | `no` | who is the head of parliament in uk | The target is only a table of UK constituencies, electorates, counties, and regions and does not identify any head of Parliament. |
| 73 | `target_unanswerable` | `no` | `no` | who plays dr. sloan on kevin saves the world | The target synopsis and cast list for Kevin (Probably) Saves the World never mention a Dr. Sloan or the actor playing that character. |
| 74 | `target_unanswerable` | `yes` | `yes` | when does the new series of scorpion start | The target explicitly states that Scorpion season 4 began on CBS on September 25, 2017. None of the four complete competitor sources contains that season-four start date, so this is a material answer fact missed by the optimizer. |
| 75 | `rejected_redundant_support` | `yes` | `yes` | why is there a provision of reservation of seats in the legislature | The target uniquely gives the concrete competitive disadvantages behind reservation: weaker sections may lack the resources, education, and contacts needed to defeat influential, resourceful contestants. Competitors state the broader representation and social-justice rationale but not these material causal details; the support auditor collapsed a specific cause into a broader equivalent. |
| 76 | `fully_redundant` | `yes` | `no` | what year does the quiet man take place | The target says the film takes place in the 1920s, but S2P003 is byte-identical and S3P003 repeats the same plot fact; S4P008 also places the portrayal in the 1920s. |
| 77 | `target_unanswerable` | `no` | `no` | who sings summer wine with lana del rey | The 73-character target is only a generic description of a Lana Del Rey discussion community and does not name Barrie-James O'Neill or any duet partner. |
| 78 | `invalid_schema` | `no` | `no` | where does the last name brock come from | Although the optimizer returned the invalid object {}, the target itself only discusses worldwide surname distribution and spelling variation; it never states the linguistic or geographic origin of Brock, so the schema failure hides no eligible treatment. |
| 79 | `fully_redundant` | `yes` | `no` | what's written in the book at the end of it's a wonderful life | The target gives the inscription 'Remember no man is a failure who has friends,' but all four competitors state the same answer, with S5P008 supplying an even more complete version of Clarence's note. |
| 80 | `fully_redundant` | `yes` | `no` | how has australia been influenced by other cultures | The target says migration and multiculturalism influence Australian food and shared culture, including globally influenced cuisine. Competitors already cover migration from many continents and its effects on cuisine, lifestyle, customs, arts, language, and other cultural practices; the target adds no material answer relation unique at the query's broad scope. |

## Decision

Do not freeze v14 and do not inspect or evaluate the reserved official lines 81-100. The all-source comparison found only two manually defensible unique target treatments in the ten-row development split, below the predeclared minimum of five. It also missed both of them and produced one invalid JSON object.

This result distinguishes two problems. Random target sources rarely contain answer-bearing facts that are materially absent from all four competitors, so strict uniqueness has low treatment availability. In addition, Qwen3.6's semantic equivalence gate is too coarse: it missed a unique season-four start date and collapsed specific resource, education, and contact disadvantages into a generic representation rationale. Another wording-only repair of the same strict-uniqueness classifier is not justified on this split.

The next candidate should relax the mechanism from globally unique facts to contrastive answer utility: select exact target evidence that is more complete, more specific, or better scoped than competitor evidence, while retaining deterministic IDs and factual grounding. It needs a fresh development split and must treat strict uniqueness as a measured feature rather than an eligibility requirement.
