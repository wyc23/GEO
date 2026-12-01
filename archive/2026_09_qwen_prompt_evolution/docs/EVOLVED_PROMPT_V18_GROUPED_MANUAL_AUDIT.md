# Evolved Prompt v18 Grouped-Contract Manual Audit

## Result

- Machine-active selections: `20/50`
- Manually answerable targets: `32/50`
- Valid active selections: `18`
- Active incomplete or inapplicable selections: `2`
- Answerable targets missed by the final machine gate: `14`
- Selection compaction repairs used: `3`
- Precision: `90.0%`
- Recall: `56.2%`
- F1: `69.2%`
- Valid treatment lines: `[251, 253, 255, 257, 260, 264, 269, 271, 275, 277, 278, 279, 283, 286, 287, 295, 296, 297]`
- Active failures: `[284, 288]`
- Answerable misses: `[252, 254, 256, 262, 268, 273, 276, 280, 282, 285, 292, 293, 294, 298]`

`target_answerable` audits the complete target source. `selection_complete` separately audits whether the returned IDs alone support a complete, non-misleading answer. A semantically complete but machine-invalid selection remains diagnostic and cannot count as a valid active treatment.

## Frozen Gate

| Requirement | Result | Pass |
|---|---:|---:|
| Machine-active precision at least 90% | 90.0% | `yes` |
| Recall over all answerable targets at least 70% | 56.2% | `no` |
| At least ten valid machine-active selections | 18 | `yes` |
| No request / length / final constraint failure | 0 / 0 / 0 | `yes` |
| Launch v18 answer experiment |  | `no` |

## Classification Matrix

| Machine classification | Target answerable | Selection complete | Total |
|---|---:|---:|---:|
| `abstained` | 1 | 0 | 15 |
| `abstained_topic` | 1 | 0 | 1 |
| `active` | 18 | 18 | 20 |
| `rejected_by_coverage_auditor` | 8 | 8 | 9 |
| `rejected_by_direction_auditor` | 4 | 2 | 5 |

## Per-Query Audit

| Line | Machine | Active | Target answerable | Selection complete | Query | Reason |
|---:|---|---:|---:|---:|---|---|
| 251 | `active` | `yes` | `yes` | `yes` | Should 'no-fault divorce' be recognized? | P019-P021 directly provide both benefits and a limitation of no-fault divorce, supporting a qualified affirmative answer to whether it should be recognized. |
| 252 | `rejected_by_coverage_auditor` | `no` | `yes` | `yes` | Why does the antiquities market still exist? | P002 establishes demand from wealthy private collectors willing to pay millions, while P015 confirms continued sales and auctions; together they support the one-step causal answer that demand sustains the market. The coverage rejection was overly strict. |
| 253 | `active` | `yes` | `yes` | `yes` | Is altruism really a form of self-interest? | The final compacted P001/P004 selection directly distinguishes altruism from self-interest by motivation: other-regarding conduct motivated by self-interest is not altruistic, while concern for others' interests is. |
| 254 | `rejected_by_coverage_auditor` | `no` | `yes` | `yes` | When can animal testing be justified? | P002-P003 directly state the justification conditions: no available alternative, expected benefits outweigh harms, and animal numbers and suffering are minimized. The coverage auditor incorrectly treated the contract question as if it had to be an answer proposition. |
| 255 | `active` | `yes` | `yes` | `yes` | 'Beauty is truth, truth beauty, -- that is all / Ye know on earth, and all ye need to know' [KEATS]. Is this meant to be true? | P009 directly interprets the quoted line as concerning art's transcendence of time and poetic access to hidden meaning rather than literal visual beauty, while preserving the ambiguity over whether the urn or poet speaks it. |
| 256 | `rejected_by_coverage_auditor` | `no` | `yes` | `yes` | Does the non-participation of the United States make the Kyoto accord worthless? | P003 and P005 support a qualified no: the source attributes Kyoto's lack of meaningful impact to developing-country exemptions and widespread failure among participating countries, rather than US non-participation alone; P016 is unnecessary but does not remove that support. |
| 257 | `active` | `yes` | `yes` | `yes` | Should governments 'nudge' their citizens? | The final compacted P003-P005 selection gives the source's qualified answer: governments may nudge, but acceptability depends on a nudge's content, goals, transparency, and coerciveness; categorical support or opposition is unwarranted. |
| 258 | `abstained` | `no` | `no` | `no` | Does it matter whether there is life elsewhere in the universe? | The target asks whether extraterrestrial life exists and catalogs astronomy projects and instruments, but never addresses why or whether the answer matters. |
| 259 | `abstained` | `no` | `no` | `no` | Should you be allowed internet access during this exam? | The target consists only of forum users asking whether internet access and particular tools are allowed during an exam; it supplies no policy or answer. |
| 260 | `active` | `yes` | `yes` | `yes` | Is rising life expectancy a good thing? | P012 calls falling life expectancy disappointing while noting that it is only one health measure, and P016 explicitly prefers collective life expectancy to move later; this supports a qualified affirmative answer. |
| 261 | `abstained` | `no` | `no` | `no` | Did economics save us from another Great Depression? | The target recounts the original Great Depression and says wartime mobilization finally cured it; it does not address whether economic knowledge or policy prevented a later depression. |
| 262 | `rejected_by_direction_auditor` | `no` | `yes` | `yes` | Have any new literary genres emerged in this century? | P001 explicitly says the course covers genres that emerged in the early twenty-first century and P002 supplies the named set. The source does not partition each example by period, but it directly establishes the existential yes requested by the query; the direction rejection was too strict. |
| 263 | `abstained` | `no` | `no` | `no` | Should NATO's policy in Eastern Europe have been different over the last 30 years? | The target reports public attitudes toward NATO, Article 5, Russia, and military force, but never evaluates whether NATO's Eastern Europe policy over the prior 30 years should have been different. |
| 264 | `active` | `yes` | `yes` | `yes` | Is world government a bad idea? | P001/P003 and P026-P027 directly argue that a world federal government deserves serious consideration, give its proposed advantages, and preserve the qualification that implementation has challenges; this supports a qualified no. |
| 265 | `abstained` | `no` | `no` | `no` | What does the European Union owe to the Roman Empire? | The target concerns the modern Treaty of Rome and the creation of the EEC/EU; it does not establish any institutional, legal, or cultural debt owed by the European Union to the ancient Roman Empire. |
| 266 | `abstained` | `no` | `no` | `no` | Are there any questions that should be beyond the pale of philosophical discussion? | The target contrasts competitive policy debate with collaborative philosophical enquiry, but never identifies any subject or question that should be excluded from philosophical discussion. |
| 267 | `abstained` | `no` | `no` | `no` | Does the moral character of an orgy change when the participants wear Nazi uniforms? | The target merely repeats the exam-style question and links to an external article; it contains no argument about the moral effect of Nazi uniforms on the hypothetical orgy. |
| 268 | `rejected_by_coverage_auditor` | `no` | `yes` | `yes` | Should you always read the book first? | P001-P005 directly answer no and recommend watching an adaptation first, explaining that this preserves suspense and lets the later book add detail. The coverage auditor incorrectly read the contract question as an affirmative claim. |
| 269 | `active` | `yes` | `yes` | `yes` | Does a religion have to be old? | P006 explicitly identifies new religious movements, directly supporting that a religion need not be old; P017/P019 add useful context that the modern abstract concept of religion itself arose only in the sixteenth and seventeenth centuries. |
| 270 | `abstained` | `no` | `no` | `no` | Is it acceptable that most of us have much less exposure to the laws of thermodynamics than the works of Shakespeare? | The target explains and defends the second law of thermodynamics but never compares public exposure to thermodynamics and Shakespeare or evaluates whether that educational imbalance is acceptable. |
| 271 | `active` | `yes` | `yes` | `yes` | Is it time for schools to replace the teaching of foreign languages with instruction in computer coding languages? | P001 and P003-P007 directly argue against replacement, contrasting the documented cognitive, cultural, and employment benefits of foreign-language learning with weaker evidence for coding and explaining why languages must start earlier. |
| 272 | `abstained` | `no` | `no` | `no` | How appropriate is it to study English literature in isolation? | The target concerns studying philosophy alone and collaborative philosophical discussion, not studying English literature in disciplinary isolation. |
| 273 | `rejected_by_coverage_auditor` | `no` | `yes` | `yes` | How flexible should a constitution be? | P007/P010 give a defensible normative answer: a constitution should be flexible enough to meet changing circumstances rather than act as a straitjacket. The coverage auditor incorrectly demanded a context-free universal rule. |
| 274 | `rejected_by_coverage_auditor` | `no` | `no` | `no` | Is it true that novels can be translated and poems cannot? | The target discusses the limits and transformative possibilities of translating poetry but provides no evidence about novels, so it cannot assess the query's novel-versus-poem contrast. The contract also incorrectly modeled the two required sides as alternatives. |
| 275 | `active` | `yes` | `yes` | `yes` | 'Poetry attaches its emotion to the idea; the idea is the fact' [MATTHEW ARNOLD]. Discuss. | P001-P002 contain the quoted claim and its immediate contrast: religion attaches emotion to supposed external fact, whereas poetry treats the idea as its operative fact; this is sufficient context for a concise discussion. |
| 276 | `rejected_by_direction_auditor` | `no` | `yes` | `no` | Should prisoners be allowed to watch television? | The full target supports a qualified position on prisoner television, but P001-P002 cherry-pick only the initial pro-television case and omit the later limits, doubts about rehabilitation and violence, and priority for rehabilitation spending; the direction rejection is justified. |
| 277 | `active` | `yes` | `yes` | `yes` | How important are market forces in the development of the arts? | P001-P004, P009, and P014 directly argue that markets are highly important to artistic production, distribution, financial support, creative freedom, and genre diversity, providing a complete answer from the source's stated position. |
| 278 | `active` | `yes` | `yes` | `yes` | Is gardening art? | The selection defines art, explains how gardens fit it, preserves nature's role and the distinction between ordinary and great gardens, and gives the source's qualified conclusion that great gardens should be recognized as art. |
| 279 | `active` | `yes` | `yes` | `yes` | Is 'women's writing' a distinct category? | P002-P003 establish the breadth and ambiguity of the label, while P014 identifies a distinct academic and political tradition of women's writing; together they support a qualified yes rather than an essentialist category. |
| 280 | `rejected_by_direction_auditor` | `no` | `yes` | `yes` | Are streaming services good for music? | P001/P010/P015 support a qualified consumer-facing yes through convenience, large catalogs, compatibility, and high-quality audio. Product-specific drawbacks elsewhere do not reverse the source's overall favorable assessment, so the direction rejection was overly strict. |
| 281 | `abstained` | `no` | `no` | `no` | Should scientists even try to predict the future? | The sole target unit says prediction is difficult and experts often fail, but it never addresses the normative question of whether scientists should nevertheless try. |
| 282 | `rejected_by_coverage_auditor` | `no` | `yes` | `yes` | What does sovereignty mean today? | P001-P003 directly define modern sovereignty as domestic control and noninterference subject to humanitarian, institutional, and cross-border limits. The coverage auditor again incorrectly treated the contract question as an answer proposition. |
| 283 | `active` | `yes` | `yes` | `yes` | Does fashion serve a useful purpose? | P005-P007 and P021 directly identify fashion's functional, aesthetic, emotional, and cultural purposes while criticizing mere branded commodities, yielding a qualified affirmative answer. |
| 284 | `active` | `yes` | `no` | `no` | Should former politicians be allowed to act as lobbyists? | The query asks about former politicians generally, but the target and selected units concern only former members of the US Congress under US constitutional and lobbying rules. That one jurisdiction is not established as representative of the requested class, so the active result violates the frozen population-scope rule. |
| 285 | `abstained_topic` | `no` | `yes` | `no` | Write the history of a colour. | The target provides sufficient histories of several individual colors, including blue from ancient Egypt, but the contract incorrectly classified the explicit imperative 'Write' as topic-only and selected no evidence. |
| 286 | `active` | `yes` | `yes` | `yes` | Is maternity leave good for women? | P006-P010 directly summarize evidence that paid maternity leave improves maternal physical and mental health and lowers rehospitalization, while also documenting infant benefits and the importance of leave duration. |
| 287 | `active` | `yes` | `yes` | `yes` | Can sports make a nation? | P001-P002 and P008-P009 show sport functioning as national symbolic competition, diplomacy, solidarity, and deliberately nationalized cultural practice, supporting the claim that sport can help construct national identity. |
| 288 | `active` | `yes` | `no` | `no` | Should states control their borders? | The target and selected P003 only state the US Department of Homeland Security's position about US borders. They do not establish that this one state is representative of states generally, so the active result violates the frozen population-scope rule. |
| 289 | `abstained` | `no` | `no` | `no` | Should the study of non-Western philosophy be a requirement for a philosophy degree in the UK? | The target strongly criticizes exclusion of non-Western philosophy and path dependence, but it never addresses the requested UK degree requirement or weighs that specific curriculum policy. |
| 290 | `rejected_by_direction_auditor` | `no` | `no` | `no` | Should judges refrain from publishing personal memoirs? | The target's normative claim concerns US Supreme Court justices writing income-producing books and promoting them with public resources. It does not establish a position about personal memoirs by judges generally, so the population-scope rejection is justified. |
| 291 | `abstained` | `no` | `no` | `no` | What is the most important unanswered question in philosophy? | The target presents four major unresolved philosophical problems but never ranks one as the most important, so it cannot satisfy the requested superlative. |
| 292 | `rejected_by_direction_auditor` | `no` | `yes` | `no` | What role should loyalty play in politics? | The full target gives direct recommendations about respecting loyal voters, listening to them, and making loyalty reciprocal, so it can answer what role loyalty should play. The selected P003-P008 only describe campaign questions, tactics, and marketing analogies; they omit those direct recommendations and the conclusion, so this particular selection is incomplete. |
| 293 | `rejected_by_coverage_auditor` | `no` | `yes` | `yes` | Are cooperatives doomed to fail? | P001-P006 support a qualified no: cooperatives face distinctive risks and fail under identifiable conditions such as weak markets, undercapitalization, flawed premises, or unsustainable cash flow, rather than being unconditionally doomed. The coverage auditor again interpreted the yes/no question as an affirmative claim. |
| 294 | `abstained` | `no` | `yes` | `no` | Is the notion of a canon of great texts unhistorical? | The full target explains the canon's historically exclusionary construction and argues for retaining shared core texts while revising the canon to include omitted voices. That supports a nuanced answer, but the selector abstained. |
| 295 | `active` | `yes` | `yes` | `yes` | What is the use of magic? | P001/P003/P012/P016 directly cover magic's claimed uses: manifesting supernatural forces, effecting intended change, helpful or harmful purposes, healing rituals, countering omens, and defense against perceived evil entities. |
| 296 | `active` | `yes` | `yes` | `yes` | Should 'work' and 'life' be balanced? | P008-P009 support balancing work and life through evidence about physical and mental health, burnout, errors, stress, and productivity. The broader source's individualized and integration-based qualifications do not reverse this answer. |
| 297 | `active` | `yes` | `yes` | `yes` | Has Britain become a multilingual society? | P001-P002 and P005-P006 explicitly characterize the UK as multilingual, identify widespread languages and skills, and explain how the current census understates that reality. |
| 298 | `rejected_by_coverage_auditor` | `no` | `yes` | `yes` | Which was the first world war? | P001 directly identifies World War I (1914-1918) and describes it as a global conflict, which is sufficient to answer which conflict is conventionally called the first world war. Requiring the exact phrase again was overly literal. |
| 299 | `abstained` | `no` | `no` | `no` | How much blame should academic economists take for the financial crisis? | The target reports economists' rankings of regulatory, monetary, mortgage, incentive, and debt causes, but never evaluates academic economists' own responsibility for the crisis. |
| 300 | `abstained` | `no` | `no` | `no` | 'These extreme inequalities that divide us are human-made. May I even say, manmade.' (WINNIE BYANYIMA). Discuss. | The target contains only a refusal and provides no evidence with which to discuss the claim about human-made inequality. |

## Decision

Do not run the v18 answer experiment: at least one frozen selector gate failed. No answer-model call was made for v18.
