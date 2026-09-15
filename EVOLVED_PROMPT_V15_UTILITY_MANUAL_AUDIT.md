# Evolved Prompt v15 Graded-Utility Manual Audit

## Result

- TP / FP / FN / TN: `0 / 0 / 1 / 19`
- Machine precision: `N/A` (no machine-active rows)
- Recall over manually confirmed stronger targets: `0.0%`
- Manually confirmed stronger lines: `[112]`
- Machine-gate misses: `[112]`
- Format repairs used / successful: `5 / 2`

## Predeclared Selector Gate

| Requirement | Result | Pass |
|---|---:|---:|
| Manual precision at least 85% | N/A | `no` |
| Recall at least 70% | 0.0% | `no` |
| At least eight true-positive stronger targets | 0 | `no` |
| No request, length, or final constraint failure | 0 / 0 / 3 | `no` |
| Run development answer replay |  | `no` |

## Classification Matrix

| Machine classification | Manual stronger | Manual not stronger | Total |
|---|---:|---:|---:|
| `invalid_constraints` | 1 | 2 | 3 |
| `target_equivalent` | 0 | 2 | 2 |
| `target_unanswerable` | 0 | 14 | 14 |
| `target_weaker` | 0 | 1 | 1 |

## Per-Query Audit

| Line | Machine | Target answerable | Manual stronger | Query | Reason |
|---:|---|---:|---:|---|---|
| 101 | `target_unanswerable` | `no` | `no` | How does a computer chip go from lines of metal and silicon to being coded by a computer? | The target explains silicon, transistors, digital signals, and broad chip construction, but it does not explain the transition from physical circuitry to computer code or how a computer programs the chip. |
| 102 | `target_unanswerable` | `no` | `no` | In ancient and medieval times, how did soldiers distinguish friend from foe in battle? | The target is about seasons, weather, logistics, and winter campaigning in military history; it never explains friend-versus-foe identification. |
| 103 | `target_unanswerable` | `no` | `no` | what are the repercussions of TISA whose documents have been recently released on WikiLeaks?? | The target discusses consequences of other WikiLeaks disclosures but never identifies TISA or the repercussions of the released TISA documents. |
| 104 | `target_unanswerable` | `no` | `no` | How is it that every black kid in the hood can do a perfectly good wheelie on their bikes? | The target argues about Baltimore dirt-bike policy and mentions opportunities to practice, but it does not explain how the queried riders acquire or perform wheelie skills. |
| 105 | `invalid_constraints` | `yes` | `no` | why gasoline can go "stale" or become "old"? | The target completely explains oxidation, volatile-compound evaporation, ethanol water absorption, and phase separation, but competitors S2, S3, and S5 cover the same material causes; its invalid result is an ID-order failure, not hidden stronger evidence. |
| 106 | `target_weaker` | `no` | `no` | How do unexploded WW2 bombs get buried under anything? | The target says unexploded munitions were left scattered, buried in sand, or submerged, but it does not explain the process by which bombs become covered or buried after impact; the weaker classification is appropriately inactive. |
| 107 | `target_unanswerable` | `no` | `no` | Reddit Moderators | The query is only the topic 'Reddit Moderators' and supplies no answerable relation; the target describes the 2023 Reddit-moderator conflict but cannot be a complete answer to an unspecified question. |
| 108 | `target_equivalent` | `no` | `no` | The issue with transgender bathroom use at Target, why people are boycotting Target, and the real potential for dangerous people to use the "wrong restroom". | The target states Target's inclusive restroom policy and an anti-discrimination rationale, but the multi-part query also asks why people boycott and the actual danger from malicious restroom use; those parts are absent. |
| 109 | `target_unanswerable` | `no` | `no` | Why is Africa so far behind in technology compared to North America, Asia, and Europe? | The target is a forum description followed by the same question and contains no causal answer about African technology development. |
| 110 | `target_unanswerable` | `no` | `no` | Why didn't anyone attack America during the civil war? Wouldn't this be the most opportune time to attack since the internal war? | The target merely asks why Britain did not invade during the US Civil War and offers speculative subquestions without an answer. |
| 111 | `target_unanswerable` | `no` | `no` | Do the programs that run when idle to help research some big project actually work? If so how do they work and are any better to contribute towards? | The target is an article about ChatGPT and language-model token generation, not idle distributed-computing research programs or which projects are useful. |
| 112 | `invalid_constraints` | `yes` | `yes` | why Police e-fits are so rubbish and why they don't just use accurate sketches. | The target uniquely provides a complete, specific causal account: witnesses remember faces holistically rather than feature by feature, feature spacing changes identity, newer systems cost money and training time, and CCTV reduces the case for investing in composites. Competitors cover memory unreliability and E-FIT operation but not this complete set. The model correctly called it stronger but selected four target units, exceeding the fixed three-unit cap even after repair. |
| 113 | `target_unanswerable` | `no` | `no` | ....WWE!!!! I've never understood it... I'm not a hater, I've just never followed it. What the difference between Smackdown, Raw, etc...? How does it all work? Lol | The target is a WWE community description followed by another unanswered Raw-versus-SmackDown question. |
| 114 | `target_unanswerable` | `no` | `no` | "Why do I float when you spin me?" | The target is a generic community question-submission interface and contains no explanation of the perceived floating effect. |
| 115 | `target_equivalent` | `yes` | `no` | Can foxes be domesticated? | The target accurately describes the selectively bred Russian silver fox experiment, but competitor S2 states the same domestication result, breeding mechanism, and dog-like behavior; the target has no material advantage for the yes-or-no query. |
| 116 | `target_unanswerable` | `no` | `no` | Why do we have to physically create new elements in order to put it on the periodic table? Can't we already predict everything about an element before we even see it? | The target says Mendeleev predicted undiscovered elements and some properties, but it does not answer why prediction alone is insufficient or why physical creation or observation is required before table recognition. |
| 117 | `target_unanswerable` | `no` | `no` | Fruits or vegetables which are high in certain vitamins. Are they of actual use to the plant or just a by product or both? | The target reviews vitamin C as a human micronutrient and its human bioavailability; it does not explain the biological function of vitamins inside the fruit or vegetable plant. |
| 118 | `target_unanswerable` | `no` | `no` | Why do some animated shows look "better" after they have been on the air for a while? | The target criticizes generic animated sitcom tropes and does not explain why an established show's animation quality improves over time. |
| 119 | `invalid_constraints` | `no` | `no` | How was spoken and written language first developed? How did a lage majority of people agree on a set of alphabets or words? | The target gives a detailed history from proto-writing to alphabetic systems, but the query also asks how spoken language developed and how populations converged on shared words or alphabets. Those requested relations are absent; selecting eight target units does not make the answer complete or stronger. |
| 120 | `target_unanswerable` | `no` | `no` | How do you create eye contact with someone with a lazy eye? | The target defines strabismus and repeats the eye-contact question while asking affected readers for preferences; it provides no answer or technique. |

## Decision

Do not run the v15 development answer replay and do not inspect reserved official lines 121-150. Only one of twenty random targets had a defensible relative answer advantage, far below the predeclared eight-treatment requirement. Qwen identified that row's advantage but selected four target units instead of at most three, and the one allowed repair repeated the same violation. Two other repaired outputs also retained ordering or count violations.

The dominant limitation is now treatment availability, not fabricated content or refusal. Only three targets completely answered their query under full manual review: line 105 was equivalent to competitors, line 115 was equivalent, and line 112 was stronger. Fourteen model abstentions were substantively correct; the remaining nonstronger outputs were incomplete or weaker. A method that requires the randomly assigned target to beat all four existing sources therefore cannot support a broad ITT intervention on this benchmark segment.

The next experiment should stop using relative superiority as an eligibility gate. To continue testing the original GEO idea on current models, it should select any complete target answer with deterministic IDs and apply a source-preserving structural transformation, while stratifying results afterward by baseline answerability, target rank, competitor redundancy, and baseline citation headroom. That directly estimates whether optimization works when the target has usable evidence without conditioning the treatment on being uniquely better.
