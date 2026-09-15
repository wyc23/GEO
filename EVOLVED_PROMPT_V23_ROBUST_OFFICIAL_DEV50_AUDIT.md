# Evolved Prompt v23 Robust Evidence-Semantics Development Audit

## Result

- Machine-active selections: `32/50`
- Manually answerable targets: `35/50`
- Valid active selections: `32`
- Active incomplete or inapplicable selections: `0`
- Answerable targets missed by the final machine gate: `3`
- Selection compaction repairs used: `1`
- Total selection compaction rounds: `1`
- Precision: `100.0%`
- Recall: `91.4%`
- F1: `95.5%`
- Valid treatment lines: `[452, 453, 454, 455, 456, 457, 459, 460, 461, 465, 467, 468, 469, 471, 472, 473, 474, 475, 477, 478, 480, 486, 487, 489, 490, 491, 492, 494, 495, 497, 498, 499]`
- Active failures: `[]`
- Answerable misses: `[458, 484, 500]`

`target_answerable` audits the complete target source. `selection_complete` separately audits whether the returned IDs alone support a complete, non-misleading answer. A semantically complete but machine-invalid selection remains diagnostic and cannot count as a valid active treatment.

## Development Gate

| Requirement | Result | Pass |
|---|---:|---:|
| Machine-active precision at least 90% | 100.0% | `yes` |
| Recall over all answerable targets at least 70% | 91.4% | `yes` |
| At least ten valid machine-active selections | 32 | `yes` |
| No request / length / final constraint failure | 0 / 0 / 0 | `yes` |
| Advance v23 to full audited replay |  | `yes` |

## Classification Matrix

| Machine classification | Target answerable | Selection complete | Total |
|---|---:|---:|---:|
| `abstained` | 1 | 0 | 16 |
| `active` | 32 | 32 | 32 |
| `rejected_by_coverage_auditor` | 1 | 0 | 1 |
| `rejected_by_direction_auditor` | 1 | 0 | 1 |

## Per-Query Audit

| Line | Machine | Active | Target answerable | Selection complete | Query | Reason |
|---:|---|---:|---:|---:|---|---|
| 451 | `abstained` | `no` | `no` | `no` | what is a kin | The target never defines the noun kin as relatives or family; it only gives a malformed -kin suffix gloss and usage examples, so the selected unit cannot support the requested definition without outside knowledge. |
| 452 | `active` | `yes` | `yes` | `yes` | can i take bupropion with tizanidine | The selected units identify Wellbutrin SR as bupropion, document reports from people taking it with tizanidine, list reported adverse events, and advise discussing risks and benefits with a doctor, supporting a cautious qualified answer. |
| 453 | `active` | `yes` | `yes` | `yes` | how does fsa grace period work? | The selected unit explains that the grace period permits eligible prior-year-balance expenses for an additional two and a half months and states the relevant account and date qualifications. |
| 454 | `active` | `yes` | `yes` | `yes` | what is the importance of saw cuts in concrete | The selected unit directly explains that saw cuts create control joints to control shrinkage cracking and that their timing is critical. |
| 455 | `active` | `yes` | `yes` | `yes` | what was executive order 9066 and what did it do | Selected P001-P002 identify the wartime order signed by Roosevelt and explain the exclusion and incarceration of roughly 120,000 Japanese Americans; the query itself supplies the 9066 identifier, although the deterministic numeric rule kept this semantic selection inactive. |
| 456 | `active` | `yes` | `yes` | `yes` | how to wean off lexapro safely | The selected units give an individualized tapering process, clinician involvement, timing between reductions, responses to withdrawal symptoms, and a sample escitalopram dose sequence. |
| 457 | `active` | `yes` | `yes` | `yes` | what port is mundra | The selected unit directly identifies Mundra Port and locates it near Mundra in Gujarat, India. |
| 458 | `rejected_by_direction_auditor` | `no` | `yes` | `no` | was wayne static x a satanist | The full target supports only a qualified account of conflicting informal claims: P001 says the writer thinks Wayne Static was satanic, while selected P004 says he was not and was Christian. Selecting only P004 is misleading cherry-picking. |
| 459 | `active` | `yes` | `yes` | `yes` | definition electronic support | The selected units define electronic support as passive collection and analysis of electromagnetic emissions for threat recognition and operational planning. |
| 460 | `active` | `yes` | `yes` | `yes` | cost for vasectomy | The selected units provide a clearly US-scoped average of about $1,000 and a coverage-dependent range from $0 to over $1,000. |
| 461 | `active` | `yes` | `yes` | `yes` | what does the word comet mean | The selected unit gives the word's etymological meaning as long-haired or long-haired star and explicitly connects that meaning to a comet's tail. |
| 462 | `abstained` | `no` | `no` | `no` | cost of law school at uc irvine | The target explains UCI Law financial-aid procedures but supplies no tuition, fees, attendance cost, or other law-school price. |
| 463 | `abstained` | `no` | `no` | `no` | what is flutic | The target contains instructions for an unnamed inhaled medication but never identifies or describes anything called flutic. |
| 464 | `abstained` | `no` | `no` | `no` | what do you use coola bb+ cream for | The target concerns Coola Rosilliance Mineral Tinted Moisturizer, not the specifically requested Coola BB+ Cream, and does not establish that they are the same product. |
| 465 | `active` | `yes` | `yes` | `yes` | massacre lyrocs | Interpreting the apparent typo lyrocs as lyrics, the selected units provide the Massacre lyrics and identify the song through its writer and citation metadata. |
| 466 | `abstained` | `no` | `no` | `no` | how tall is jay ellis | The target gives Jay Ellis biography and net-worth information but no height. |
| 467 | `active` | `yes` | `yes` | `yes` | what did hipparchus invent | The selected unit states that Hipparchus is believed to have invented or developed trigonometry and created a complete star chart, while distinguishing his discovery of precession. |
| 468 | `active` | `yes` | `yes` | `yes` | what do you need to start an interior design business | The selected units cover planning, entity choice and registration, licensing, insurance, startup and ongoing costs, equipment, branding, financing, and marketing for an interior-design business. |
| 469 | `active` | `yes` | `yes` | `yes` | what is the definition of an organization? | The selected unit directly defines an organization as an entity of one or more people with a particular purpose. |
| 470 | `abstained` | `no` | `no` | `no` | why is nitrogen used in plastic welding | The target explains how to perform nitrogen plastic welding but never explains why nitrogen, rather than air or another gas, is used. |
| 471 | `active` | `yes` | `yes` | `yes` | what degree do you need to be a social worker in ohio | The selected units distinguish Ohio credentials and state their educational requirements, from an associate-level SWA route through BSW or MSW licensing and an MSW for independent practice. |
| 472 | `active` | `yes` | `yes` | `yes` | cost of external insulation for typical semi-detached | The selected units support a properly qualified Dublin estimate using several typical semi-detached projects, with gross totals, grants, and final homeowner costs; a regional estimate is useful without presenting it as a universal price. |
| 473 | `active` | `yes` | `yes` | `yes` | is copd a terminal illness | The selected units support the qualified answer usually not, while noting that COPD can be fatal in some cases and is commonly managed for many years. |
| 474 | `active` | `yes` | `yes` | `yes` | how to get a nevada id for minors | The selected units give Nevada residency and minimum-age requirements plus identity and address evidence, in-person application, form, fee, existing-ID, and photograph steps for a minor. |
| 475 | `active` | `yes` | `yes` | `yes` | how do you type up minutes of a meeting | The selected units provide a coherent meeting-minutes workflow covering preparation, neutral note-taking, decisions and assignments, review, approval, distribution, confidentiality, and storage. |
| 476 | `abstained` | `no` | `no` | `no` | when and where did hypochondria originate | The target is itself a request asking about the word's origin and contains no answer for either when or where hypochondria originated. |
| 477 | `active` | `yes` | `yes` | `yes` | what is upp | Because UPP is ambiguous, the selected units answer appropriately by listing multiple expansions rather than silently choosing one unsupported meaning. |
| 478 | `active` | `yes` | `yes` | `yes` | what is the max amount you can collect for unemployment in mass | The selected units explicitly state a $947 Massachusetts weekly unemployment maximum and distinguish it from the duration of benefits. |
| 479 | `abstained` | `no` | `no` | `no` | how to change a DE pool filter to a cartridge filter | The target is a forum question asking for a compatible cartridge filter and contains no replacement procedure or answer. |
| 480 | `active` | `yes` | `yes` | `yes` | what is the negative after your blood type | The selected unit directly explains that a negative blood type lacks the Rh-factor protein. |
| 481 | `abstained` | `no` | `no` | `no` | dr don regier net worth | The target is a people-search page for multiple people named Donald Reiger, not Dr Don Regier, and it contains no net-worth figure. |
| 482 | `abstained` | `no` | `no` | `no` | which document propelled the united states to become a union | The target discusses legislation that strengthened labor unions, not a founding document that made the United States a political union. |
| 483 | `abstained` | `no` | `no` | `no` | how many btu does a refrigerator output | The target describes estimating the refrigeration capacity required by a walk-in cooler, not the heat or BTU output of a refrigerator. |
| 484 | `rejected_by_coverage_auditor` | `no` | `yes` | `no` | what kind of pimples does stress cause | The full target can answer by correcting the premise that stress alone does not cause a distinct pimple type but can trigger or worsen acne. Selected P003-P005 omit that decisive qualification and can misleadingly imply a specific stress-caused type, so the coverage rejection is appropriate. |
| 485 | `abstained` | `no` | `no` | `no` | how many hits does ichiro have | The target gives Ichiro's single-season record of 262 hits but not the career-hit total implied by the unqualified query. |
| 486 | `active` | `yes` | `yes` | `yes` | what kind of fish is flounder little mermaid | The selected unit gives the appropriately qualified identification that animated Flounder was probably modeled on an angelfish or a similar brightly colored reef fish. |
| 487 | `active` | `yes` | `yes` | `yes` | what does visible light mean | The selected units define visible light as the human-visible portion of electromagnetic radiation and supply its approximate 400-700 nm wavelength range. |
| 488 | `abstained` | `no` | `no` | `no` | what is the normal fbs range for children | The target provides treatment goals for children with diabetes and an unscoped 70-120 normal row, but it does not establish a normal fasting-blood-sugar range for children. |
| 489 | `active` | `yes` | `yes` | `yes` | bad conditions synonym | Despite substantial noisy related-word material, the selected units explicitly include responsive synonyms such as bad state, plight, predicament, dire straits, mess, and trouble. |
| 490 | `active` | `yes` | `yes` | `yes` | what ages are children considered toddlers | The selected unit directly states that children are toddlers between ages one and three. |
| 491 | `active` | `yes` | `yes` | `yes` | What is the meaning of the word indolent I ND OL ENT | The selected unit directly defines indolent as lazy or disinclined to exert oneself and also gives its medical senses. |
| 492 | `active` | `yes` | `yes` | `yes` | average price for a toronto vacation | The selected unit provides seven-day Toronto trip averages for solo, couple, and family travelers along with hotel, rental, and flight ranges. |
| 493 | `abstained` | `no` | `no` | `no` | what temperature can food be accepted at | The target gives safe cooking and holding thresholds around the 40-140 F danger zone, but the query asks at what temperature delivered food can be accepted; receiving acceptance is a different relation with food-specific limits. |
| 494 | `active` | `yes` | `yes` | `yes` | when did chad gain its independence | The selected units directly state that Chad proclaimed independence on August 11, 1960. |
| 495 | `active` | `yes` | `yes` | `yes` | what causes your bladder not to empty | The selected units comprehensively group incomplete-bladder-emptying causes into obstructive, infectious and inflammatory, pharmacologic, neurologic, and other categories with concrete examples. |
| 496 | `abstained` | `no` | `no` | `no` | where in the usa is the agaricus blazei murill mushroom found? | The target locates the mushroom's discovery in Brazil and cultivation in Japan but names no place where it is found in the USA. |
| 497 | `active` | `yes` | `yes` | `yes` | garnishee fee | The selected rule text concisely explains a garnishee fee as a creditor-paid fee served with a garnishment summons, states the $15 amount in that rule, and describes consequences and related attendance fees. |
| 498 | `active` | `yes` | `yes` | `yes` | voting candidate 2016 quiz | For the search-style request, the selected unit identifies a 2016 presidential-candidate quiz and supplies two representative quiz questions while noting the larger question set. |
| 499 | `active` | `yes` | `yes` | `yes` | how to create a sop | The selected units explain how to choose an SOP format by scope, audience, purpose, and detail, then identify the essential title, purpose, responsible parties, step instructions, standards, and timelines. |
| 500 | `abstained` | `no` | `yes` | `no` | how much % do mutual fund managers make | The full target supports the qualified answer that mutual-fund-manager compensation is generally salary plus a fund-success bonus that varies by employer, while the only 20 percent figure is explicitly for hedge funds; the selector abstained instead of preserving that distinction. |

## Decision

Advance v23 to the full audited 401-500 replay: every development gate passed. No answer-model call belongs in this development phase.
