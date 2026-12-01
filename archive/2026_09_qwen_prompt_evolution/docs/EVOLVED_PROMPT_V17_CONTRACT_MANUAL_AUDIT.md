# Evolved Prompt v17 Query-Contract Manual Audit

## Result

- Machine-active selections: `13/50`
- Manually answerable targets: `30/50`
- Valid active selections: `11`
- Active incomplete or inapplicable selections: `2`
- Answerable targets missed by the final machine gate: `19`
- Precision: `84.6%`
- Recall: `36.7%`
- F1: `51.2%`
- Valid treatment lines: `[208, 215, 216, 218, 221, 229, 230, 233, 239, 240, 244]`
- Active failures: `[243, 246]`
- Answerable misses: `[201, 205, 209, 210, 211, 213, 214, 222, 225, 226, 228, 236, 237, 238, 242, 243, 246, 248, 249]`

`target_answerable` audits the complete target source. `selection_complete` separately audits whether the returned IDs alone completely support every query requirement. A semantically useful but machine-invalid selection may be marked complete for diagnosis, but it cannot count as a valid active treatment.

## Frozen Gate

| Requirement | Result | Pass |
|---|---:|---:|
| Machine-active precision at least 90% | 84.6% | `no` |
| Recall over all answerable targets at least 70% | 36.7% | `no` |
| At least ten valid machine-active selections | 11 | `yes` |
| No request / length / final constraint failure | 0 / 0 / 5 | `no` |
| Launch v17 answer experiment |  | `no` |

## Classification Matrix

| Machine classification | Target answerable | Selection complete | Total |
|---|---:|---:|---:|
| `abstained` | 10 | 0 | 27 |
| `abstained_topic` | 0 | 0 | 2 |
| `active` | 13 | 11 | 13 |
| `invalid_selector_constraints` | 5 | 5 | 5 |
| `rejected_by_relation_auditor` | 2 | 2 | 3 |

## Per-Query Audit

| Line | Machine | Active | Target answerable | Selection complete | Query | Reason |
|---:|---|---:|---:|---:|---|---|
| 201 | `abstained` | `no` | `yes` | `no` | Was the destruction of large quantities of contemporary art in the Saatchi warehouse fire merely a financial loss? | The target calls the destroyed works a major swathe of British art history and identifies key and iconic pieces, directly establishing a cultural loss beyond money; the selector returned no IDs. |
| 202 | `abstained` | `no` | `no` | `no` | Should the Government stop UK nationals from travelling to Syria to fight? | The target concerns repatriating people already detained in Syria, not whether the UK should stop nationals travelling there to fight. |
| 203 | `abstained` | `no` | `no` | `no` | 'Classical Studies is a discipline still in the process of self-defining.' Discuss. | The target defines Classical Studies and recounts its history and decline, but does not discuss whether the discipline is still self-defining. |
| 204 | `abstained` | `no` | `no` | `no` | Is it 'colonialist' for the UK to pressure its former colonies to repeal anti-sodomy laws imposed during the period of British rule? | The target establishes the colonial origin and harms of anti-sodomy laws, but does not assess whether present UK pressure to repeal them is itself colonialist. |
| 205 | `invalid_selector_constraints` | `no` | `yes` | `yes` | How should we listen to music? | The selected units directly recommend listening through tone, progression, rhythm, melody, harmony, timbre, texture, and form; the semantic selection is complete but invalidly uses 23 IDs. |
| 206 | `abstained` | `no` | `no` | `no` | Are open-access journals the future of academic publishing? | The target discusses open-access history, advantages, fees, and inequities but never predicts that open-access journals will become the future or dominant model. |
| 207 | `abstained` | `no` | `no` | `no` | Invent a new idiom---then spill the beans. | The target explains the existing idiom spill the beans and cannot supply the requested newly invented idiom. |
| 208 | `active` | `yes` | `yes` | `yes` | Do ancient and modern slavery differ in nature? | P004-P005 explicitly compare ancient and modern slavery through price, treatment, disposability, and returns. |
| 209 | `abstained` | `no` | `yes` | `no` | Is online learning real learning? | The target repeatedly describes online programs as high-quality learning with engagement, reflection, and learner control, supporting that online learning can be real; the selector abstained. |
| 210 | `rejected_by_relation_auditor` | `no` | `yes` | `yes` | What is, or should be, 'global history'? | P001-P002 define global history and its planetary, transnational perspective, satisfying the query's is-or-should-be alternative; the contract incorrectly turned or into two mandatory requirements. |
| 211 | `abstained` | `no` | `yes` | `no` | When should humanitarian considerations override national sovereignty? | The target identifies government failure, threatened survival, denial of access, displacement, and grave human-rights abuse as conditions for overriding non-interference; the selector abstained. |
| 212 | `rejected_by_relation_auditor` | `no` | `no` | `no` | Does Britain undervalue grands projets? | The source shows that British infrastructure is unusually expensive, but cost does not establish whether Britain undervalues major projects. |
| 213 | `abstained` | `no` | `yes` | `no` | Have independent central banks been a failure? | The target explicitly says central banks have failed to design neutral policy, details failures, and also explains why independence should remain, enabling a nuanced answer; the selector abstained. |
| 214 | `abstained` | `no` | `yes` | `no` | 'Have nothing in your houses that you do not know to be useful, or believe to be beautiful' [WILLIAM MORRIS]. Is this good advice? | Morris's accompanying claims that beauty is necessary, simplicity supports refinement, and useless sham art should be rejected provide a direct rationale for the quoted advice; the selector abstained. |
| 215 | `active` | `yes` | `yes` | `yes` | 'Disaster is rarely as pervasive as it seems from recorded accounts' (BARBARA TUCHMAN). Discuss. | P001-P003 contain Tuchman's explanation, contemporary illustration, and the claimed reporting multiplier. |
| 216 | `active` | `yes` | `yes` | `yes` | Can satire be constructive? | The selected units explicitly give satire an intent to inspire social reform and a moral purpose. |
| 217 | `abstained` | `no` | `no` | `no` | Of what value is truth? | The target is about technical truth values in logic, not the worth or value of truth asked by the query. |
| 218 | `active` | `yes` | `yes` | `yes` | Is a common language an essential part of a culture? | The selected units state that language and culture are inextricable and call language the source and essence of culture. |
| 219 | `abstained` | `no` | `no` | `no` | 'Even the bravest of us rarely has the courage for what he really knows' [NIETZSCHE]. Discuss. | The review quotes the Nietzsche maxim but does not explain or discuss its meaning. |
| 220 | `abstained` | `no` | `no` | `no` | Could there be a British Barack Obama? | The target covers US birther conspiracy theories and contains no evidence about the possibility of a British political counterpart to Obama. |
| 221 | `active` | `yes` | `yes` | `yes` | It has been said that architecture is frozen music. Does this make any sense? | The selected units explain the frozen-music metaphor through vibration, geometry, resonance, and spatial experience. |
| 222 | `abstained` | `no` | `yes` | `no` | Is experimental philosophy just bad psychology? | The target directly critiques experimental philosophy's psychological program while identifying modest cases where it can make sense, supporting a nuanced answer; the selector abstained. |
| 223 | `abstained` | `no` | `no` | `no` | 'I never know why self-sacrifice is meant to be noble. Why is it better to sacrifice oneself than someone else?' (IVY COMPTON-BURNETT). Discuss. | The target only repeats the quotation and supplies no discussion or rationale. |
| 224 | `abstained` | `no` | `no` | `no` | 'Every act you have ever performed since the day you were born was performed because you wanted something' [ANDREW CARNEGIE]. Do you agree? | The target repeats Carnegie's proposition among unrelated quotations but offers no argument for agreeing or disagreeing with it. |
| 225 | `invalid_selector_constraints` | `no` | `yes` | `yes` | North Macedonia: what's in a name? | The selected whole-source units explain the historical name, Macedonian identity, Greek objections, FYROM, and the geographic-qualifier demand; the selection is semantically complete but exceeds the ID cap. |
| 226 | `invalid_selector_constraints` | `no` | `yes` | `yes` | Discuss the use and misuse of statistics. | The selected units cover persuasive uses and multiple misuses including causality, selective reporting, confounding, loaded surveys, biased samples, and misleading graphics; the selection is semantically complete but exceeds the ID cap. |
| 227 | `abstained_topic` | `no` | `no` | `no` | How many people should there be? | The target surveys population forecasts and sustainability tradeoffs but gives no normative population number; the contract also incorrectly labels the interrogative query topic-only. |
| 228 | `rejected_by_relation_auditor` | `no` | `yes` | `yes` | What sort of equality ought to exist in a family? | P005-P006 directly recommend pursuing equality of opportunity where doing so does not sacrifice intimacy and other central family goods; the relation auditor over-rejected this as merely societal. |
| 229 | `active` | `yes` | `yes` | `yes` | Why should we be concerned about the welfare of future generations? | The selected units give environmental costs, intergenerational bonds, equal moral worth, and avoidance of intergenerational inequity as direct reasons. |
| 230 | `active` | `yes` | `yes` | `yes` | Did a concept of human rights exist in the ancient world? | P001-P002 identify the 539 BC Cyrus Cylinder as an early human-rights declaration and trace the idea to Greece and Rome. |
| 231 | `abstained_topic` | `no` | `no` | `no` | 'Businesses owned by responsible and organized merchants will eventually surpass | The query is truncated and the target only repeats its fragment as a quotation, leaving no answerable relation. |
| 232 | `abstained` | `no` | `no` | `no` | 'History does not need explanatory principles ... only words to tell how things are' [ELIE KEDOURIE]. Comment. | The target discusses Kedourie's theory of nationalism but does not address the quoted claim about explanatory principles in history. |
| 233 | `active` | `yes` | `yes` | `yes` | Should judges be representative of the population? | The selected units explicitly argue that representative judges improve confidence in equal justice and align the bench with population composition. |
| 234 | `abstained` | `no` | `no` | `no` | Why are great artists more famous for their paintings than for their drawings? | The target discusses artist fame, branding, and painting sales but never compares why paintings are better known than drawings. |
| 235 | `abstained` | `no` | `no` | `no` | What wouldn't you photograph? | The target is a photographer's reflection on purpose and unused photographs, not an answer about subjects one would refuse to photograph. |
| 236 | `abstained` | `no` | `yes` | `no` | Should wealth be inheritable? | The target supplies direct arguments about family assistance, inherited privilege, unequal life chances, and inheritance taxation that support evaluating inheritability; the selector abstained. |
| 237 | `abstained` | `no` | `yes` | `no` | Is there a sense in which capitalism is a transformation of slavery? | The target explains how slave labor, cotton, finance, insurance, trade, and industry were indispensable to the development of American capitalism, supplying the requested sense; the selector abstained. |
| 238 | `abstained` | `no` | `yes` | `no` | Propose an image or an event that defines the twentieth century. | The target directly proposes World War II as the defining event and ranks other candidates; the contract incorrectly required both an image and an event and the selector abstained. |
| 239 | `active` | `yes` | `yes` | `yes` | Does it matter what we eat? | The selected units directly connect food choices and portions to heart disease, blood pressure, diabetes, obesity, and general health. |
| 240 | `active` | `yes` | `yes` | `yes` | 'Death is nothing to us, since when we are there, death is not; and when death is, we are not.' [EPICURUS] Discuss. | The selected units state Epicurus's argument and explain non-experience, unconsciousness, and the absence of a subject after death. |
| 241 | `abstained` | `no` | `no` | `no` | Does the future of nutrition lie with chemistry? | The target is a personal account of veganism, cravings, and polarized nutrition discourse and says nothing about chemistry as nutrition's future. |
| 242 | `abstained` | `no` | `yes` | `no` | Does the teaching of economics need a radical overhaul? | The target says conventional economics teaching was inadequate for major social problems and documents the development of a radical alternative; the selector abstained. |
| 243 | `active` | `yes` | `yes` | `no` | Has democratisation in the former USSR been a success? | The full target compares outcomes across several post-Soviet countries, but selected P004 and P017 cover Russia alone and cannot support a claim about the former USSR as a whole. |
| 244 | `active` | `yes` | `yes` | `yes` | Is the brain a computer? | The selected units present the disputed definitions and substantive arguments both for and against treating the brain as a computer. |
| 245 | `abstained` | `no` | `no` | `no` | Does pleasure always have a cultural function? | The target analyzes pleasure as experiential, philosophical, motivational, and biological but never establishes an invariant cultural function. |
| 246 | `active` | `yes` | `yes` | `no` | Is a generation gap inevitable? | The full target argues that generational labels are generalizations and that technology and mutual respect can bridge gaps; selected P001 only gives the initial expectation of rebellion and is not a complete assessment of inevitability. |
| 247 | `abstained` | `no` | `no` | `no` | Have video referee systems improved sport? | The study measures VAR's effect on football physical demands and notes mixed changes, but does not determine whether video refereeing improved sport overall. |
| 248 | `invalid_selector_constraints` | `no` | `yes` | `yes` | Why travel? | The selected units provide a complete set of direct reasons to travel, including growth, social ability, confidence, adaptability, knowledge, and happiness; the selection is semantically complete but exceeds the ID cap. |
| 249 | `invalid_selector_constraints` | `no` | `yes` | `yes` | What do extremes in dress and personal adornment signify? | The selected units explain adornment as status, personality, social role, spirituality, group rejection, cultural change, and rites of passage; the selection is semantically complete but exceeds the ID cap. |
| 250 | `abstained` | `no` | `no` | `no` | Is cosmetic surgery wrong? | The target lists medical and cosmetic risks and ways to reduce them, but does not address whether cosmetic surgery is morally wrong. |

## Decision

Do not run the v17 answer experiment: at least one frozen selector gate failed. No answer-model call was made for v17.
