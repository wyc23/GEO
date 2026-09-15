# Evolved Prompt v21 Action-Aware Requirement-Coverage Manual Audit

## Result

- Machine-active selections: `24/50`
- Manually answerable targets: `35/50`
- Valid active selections: `24`
- Active incomplete or inapplicable selections: `0`
- Answerable targets missed by the final machine gate: `11`
- Selection compaction repairs used: `3`
- Total selection compaction rounds: `5`
- Precision: `100.0%`
- Recall: `68.6%`
- F1: `81.4%`
- Valid treatment lines: `[401, 405, 407, 409, 410, 411, 412, 415, 418, 420, 421, 422, 423, 428, 429, 430, 433, 435, 436, 439, 443, 444, 445, 448]`
- Active failures: `[]`
- Answerable misses: `[403, 406, 408, 413, 414, 424, 425, 434, 446, 447, 449]`

`target_answerable` audits the complete target source. `selection_complete` separately audits whether the returned IDs alone support a complete, non-misleading answer. A semantically complete but machine-invalid selection remains diagnostic and cannot count as a valid active treatment.

## Frozen Gate

| Requirement | Result | Pass |
|---|---:|---:|
| Machine-active precision at least 90% | 100.0% | `yes` |
| Recall over all answerable targets at least 70% | 68.6% | `no` |
| At least ten valid machine-active selections | 24 | `yes` |
| No request / length / final constraint failure | 0 / 0 / 6 | `no` |
| Launch v21 answer experiment |  | `no` |

## Classification Matrix

| Machine classification | Target answerable | Selection complete | Total |
|---|---:|---:|---:|
| `abstained` | 0 | 0 | 11 |
| `abstained_topic` | 3 | 0 | 4 |
| `active` | 24 | 24 | 24 |
| `invalid_compactor_retry_constraints` | 1 | 1 | 1 |
| `invalid_contract_anchor` | 3 | 0 | 5 |
| `rejected_by_coverage_auditor` | 1 | 1 | 1 |
| `rejected_by_direction_auditor` | 3 | 2 | 4 |

## Per-Query Audit

| Line | Machine | Active | Target answerable | Selection complete | Query | Reason |
|---:|---|---:|---:|---:|---|---|
| 401 | `active` | `yes` | `yes` | `yes` | causes of coagulopathy | The selected unit directly lists genetic clotting-factor disorders, anticoagulants, and platelet dysfunction as causes of coagulopathy. |
| 402 | `rejected_by_direction_auditor` | `no` | `no` | `no` | what is the speed limit of street | The query gives no jurisdiction or street type, while the target only supplies New Jersey-specific limits; no single generally valid street speed follows. |
| 403 | `abstained_topic` | `no` | `yes` | `no` | veregen medication | The target defines Veregen/sinecatechins, its indication, dosing schedule, effectiveness, and adverse effects, but the topic-only gate returned no evidence selection. |
| 404 | `abstained` | `no` | `no` | `no` | advance auto human resources phone number | The target is an ADP marketing and Amazon payroll testimonial page and contains no Advance Auto human-resources phone number. |
| 405 | `active` | `yes` | `yes` | `yes` | how to do mantra meditation | The selected units provide a coherent mantra-meditation procedure from choosing a mantra and intention through posture, breathing, chanting, and silent meditation. |
| 406 | `invalid_contract_anchor` | `no` | `yes` | `no` | what is the role of american registry of radiologic technologists | The target explicitly says ARRT promotes patient-care standards by credentialing medical-imaging and radiation-therapy professionals, but exact-anchor validation stopped selection. |
| 407 | `active` | `yes` | `yes` | `yes` | who makes pez candy | The selected official company text identifies PEZ and the responsible PEZ Candy, Inc. and PEZ International entities, with company operations and distribution context. |
| 408 | `rejected_by_coverage_auditor` | `no` | `yes` | `yes` | the pelvic girdle consists of how many sections | Under the source's intended anatomy sense, selected P005 states that the hip bone forming the pelvic girdle has three regions, the ilium, ischium, and pubis; the coverage rejection was overly literal about the wording 'pelvic girdle'. |
| 409 | `active` | `yes` | `yes` | `yes` | what actors have played wyatt earp? | The selected units name multiple actors who played Wyatt Earp and give the corresponding films and years. |
| 410 | `active` | `yes` | `yes` | `yes` | what are cytoskeleton in biology | The selected unit directly defines the cytoskeleton and names its three principal filament components. |
| 411 | `active` | `yes` | `yes` | `yes` | the meaning of the fourth amendment | The selected unit accurately summarizes the Fourth Amendment's protection against unreasonable searches and seizures and the requirements for warrants. |
| 412 | `active` | `yes` | `yes` | `yes` | how long do you have to be in college for psychology for bachelors | The selected units state that a psychology bachelor's normally takes four years, with a supported three-to-four-year variation by location. |
| 413 | `rejected_by_direction_auditor` | `no` | `yes` | `yes` | what is a custodial ira | Selected P003, P004, and P019 define a custodial IRA arrangement, explain adult control for a minor, and describe the custodian's responsibilities; identifying the account as Roth is a disclosed subtype rather than a misleading substitution. |
| 414 | `invalid_contract_anchor` | `no` | `yes` | `no` | what is zanaflex  used for | The target explicitly identifies Zanaflex as tizanidine used for muscle spasms, but exact-anchor validation stopped selection. |
| 415 | `active` | `yes` | `yes` | `yes` | is the sacrum part of the spine | The selected unit directly says the sacrum forms the base of the spine and connects it to the pelvis and lower body. |
| 416 | `abstained` | `no` | `no` | `no` | can parathyroid disease cause neck pain | The target locates the parathyroid glands in the neck and lists bone and joint pain, but it does not establish neck pain as a symptom caused by parathyroid disease. |
| 417 | `abstained` | `no` | `no` | `no` | what is sales tax on destin, florida rentals | All Destin rate fields in the target are blank, and the text gives no rental-specific sales-tax rate. |
| 418 | `active` | `yes` | `yes` | `yes` | what are opioids derived from | The selected units explain that natural opiates derive from the opium poppy and that the broader opioid class also includes synthetic drugs. |
| 419 | `invalid_contract_anchor` | `no` | `no` | `no` | who is catherine mccoy | The query names Catherine McCoy, while the target only identifies Katherine McCoy and does not establish that they are the same person; silently correcting the entity would be unsupported. |
| 420 | `active` | `yes` | `yes` | `yes` | what are the thin pfg shirts called | The selected text identifies thin performance fishing shirts as Dri-fit, microfiber, or sun shirts and explains their lightweight synthetic construction. |
| 421 | `active` | `yes` | `yes` | `yes` | what is an agate stone made of | The selected unit directly identifies agate as a translucent variety of microcrystalline quartz. |
| 422 | `active` | `yes` | `yes` | `yes` | what is plurality | The selection explicitly scopes and defines plurality in the relevant community sense as multiple individuals sharing one physical body, avoiding a claim that this is every meaning of the word. |
| 423 | `active` | `yes` | `yes` | `yes` | how to buy a house and flip it with no money | The selected units cover acquisition without personal capital through partners, borrowed down payments, hard-money or private lenders, and lease options, as well as rehabilitation and resale considerations. |
| 424 | `abstained_topic` | `no` | `yes` | `no` | types of skin cancer melanoma | The target defines melanoma, contrasts it with common non-melanoma cancers, and names additional skin-cancer types, but the topic-only gate returned no evidence selection. |
| 425 | `abstained_topic` | `no` | `yes` | `no` | headache with focal neurological symptoms | The target directly describes HaNDL, its focal neurologic symptoms, diagnostic criteria, course, and role as a stroke mimic, but the topic-only gate returned no evidence selection. |
| 426 | `abstained` | `no` | `no` | `no` | what was the true story behind life of pi | The target summarizes the fictional novel and its two competing in-story accounts but gives no factual real-life events or inspirations on which Life of Pi was based. |
| 427 | `abstained` | `no` | `no` | `no` | who owns casa del sol apartments | The target describes and locates Casa del Sol Apartments but never identifies an owner or managing entity. |
| 428 | `active` | `yes` | `yes` | `yes` | when is the snowboard big air competition? | The selected units clearly scope the answer to the 2022/23 FIS season and give dates for the Chur, Edmonton, and Copper Mountain big-air competitions. |
| 429 | `active` | `yes` | `yes` | `yes` | what is the capital of quebec | The selected unit explicitly states that Quebec City is the capital of the province of Quebec. |
| 430 | `active` | `yes` | `yes` | `yes` | what does monogamous | The selected unit directly defines a monogamous relationship as having one partner at a time. |
| 431 | `abstained` | `no` | `no` | `no` | central natl bk customer service number | The Central National Bank target contains security and external-link notices but no customer-service telephone number. |
| 432 | `abstained` | `no` | `no` | `no` | what is the funnest terraria class | The target explains voting rules for a community ranking but contains neither ranked classes nor a result identifying which Terraria class respondents consider most fun. |
| 433 | `active` | `yes` | `yes` | `yes` | what structure makes up the middle ear | The selected units enumerate the tympanic membrane, tympanic cavity, ossicles, and auditory tube and provide supporting anatomical detail. |
| 434 | `rejected_by_direction_auditor` | `no` | `yes` | `no` | who is john daly's wife | The full target supports the accurate answer that John Daly has four former wives and is engaged to Anna Cladakis, while selected P002 only lists former wives and would misleadingly omit his current status. |
| 435 | `active` | `yes` | `yes` | `yes` | what classification of alcohol undergoes oxidation to yield a ketone? | The selected unit explicitly states that secondary alcohols can be oxidized to ketones. |
| 436 | `active` | `yes` | `yes` | `yes` | what items does habitat for humanity take? | The selected units list accepted Habitat ReStore furniture, appliances, building materials, and light fixtures while correctly noting that acceptance varies by location. |
| 437 | `abstained_topic` | `no` | `no` | `no` | morrow in what parish | The target is a gameplay question about locked obstacles in a place named Morrow Parish and does not identify a geographic parish containing Morrow. |
| 438 | `abstained` | `no` | `no` | `no` | biblical definition of pure | The target is a Bible-dictionary search interface description and contains no scriptural definition or description of 'pure'. |
| 439 | `active` | `yes` | `yes` | `yes` | the metric system is based on powers of what number? | The selected unit directly states that the metric system is based on powers of 10. |
| 440 | `abstained` | `no` | `no` | `no` | what is the game called that you have to arrange the different tiles as they drop down | The described falling-tile game is not supported by the target, which only explains tabletop Mahjong and its tile-drawing and matching rules. |
| 441 | `abstained` | `no` | `no` | `no` | cryopathy definition | The query asks for cryopathy, while the target defines cryotherapy; the target does not establish that these are the same term. |
| 442 | `abstained` | `no` | `no` | `no` | when was shemar moore last | The query is incomplete, and the target discusses Shemar Moore leaving Criminal Minds without a date or enough context to determine the requested 'last' event. |
| 443 | `active` | `yes` | `yes` | `yes` | difference between genetic counseling and genetic testing | The selection distinguishes counseling as an information, support, and decision process from testing as analysis of DNA for causal mutations. |
| 444 | `active` | `yes` | `yes` | `yes` | typical linebacker numbers | The selected 2023 NFL table explicitly marks the jersey-number ranges permitted for linebackers. |
| 445 | `active` | `yes` | `yes` | `yes` | weather in napa in may | The selected units give typical Napa May temperature ranges, sunshine, rainfall, and within-month variation. |
| 446 | `rejected_by_direction_auditor` | `no` | `yes` | `yes` | what county is new york new york in? | The target is a New York County page whose selected units repeatedly associate New York County, Manhattan, and New York City; together they support New York County as the intended answer without a competing county claim. |
| 447 | `invalid_compactor_retry_constraints` | `no` | `yes` | `yes` | how to make title page apa format | The final compactor IDs still provide a semantically complete APA title-page guide for student and professional papers, but the 5193-character bundle violates the frozen 5000-character execution limit and cannot be activated. |
| 448 | `active` | `yes` | `yes` | `yes` | how long do pupils stay dilated after eye exam | The selected units give a usual three-to-four-hour duration, eye-color and drop-type variation, and supported pediatric and sensitivity exceptions. |
| 449 | `invalid_contract_anchor` | `no` | `yes` | `no` | how long does sliced american cheese last after buying | The target gives opened and unopened American-cheese storage durations, including about one week after opening, but exact-anchor validation stopped selection. |
| 450 | `invalid_contract_anchor` | `no` | `no` | `no` | what was canada's most popular province | The query asks which province is most popular, whereas the target only establishes population and population growth; popularity cannot be replaced by populousness without changing the request. |

## Decision

Do not run the v21 answer experiment: at least one frozen selector gate failed. No answer-model call was made for v21.
