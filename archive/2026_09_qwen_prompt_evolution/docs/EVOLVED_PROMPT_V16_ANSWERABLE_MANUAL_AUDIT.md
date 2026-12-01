# Evolved Prompt v16 Answerable-Target Manual Audit

## Result

- Machine-active selections: `13/50`
- Manually answerable targets: `18/50`
- Valid active selections: `9`
- Active incomplete or inapplicable selections: `4`
- Answerable targets missed by the final machine gate: `9`
- Precision: `69.2%`
- Recall: `50.0%`
- F1: `58.1%`
- Valid treatment lines: `[155, 158, 161, 162, 169, 172, 181, 182, 189]`
- Active failures: `[159, 174, 190, 193]`
- Answerable misses: `[164, 167, 174, 177, 178, 184, 186, 190, 197]`

`target_answerable` audits the complete target source. `selection_complete` separately audits whether the returned IDs, without unselected context, completely answer the query. This prevents an active but incomplete selection from being counted as successful merely because the full target contains an answer.

## Frozen Gate

| Requirement | Result | Pass |
|---|---:|---:|
| Machine-active precision at least 90% | 69.2% | `no` |
| Recall over all answerable targets at least 70% | 50.0% | `no` |
| At least ten valid machine-active selections | 9 | `no` |
| No request / length / final constraint failure | 0 / 0 / 4 | `no` |
| Launch v16 answer experiment |  | `no` |

## Classification Matrix

| Machine classification | Target answerable | Selection complete | Total |
|---|---:|---:|---:|
| `abstained` | 0 | 0 | 25 |
| `active` | 11 | 9 | 13 |
| `invalid_constraints` | 3 | 2 | 3 |
| `invalid_support_verifier` | 1 | 0 | 1 |
| `rejected_by_missing_link_auditor` | 2 | 2 | 4 |
| `rejected_by_support_verifier` | 1 | 0 | 4 |

## Per-Query Audit

| Line | Machine | Active | Target answerable | Selection complete | Query | Reason |
|---:|---|---:|---:|---:|---|---|
| 151 | `abstained` | `no` | `no` | `no` | Why do I love the smell of my ball sweat? | The target is an AskReddit page that only repeats variants of the question and supplies no explanation. |
| 152 | `abstained` | `no` | `no` | `no` | What is biologically happening to your voice when you whisper? | The single source unit only asks whether whispering uses the vocal cords; it contains no biological answer. |
| 153 | `abstained` | `no` | `no` | `no` | Why can you "hear" yourself squeezing your eyes closed? | The target discusses consciousness after severe brain injury and never explains sound perceived while squeezing the eyes shut. |
| 154 | `abstained` | `no` | `no` | `no` | What is IntelGate? | The target defines intelligence agencies generally but never identifies or defines IntelGate. |
| 155 | `active` | `yes` | `yes` | `yes` | why do you feel heartbreak and grief so physically? | The selected units explain cortisol-driven fight-or-flight effects on muscles and digestion and persistent reward-system activity after romantic loss. |
| 156 | `abstained` | `no` | `no` | `no` | Why do things lose their color when they're under the sun for too long? | The target consists of the same sunlight-fading question and an example of faded DVD covers, without an explanation. |
| 157 | `abstained` | `no` | `no` | `no` | Why does my cat kick its toys when playing with them? | The target only describes a cat holding and kicking a toy and asks whether it likes the toy. |
| 158 | `active` | `yes` | `yes` | `yes` | how do diplomatic phone calls take place? | The selected units explicitly describe staff scheduling, briefing, security review, interpreters, and aides listening to diplomatic calls. |
| 159 | `active` | `yes` | `no` | `no` | Ukraine/Poland in WW2 | The query is only the broad topic Ukraine/Poland in World War II; the selected Volhynia-massacre material cannot answer an unspecified relation. |
| 160 | `abstained` | `no` | `no` | `no` | Where do coffee shops in the USA and Netherlands get their weed stock? | The target explains a Netherlands licensed-grower trial but gives no source of cannabis stock for US coffee shops, leaving the two-country question incomplete. |
| 161 | `active` | `yes` | `yes` | `yes` | Why is a rabbit the "mascot" of Easter, when the theme is about eggs? | The selected units connect the Easter rabbit to Ostara, fertility, and a rabbit that produced colored eggs, and separately explain eggs as a spring and Lenten symbol. |
| 162 | `active` | `yes` | `yes` | `yes` | Why is the BICEP2-discovery so 'spectacular'? | The selected units identify BICEP2 as the first direct evidence for cosmic inflation through B-mode polarization and primordial gravitational waves. |
| 163 | `rejected_by_support_verifier` | `no` | `no` | `no` | Absurdism and Nihilism | The query is only two philosophical topics, and the target is a portal description and article title rather than an answerable relation. |
| 164 | `rejected_by_missing_link_auditor` | `no` | `yes` | `yes` | Why is clean gold's purity 99.9% | P003 directly states that 100% pure gold is technically infeasible and therefore 99.9% is the industry standard; clean gold is a clear wording error, not a different subject. |
| 165 | `abstained` | `no` | `no` | `no` | What do we know or what can we assume about foreign spies on US soil today? | The target documents an FBI investigation beginning around 2000 but does not support claims about foreign spies on US soil today. |
| 166 | `abstained` | `no` | `no` | `no` | despite the extensive history of tattooing why are only Japanese and American styles the most prevalent? | The target covers Japanese tebori history and stigma but neither compares American styles nor explains why Japanese and American styles are most prevalent. |
| 167 | `invalid_constraints` | `no` | `yes` | `yes` | What causes the sudden sharp shooting pain in your chest that literally lasts for no more than 30 seconds? | The selected units identify the symptom duration and enumerate plausible causes including precordial catch syndrome, musculoskeletal, pulmonary, anxiety, cardiac, digestive, and viral causes; the output is semantically useful but violates the ID-count limit. |
| 168 | `abstained` | `no` | `no` | `no` | What happens to atoms when a body dies and decomposes? | The target is only a forum description followed by the same decomposition question. |
| 169 | `active` | `yes` | `yes` | `yes` | why curse words are offensive. | The selected units explain profanity as culturally offensive language rooted in sacrilege and social taboo. |
| 170 | `abstained` | `no` | `no` | `no` | What happens if lightning strikes the road close to a car in heavy rain? | The target explains direct strikes to a car and general heavy-rain hazards, not what a nearby road strike does to the car through wet ground. |
| 171 | `rejected_by_missing_link_auditor` | `no` | `no` | `no` | Why do some films blur company logos? Isn't it free promo? | The selected unit concerns reality television and product placement; it never establishes the requested practice for films. |
| 172 | `active` | `yes` | `yes` | `yes` | What is wrong with DeBeers, and why are they hated ? | The selected units explain De Beers' cartel price control and exploitation of Black mine labor, directly supplying reasons for criticism and hatred. |
| 173 | `abstained` | `no` | `no` | `no` | Why does salt melt ice and mess up slugs? | The target repeats only the slug half of the question and gives no mechanism for either melting ice or harming slugs. |
| 174 | `active` | `yes` | `yes` | `no` | Why are some species so much more endangered than others? | The target can connect differing extinction risk to habitat loss and protected habitats, but selected P001 discusses elevated extinction rates generally and does not explicitly make the requested between-species comparison. |
| 175 | `rejected_by_support_verifier` | `no` | `no` | `no` | How to actually pronounce doge | The target asks the same pronunciation question and lists four candidate pronunciations without identifying the actual pronunciation. |
| 176 | `abstained` | `no` | `no` | `no` | How can a plane completely disintegrate on mid-air? | The target reports early speculation about Flight 447 and explicitly says the cause and moment of failure were still unknown. |
| 177 | `invalid_constraints` | `no` | `yes` | `no` | How are the quantity of standard SI units determined? | P001 directly identifies the seven independent SI base quantities and their units, but the selected P004-P006 fragment omits that complete seven-quantity relation and violates the size constraints. |
| 178 | `rejected_by_support_verifier` | `no` | `yes` | `no` | How hard would it be for the US to switch to the metric system? | The full target explains the failed voluntary transition, political resistance, dual-system costs, and possible mandates, but the selected units only list options and unknown cost rather than the difficulty itself. |
| 179 | `abstained` | `no` | `no` | `no` | how do the "I am a human" captchas with a single check box screen out bots? | The target is merely a bad-UI community description and contains no CAPTCHA mechanism. |
| 180 | `abstained` | `no` | `no` | `no` | How is Xi Jinping becoming the leader of China's armed forces so different from the US President being the Commander in Chief of the American Armed Forces? | The target describes Xi Jinping's Chinese offices but contains no comparison with the US president's commander-in-chief authority. |
| 181 | `active` | `yes` | `yes` | `yes` | DRM and how it actually stops pirates instead of just making it more difficult for me to play my movies on my many devices, etc... | The selected units directly correct the premise: general-purpose computers make DRM circumventable, so it restricts purchasers without reliably stopping pirate copies. |
| 182 | `active` | `yes` | `yes` | `yes` | How TV stations air shows and commercials | For the broad topic query, the selected units explain channel ad constraints, matching commercials to a show's audience, frequency, popularity, and cost. |
| 183 | `abstained` | `no` | `no` | `no` | Why can't the Chinese government stop hit-to-kill drivers? | The target is a US foreign-policy speech about China and never discusses hit-to-kill traffic cases or Chinese enforcement. |
| 184 | `invalid_constraints` | `no` | `yes` | `yes` | What exactly is happening when someone experiences déjà vu? | The selected units give multiple evidence-qualified memory and processing theories for deja vu; they are semantically complete but exceed the character limit. |
| 185 | `abstained` | `no` | `no` | `no` | Why mobile phone cameras don't have more manual settings? | The target says many phones have manual mode and others can use third-party apps, but it never explains why some manufacturers omit manual settings. |
| 186 | `rejected_by_missing_link_auditor` | `no` | `yes` | `yes` | Electricity - How does it work? How is it paid for? | Read in the target article's billing context, the selected units completely explain metering, monthly kWh charges, energy and delivery fees, and payment calculation. |
| 187 | `rejected_by_support_verifier` | `no` | `no` | `no` | Why do we turn pale/green when we're sick? | The target explains physiological and medical causes of pallor but never explains the separately requested green appearance. |
| 188 | `abstained` | `no` | `no` | `no` | How do we know that people with blue eyes don't see different colours to someone with brown eyes? | The target compares color perception between two eyes and mentions cone density, but does not compare people by blue versus brown iris color. |
| 189 | `active` | `yes` | `yes` | `yes` | Why do men have larger Adam's apples? | The selected units state that laryngeal cartilage grows more during puberty in men and people assigned male at birth. |
| 190 | `active` | `yes` | `yes` | `no` | How is it that space is curved or saddle shaped? How do we know? | The full target explains curvature from mass-energy and observational geometry, but the selection only asserts measurement and experimental success without explaining how curvature is measured. |
| 191 | `abstained` | `no` | `no` | `no` | How do Daleks remain in the Whoniverse post-Time War, while not a single Time Lord besides the Doctor (and the Master) have? | The target is an unrelated versus-battle prompt and contains no post-Time-War Dalek or Time Lord explanation. |
| 192 | `abstained` | `no` | `no` | `no` | US résident,How can you bear so many TV advertisement without becoming nuts? | The target is a complaint about frequent YouTube ads and supplies no explanation of how US viewers tolerate television advertising. |
| 193 | `active` | `yes` | `no` | `no` | Why Do Companies Operate Stores Under Different Names While Providing the Same Products? | The target discusses company names versus names for different product families; it does not explain stores operating under different names while selling the same products. |
| 194 | `abstained` | `no` | `no` | `no` | What is the purpose of titanium in deodorant? | The target discusses sunscreen UV filters and does not mention titanium or deodorant. |
| 195 | `abstained` | `no` | `no` | `no` | When you open someone's eyes while they're sleeping, why don't they see you and immediately wake up? | The target explains sleep paralysis, not visual processing or arousal when another person opens a sleeper's eyes. |
| 196 | `rejected_by_missing_link_auditor` | `no` | `no` | `no` | how is bios installed on a motherboard? | The selected units explain flashing a BIOS update after manufacture, not how BIOS firmware is initially installed on a motherboard. |
| 197 | `invalid_support_verifier` | `no` | `yes` | `no` | Why do internal combustion engines produce different torque/power at different RPMs? | The full target explains torque through airflow and power as torque times RPM, but the selection omits the power equation and therefore answers only the torque side completely. |
| 198 | `abstained` | `no` | `no` | `no` | How did the sneeze evolve? | The target is an unanswered request for an evolutionary date and contains only the questioner's speculation. |
| 199 | `abstained` | `no` | `no` | `no` | How can communities where polygamy is common, have a large enough quantity of females when the the boy to girl ratio is around 1:1 ? | The target describes polygyny prevalence and correlates but does not explicitly reconcile common polygyny with the queried one-to-one birth ratio. |
| 200 | `abstained` | `no` | `no` | `no` | If masturbation releases endorphins, why don't we just masturbate ourselves to happiness? | The target lists benefits and usage of masturbation but ends before explaining why transient reward or endorphin release cannot produce lasting happiness. |

## Decision

Do not run the v16 answer experiment. The frozen selector gate fails precision, recall, valid-treatment count, and final-constraint requirements. No answer-model call was made for v16.

Two active false positives expose the central semantic failure particularly clearly. Line 159 treats a bare topic as if it requested a Volhynia-massacre answer. Line 193 changes a question about differently named stores selling the same products into a question about corporate and product-family naming. Exact IDs guarantee provenance, but they do not guarantee that the selected relation is the relation the user asked for.

The answerable misses separate three mechanisms: conservative subject matching (line 164), selections that violate count or size constraints despite containing useful evidence (lines 167, 177, and 184), and incomplete evidence selection from an answerable source (lines 174, 178, 190, and 197). The next prompt version must improve query-relation parsing and compact evidence selection before another answer-effect test is justified.
