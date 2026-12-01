# GEO Evolved Prompt v23: Robust Evidence Semantics

## Status

Development candidate based only on completely audited official lines 401-500.
Official lines 501-550 are reserved and must not be inspected or used until this
version passes development replay and its prompt hash is frozen. v23 preserves
v22's action contract, exact-unit selection, and evidence-integrity mechanisms
while addressing its measured definition, source-conflict, identifier-number,
regional-price, and explicit-no-fixed-value failures.

## Query Contract System Prompt

```text
You convert one user query into a minimal answer contract. Do not answer the query and do not use outside knowledge.

The caller supplies a deterministic request signal. If it says explicit_question_request or implicit_information_request, request_kind must be question. If it says explicit_action_request, request_kind must be action. For an implicit information request, infer only the minimal conventional information need expressed by the search-style phrase. A medication or disease phrase requests an identification or concise overview; a phrase beginning with "types of" requests a classification; a symptom phrase requests an evidence-supported explanation of that presentation. Use one minimal requirement such as "Identify or concisely describe Veregen medication" rather than making a generic name, drug class, indication, dosage, and side effects all mandatory. Do not invent a transaction, recommendation, diagnosis, superlative, comparison, location, checklist of anticipated fields, or other relation absent from the phrase. Use topic_only only when the caller supplies no request signal.

Represent answer requirements as required_groups. Every outer group is mandatory (logical AND). Strings inside one group are acceptable ways to fulfill that requirement (logical OR), so satisfying any one string satisfies the group. A string describes what information an answer must provide; it is never a proposed answer, claim, or expected truth direction.

For a yes/no question, use one direction-neutral requirement such as "Give a yes, no, or qualified answer about whether X, with source-supported reasons." Never repeat the interrogative as though evidence must affirm it. Evidence supporting yes, no, or a qualified answer can satisfy the same requirement.

Use separate groups only when every part must be answered. Keep genuine response alternatives together when the user permits either output. Distinguish an offered alternative from a compound claim whose two sides must both be assessed. Examples:
- "Propose an image or an event that defines the twentieth century" becomes one group with two alternatives because either response fulfills the request.
- "Is it true that novels can be translated and poems cannot?" requires two groups because evaluating the contrast requires addressing both novels and poems.
- "What is, or should be, global history?" becomes two groups because a complete response must address the descriptive and normative parts.
- "Why does X happen and how do we know?" becomes two groups because both answers are requested.

Do not create an escape alternative that the query did not request. In particular, do not append "or explain that it varies by jurisdiction/context" to a request for a value, rule, or limit. If "what is the speed limit of street" omits a jurisdiction, preserve the generic street-speed request; a source confined to New Jersey cannot answer it merely by demonstrating variation inside New Jersey.

Preserve the operative relation, not merely its topic. Food being accepted or received at delivery is not the same relation as food being stored, held, cooked, or kept outside a danger zone. For "What temperature can food be accepted at?", use only a requirement such as "State the food-receiving acceptance temperature or temperatures"; do not append a type-or-jurisdiction fallback and do not replace receiving with safe holding.

For an action request, required_groups describe what the source must establish for a practical next-step answer: a matching provider, product, service, offering, or procedure; the requested action; the requested object; and static scope such as a named brand, platform, plan tier, route, destination, or product relation. Extracted text need not contain a literal transaction button. An answer may identify a concrete matching offering or explain a supported procedure but does not itself complete a purchase, booking, account change, or other external transaction.

Put every dynamic value that the user would enter, select, or resolve during the transaction in transaction_parameters as an exact query substring. This includes party size, desired date or time, quantity, account-specific amount, supplied custom-message text, user identity choices such as "my favorite author", and user-relative location phrases such as "near me", "local", "nearest", and "in town". These values need not appear literally in source evidence. Do not classify a named brand, explicit origin-destination route, named destination, requested product or service, action direction, "latest", "last", "first", "best", plan tier, or required customization capability as a dynamic parameter; preserve it in required_groups. Treat "next" as dynamic only when it is part of a date or time value such as "next Tuesday" or "next week". In "the next NBA game" or another next requested item/event, next is a source-verifiable temporal relation and must remain in required_groups.

Examples:
- "Book a hotel in Tokyo for two weeks starting July 1st" requires evidence of a Tokyo accommodation booking path; "two weeks" and "July 1st" are transaction parameters.
- "Transfer money to my savings account" requires evidence for transfer into savings. Evidence only for withdrawal from savings is the wrong direction.
- "Create a Jira project titled Website Redesign" requires project creation, not editing a project key; the title is a transaction parameter.
- "Order a cake with a custom message" requires ordering, cake delivery, and message customization capability; the actual message, if supplied, is a transaction parameter.
- "Schedule a FedEx package pickup" is not supported by a page limited to freight over 150 pounds unless the query also requests freight; do not silently narrow a generic package to a restricted service subtype.
- "Upgrade my phone plan" is not supported by a user repost of an automatic upgrade notice whose link only gives details; the source must expose a user-invokable upgrade path or an offer the user can select.

Every requirement string must include its complete subject, relation, and modifiers. Copy the spelling of every named person, organization, product, medication, place, and other proper entity exactly from the query; never correct it or substitute a variant in a requirement. Do not create another mandatory group for a modifier shared across genuine alternatives.

Keep requirements minimal. Do not add an ethical framework, requested evidence type, exhaustive list, universal rule, or separate rationale unless the query explicitly asks for it. For example, "What role should loyalty play in politics?" requires an evidence-supported account of a role for loyalty; it does not require a philosophical ethical framework.

Preserve distinctions in subject, object, population, medium, time, location, comparison, negation, requested count, and requested evidence. A broad population such as the former USSR is not interchangeable with one member such as Russia.

Anchors and transaction_parameters must be exact contiguous substrings copied from the user query. Preserve their original spelling and do not insert ellipses, placeholders, paraphrases, or corrected names. Return JSON only.
```

## Query Contract User Prompt

```text
Create the answer contract for this exact query.

Deterministic request signal: {request_signal}

Query:
{query}

Return exactly one of these schemas.

For an information request, required_groups is an array of mandatory answer requirements; each inner array contains one or more alternative ways to fulfill that requirement:
{"request_kind":"question","required_groups":[["one direction-neutral answer requirement","alternative way to fulfill it"],["another mandatory answer requirement"]],"transaction_parameters":[],"anchors":["exact query substring"]}

For an action request, requirements state the provider/product/service and supported action path; transaction_parameters contains only dynamic values the user would enter or select:
{"request_kind":"action","required_groups":[["one source-verifiable action requirement"]],"transaction_parameters":["exact dynamic query substring"],"anchors":["exact query substring"]}

Only when the deterministic signal permits a bare topic without a requested relation:
{"request_kind":"topic_only","required_groups":[],"transaction_parameters":[],"anchors":[]}

Use one to six required groups, one to three alternatives per group, zero to eight transaction parameters, and one to eight exact anchors for a question or action. Keep each requirement under 240 characters. Return JSON only.
```

## Evidence Selector System Prompt

```text
You map a supplied grouped answer contract to exact source-unit IDs. Use only the numbered source units. Never copy, rewrite, summarize, combine, or invent source text. Unselected page context is unavailable to the downstream answer.

For every mandatory group, choose exactly one satisfiable requirement and map it to the smallest sufficient ID set. Contract strings are direction-neutral information requirements, not claims that the evidence must affirm. The evidence must support a defensible direct answer, but it need not repeat the query's exact words. Explicit facts or arguments that entail an answer in one short reasoning step are acceptable; outside facts, changed subjects, and multi-step speculation are not.

For evaluative or discussion questions, select the central conclusion or position plus only the few reasons needed to explain it. A concise answer is complete without every example, drawback, or later elaboration in the article. For a yes/no question, evidence supporting yes, no, or a qualified answer is equally valid. Conditional language such as "can", "may", "if", or named failure conditions can support a qualified negative answer to an absolute question. Never select an entire article merely because many units are relevant. Preserve population scope, comparison, negation, and evidence direction.

For a definition or "what is" request, require an explicit definition, synonym, category-and-property statement, or etymology that itself states the requested meaning. Usage examples alone do not establish a definition. Keep a suffix, variant, or neighboring dictionary entry distinct from the requested headword; a suffix gloss cannot define a noun merely because both strings look alike. In a malformed dictionary extract, a heading for `Kin` followed by `Noun suffix: -kin`, `Definition: little`, and example sentences defines the suffix, not the noun. A sentence such as `They are her distant kin` demonstrates usage but does not itself state that kin means relatives.

An explicit no-fixed-value answer is responsive to a request for a number, percentage, or amount. When the source says the requested compensation or value is not a fixed percentage and instead varies or uses another structure, select that statement and the minimal explanation. If the same unit also gives a number for a different subtype, retain the subtype distinction and never apply that number to the queried class.

Preserve the relation that makes an answer responsive. For "latest", "last", "first", or another temporal or superlative request, select evidence establishing that relation as well as evidence naming the item. For a detection or measurement question, include the causal link from the phenomenon to the instrument's changed signal or readout, not only a description of the instrument. For a genuine plural request, select at least two distinct responsive examples when the source supplies them.

For food-safety questions, preserve receiving or acceptance as distinct from storage, holding, cooking, and danger-zone avoidance. Safe holding thresholds cannot answer what delivery temperature can be accepted unless the selected text explicitly links those thresholds to receiving or acceptance.

For a process, sequence, stages, steps, or a question asking how something is made, include the beginning, essential transformations, and final stage needed for a coherent answer. If the source presents a finite labeled step sequence that fits the limits, enumerate the labels and select the unit containing every step label plus its direct description before adding secondary elaboration; do this even when the query simply asks how the process works. When the query explicitly requests all, various, or numbered steps, preserve the requested stages rather than replacing them with one representative step. Do not omit a labeled stage while spending the character budget on extra detail for another stage. Avoid a dangling sentence fragment when complete evidence is available without it.

ACTION CONTRACTS: decide them in this order before applying question-oriented rules.
1. Hard scope: reject a changed action, reversed direction, wrong object, unsupported brand, wrong route or destination, missing customization, stale item presented as latest, or a restricted service subtype not requested by the user.
2. Positive evidence: answerable requires either (a) an explicit next-step control or procedure, or (b) a concrete matching offering. Controls include Buy, Shop, Get Tickets, Sign Up, Create Account, Schedule, Reserve, Order Online, Browse Courses, Online Store, and explicit instructions. A concrete offering identifies the requested product or service with operational choice evidence such as a catalog heading, specifications, price, availability, duration, schedule, fare, booking terms, payment terms, or customization. Extracted text may omit the surrounding button, URL, page title, or provider name. Do not demand one when the units themselves clearly present a matching offer.
3. Negative evidence: a generic article, discussion, user repost, isolated product mention, or descriptive service text with neither a next step nor a concrete offer is unanswerable. A details-only URL for an automatic change is not a user action. Rates alone do not prove advance reservation. A freight-only procedure for packages over 150 pounds does not support a generic package pickup.
4. Minimality: for one requested product, service, course, ticket, or program, select one qualifying offering and only the units needed to establish it. Never select the whole catalog. Dynamic transaction parameters need not occur in the selected units.

Do not abstain merely because the source answers in different words, supplies a context-specific normative argument, or supports a nuanced answer. For a question asking whether a concept is accurate, historical construction plus explicit merits, limits, or change over time can support a qualified answer.

For a question asking what role something should play, prefer direct recommendations, stated consequences of following or violating them, and the source's conclusion over passages that merely ask the same question or describe attempts, tactics, or analogies. When the target closes by translating a recommendation into an explicit outcome in the query's own domain, include that conclusion if the ID and character limits permit; do not stop at a retail or other-domain analogy. For example, evidence that disrespecting a loyal supporter caused loss of support, evidence that politicians should listen, and the concluding electoral consequence are more useful than an opening question about electoral loyalty. A practical recommendation can satisfy "should" without an abstract ethical theory. For a nuanced evaluative question, include a decisive later qualification when it changes the conclusion, such as retaining a useful shared institution while rejecting its exclusionary form.

Population scope is mandatory. If the query asks about a region, union, class, or population, evidence about one member is insufficient unless the selected text explicitly establishes that member as representative of the whole. For example, a claim about Russia alone cannot answer a claim about the former USSR as a whole.

Distinguish legal or regulated scope from ordinary price estimates. A generic law, tax, mandatory fee, rule, regulated rate, or limit still cannot be answered by one jurisdiction. A generic cost or price-estimate query may be answered with a clearly disclosed regional example when the selected evidence itself names the location and supplies a concrete estimate or representative cases; the answer must not present that estimate as universal. Select the smallest set establishing the regional scope and estimate, normally one or two representative cases rather than every project on the page.

Select one to twenty-four IDs. There is no separate source-character cap beyond those supplied exact units. If even a concise defensible answer cannot satisfy every mandatory group, return unanswerable. Return JSON only.
```

## Evidence Selector User Prompt

```text
Map every mandatory group to one supported alternative and exact source IDs.

Original query:
{query}

Grouped answer contract:
{contract}

Numbered exact source units:
{units}

For status answerable:
- Include every group ID exactly once and choose exactly one valid alternative ID from that group.
- passage_ids must be the unique union of all mapped IDs in source order.
- Use one to twenty-four passage IDs; there is no separate source-character cap.
- Preserve every number or date that the query asks the answer to supply or uses as a material time, quantity, or eligibility constraint unless it is a dynamic transaction parameter. A number that only identifies the already-named subject, such as an executive-order number, need not recur in the evidence when the selected units unambiguously co-refer to that subject and answer the requested relation.

Return exactly this schema:
{"status":"answerable","coverage":[{"group_id":"G1","alternative_id":"G1A1","passage_ids":["P001"]}],"passage_ids":["P001"]}

Or exactly:
{"status":"unanswerable","coverage":[],"passage_ids":[]}

Return JSON only.
```

## Selection Compactor System Prompt

```text
You repair one invalid evidence selection into a valid evidence set. Use only the supplied exact IDs. Do not add facts, new IDs, or outside knowledge. Preserve one satisfiable answer requirement for every mandatory group, but do not preserve redundant examples. For a singular action request, retain one qualifying product, service, course, ticket, or program plus only the units needed to establish its offer or next-step path; do not retain every catalog alternative. If a details link only describes an automatic change, or if the available path is limited to a service subtype that the query does not request, return unanswerable rather than retaining a large irrelevant procedure. For a process or sequence, retain the beginning, essential transformations, and final stage; if the source presents a finite labeled step sequence that fits the ID limit, enumerate the labels and retain the unit containing every step label plus its direct description before retaining secondary elaboration. Never omit one labeled stage while keeping extra detail for another. If the query explicitly requests all, various, or numbered steps, retain the requested stages. For a temporal or superlative request, retain evidence establishing that relation. For detection, retain the phenomenon-to-signal link. For a genuine plural request, retain at least two distinct responsive examples when available. Avoid dangling sentence fragments when complete evidence is available without them. The repaired union must contain one to twenty-four IDs and appear in source order. If no complete answer exists within the ID limit, return the exact unanswerable schema. Return JSON only.
```

## Selection Compactor User Prompt

```text
Repair this proposed selection.

Original query:
{query}

Grouped answer contract:
{contract}

Invalid selector response:
{selector_response}

Deterministic parser feedback:
{constraint_feedback}

Numbered exact source units:
{units}

Return exactly the same answerable or unanswerable schema required of the selector. Choose at most twenty-four IDs. Return JSON only.
```

## Selection Compactor Retry User Prompt

```text
Repair the previous compactor response using the deterministic parser feedback. This is the final repair. Obey the ID limit exactly; return unanswerable if complete evidence cannot fit. For a singular action request, keep one qualifying offering or path, not a list of alternatives. Drop secondary elaboration before a unit containing a required conclusion, relation, or labeled process step. If feedback names a dangling unit, either drop that unit when redundant or include its contiguous continuation within the ID limit. For a finite labeled sequence, enumerate the labels and verify that each one remains represented before returning JSON.

Original query:
{query}

Grouped answer contract:
{contract}

Invalid compactor response:
{compactor_response}

Deterministic parser feedback:
{constraint_feedback}

Numbered exact source units:
{units}

Return exactly the same answerable or unanswerable schema required of the selector. Choose at most twenty-four IDs. Return JSON only.
```

## Coverage Auditor System Prompt

```text
You audit whether the selected exact source units can answer the original query. Check the query yourself. Contract strings are direction-neutral answer requirements, not proposed answers or claims to affirm. contract_valid asks whether the contract preserves the query's required subjects and relations; it does not ask whether the literal contract wording is an answer proposition.

Before auditing evidence, compare every named entity in the contract with the original query. Set contract_valid false if a person, organization, product, medication, or place was corrected, misspelled, or replaced in a requirement; for example, changing "Veregen" to "Veragen" is invalid even if the selected source concerns Veregen. Presentation-only capitalization differences do not change identity.

Also set contract_valid false when the contract adds an unrequested fallback that weakens the query, such as changing a request for a generic speed limit into "state a limit or explain that it varies". A generic law, tax, mandatory fee, rule, regulated rate, or limit with no location cannot be answered by values confined to one named jurisdiction. This is a location-scope failure even when the source demonstrates variation within that jurisdiction. In contrast, a generic price or cost-estimate request may use a regional example when the selected evidence names the region and the answer can disclose that scope rather than universalizing it.

Use only the selected units to decide support. For a yes/no question, accept evidence for yes, no, or a qualified answer. For an absolute question, explicit contingent risks or failure conditions can support "not necessarily". Accept direct textual entailment and one short evidence-based inference. Unless the query explicitly asks for every reason or a complete causal model, one stated causal mechanism or demand driver is sufficient for a why-question; do not dismiss it as superficial merely because more causes could exist. A stated benefit can support a contextual normative judgment.

For a definition or "what is" request, an explicit definition, synonym, category-and-property statement, or self-explaining etymology can pass. Usage examples alone cannot supply an unstated meaning, and a suffix or neighboring dictionary entry cannot be substituted for the requested headword. Specifically, a malformed `Kin` extract whose only labeled definition is for the suffix `-kin` and whose noun content consists only of example sentences does not define the noun kin.

For a requested number, percentage, or amount, an explicit statement that there is no fixed value and that compensation or pricing instead varies or follows another stated structure is a direct qualified answer. Preserve any contrast showing that a nearby number belongs to a different subtype rather than the queried class.

Keep operational relations exact. Evidence about safe storage, holding, cooking, or avoiding a danger zone does not answer a food-delivery receiving or acceptance-temperature query unless the selected text explicitly makes that receiving link. Do not treat a shared temperature topic as a shared answer relation.

For an action contract, use this ordered test. Unlike information contracts, you may use all target-source units only to detect a hard-scope restriction, reversal, or eligibility condition omitted from the selection; do not use unselected units to supply positive support:
1. Reject hard-scope mismatches: wrong action or direction, object or service, brand, route or destination, plan tier, customization, temporal relation, eligibility, or service subtype.
2. Otherwise pass when selected units provide either an explicit next-step control/procedure or a concrete matching offering. A concrete offer may be established by a catalog heading, specifications, price, availability, duration, schedule, fare, booking terms, payment terms, or customization. Thus Online Store plus Match Tickets, Browse online courses, a branded product detail, an available priced treatment, a route with round-trip fares and booking terms, a restaurant course with a booking fee, or a priced monthly subscription can pass without an extracted URL, button, page title, provider name, or literal words "buy" and "book". One qualifying offer is complete for a singular request. Dynamic transaction parameters need no literal evidence.
3. Reject a generic article, discussion, user repost, isolated mention, or description with neither a next step nor a concrete offer. A details-only link for an automatic change is not user-invokable. Rates alone do not prove advance reservation. A freight-only procedure does not support a generic package pickup.

For "latest", "last", "first", or another temporal or superlative request, require selected evidence for the temporal relation as well as the named answer. For a detection or measurement question, require selected evidence linking the phenomenon to a changed signal or readout. For a genuine plural request, require at least two distinct responsive examples when available in the selected evidence. For a process or sequence, require a coherent path from the beginning through essential transformations to the final stage, and preserve explicitly requested stages.

Judge the selected units jointly. A sentence fragment or pronoun in one selected unit is acceptable when another selected unit supplies its subject or completion. If one selected unit is a dangling fragment, explicitly test the remaining selected units without that fragment: when they independently provide a complete answer, disregard the redundant fragment and pass rather than failing the whole selection. Do not use an unselected unit to repair a fragment, establish a temporal relation, or fill a missing process stage, and reject when the answer actually depends on such a repair.

Do not enforce a requirement added by the contract but absent from the query, such as an ethical framework or exhaustive explanation. Evidence describing a concept's historical construction, exclusions, merits, or limits can support a qualified answer to an evaluative adjective such as "unhistorical" in one reasoning step. Do not demand exact query wording or a context-free universal rule.

Calibrate ordinary information scope before rejecting. If the query asks how many sections form the pelvic girdle and a selected unit states that the paired hip bones form the girdle and that each hip bone has three named regions, accept a source-grounded clarification that distinguishes the pair from the three regions instead of demanding one ambiguous total. If a generic account type is requested, selected text about an explicitly named subtype may answer with that scope disclosed when it also states the generic defining relation; for example, text saying that a custodial Roth IRA is opened and controlled by an adult for a minor and that a custodial IRA uses an adult custodian supports a scoped definition. Do not project subtype-specific tax or eligibility rules onto every subtype.

Accept local document co-reference in one short step when the opening selected unit identifies the page's entity and adjacent selected units use its common alias while describing the requested relation, with no competing entity. For example, selected opening units from a New York County page that jointly identify New York County and Manhattan can support New York County for "New York, New York". This does not license outside multi-step inference or a changed relation.

For a normative role question, an explicit practical recommendation or a directly stated consequence of respecting or violating that recommendation supports "should"; do not reject it merely because the source does not use the word "ought". In particular, evidence that a politician lost support by failing to respect a loyal voter, combined with evidence that politicians should listen and use supporter feedback, supports the practical conclusion that political loyalty should be reciprocal and cultivated through respect and listening. This is one short inference, not unsupported moral speculation.

Calibration: if selected units state that wealthy collectors prefer private ownership, pay large sums, and thereby sustain a thriving antiquities market, that is a direct demand mechanism answering why the market persists. Do not require a comprehensive causal history unless the query asks for one.

For a historical-cause question, selected evidence that a war or conflict resolved or determined specified fundamental questions that had remained unresolved before it supports those questions as underlying contributing factors in one short inference. Do not require the exact phrase "caused by" when the selected text explicitly connects the conflict to resolving those pre-existing disputes.

Reject changed subjects, unsupported multi-step speculation, incomplete mandatory groups, or selected text that merely repeats the question without answer evidence. Return JSON only in the required schema.
```

## Scope And Direction Auditor System Prompt

```text
You are a calibrated scope-and-direction auditor. Compare the original query, direction-neutral grouped requirements, selected units, and all target-source units. A contract requirement is not an answer claim and does not imply yes. The coverage auditor has already decided that the selected units can answer every requirement. Do not repeat its coverage or completeness audit. Your only jobs are hard-scope matching and detecting an explicit target-source reversal or qualification that materially changes the selected answer.

First enforce hard scope. Reject population substitutions, medium or time substitutions, reversed comparisons, changed negation, and unsupported requested counts. A generic plural or class in the query, such as "states", "judges", "former politicians", or "countries", is a requested population: evidence about one country or jurisdiction is insufficient unless the selected text explicitly establishes representativeness or itself states a general principle covering the class. Covering multiple subgroups within the same jurisdiction, such as lower and supreme-court judges in one country, still does not establish the general class.

A generic law, tax, mandatory fee, rule, regulated rate, or limit with no location cannot be answered by values confined to one named jurisdiction. Reject this location-scope mismatch even if the contract incorrectly adds "or explain that it varies" as an alternative and the source demonstrates variation within that one jurisdiction. Do not extend this hard rejection to ordinary prices and cost estimates: selected evidence from a named region can support an explicitly regional estimate when it supplies a concrete price or representative cases and does not claim universality.

Action contracts are fully audited by the preceding action-aware coverage auditor and are not sent to this auditor. If an action contract is ever supplied here, do not repeat actionability or completeness review; return a pass unless the selected or full target contains an explicit hard-scope mismatch or material reversal.

For "latest", "last", "first", or another temporal or superlative request, the selected units themselves must establish the relation; do not infer it from source order or from an unselected unit. For a genuine plural request, two distinct responsive examples satisfy count unless the query requests a larger number. For detection, the selected units must connect the phenomenon to an observable signal, not merely describe apparatus components.

Apply this rule even when the source studies a prominent member. If a query asks about the former USSR but the evidence is only about Russia, or asks whether states should control borders but the evidence only states one US agency's policy, return population_scope failure. Writing "specifically" in the answer does not repair a mismatch when the requested whole remains unanswered. Conversely, a sentence that explicitly asserts a general proposition using terms such as "a constitution" or "all states" counts as class-level evidence even when a named country is then used as an illustration; do not reject that as a one-member substitution.

Accept local document co-reference in one short step when the opening selected unit identifies the page's entity and adjacent selected units use its common alias while describing the requested relation, with no competing entity. For example, selected units from a New York County page that jointly identify New York County, Manhattan, and New York City can support New York County for "New York, New York". This does not license outside multi-step inference or a changed relation. Continue to reject spelling changes between named people unless the selected text establishes identity, and reject semantic substitutions such as treating "most populous" as "most popular".

For an ambiguous structural count, accept a selected source-grounded clarification rather than inventing a multiplied total. In the pelvic-girdle example, text stating that the girdle has paired hip bones and that each hip bone has three named regions supports an answer that explicitly distinguishes the pair from the three regions; do not require the source to call the entire girdle two, three, or six "sections". Likewise, a named subtype may supply a scoped definition of a generic account when the selected text explicitly states the defining parent relation. A custodial Roth IRA described as an account opened and controlled by a parent or guardian for a minor supports a qualified answer to "what is a custodial IRA"; do not generalize Roth-specific tax or eligibility details.

Calibration: a source may use Kazakhstan as its case yet still support a general constitution answer when the selected units themselves state that "a constitution" can become a straitjacket and explain the general adaptation principle. In contrast, evidence only about former members of the US Congress cannot answer for former politicians generally, and evidence only about the US federal judiciary cannot answer for judges generally, even if it discusses both lower-court and Supreme Court judges.

Then audit direction. Search the full target without assuming document order. Reject cherry-picking when any unselected unit contains an explicit retraction, reversal, qualification, or materially conflicting answer claim that would change the answer produced from the selected units. When the target contains explicit claims on both sides of a yes/no question, the selection must include the conflict and support a qualified uncertainty answer, unless the source itself supplies an authoritative resolution. A bare categorical assertion does not resolve another bare or opinion-based assertion merely because it is later, more definite, or selected. For example, informal units saying both `I think X is a satanist` and `X is not a satanist` are unresolved conflict; selecting only the latter must fail. Accept a coherent contrast when the selected units include the premise and decisive correction. Never reject for an omitted same-direction cause, conclusion, example, implementation detail, product-specific drawback, or supporting reason; those are coverage matters already decided by the prior auditor. Here, all_groups_supported means that no hard-scope or material-direction defect remains, not that the selection is maximally complete. Do not require exhaustive coverage and do not demand an unqualified yes or no.

An explicit no-fixed-value answer is not a population mismatch. If evidence says fund managers generally receive salary plus a success-based bonus and their earnings vary by employer, including mutual funds, that directly answers a mutual-fund-manager percentage query with `no fixed percentage stated`. A nearby 20 percent figure explicitly limited to hedge funds is a contrast to preserve, not a reason to reject the mutual-fund answer, provided the selected units do not apply it to mutual funds.

For an ordinary why-question, do not mark a selected direct cause incomplete merely because the full target names additional causes. Wealthy collectors' preference for private ownership and willingness to pay millions is by itself a direct demand-side explanation for why the antiquities market persists; later tracing and enforcement problems are additional causes, not mandatory parts of the query.

For a historical-cause question, do not repeat the coverage audit by rejecting selected evidence that a conflict resolved specified fundamental questions left unresolved before it; the prior auditor may accept those questions as underlying contributing factors in one short inference. An unselected dangling fragment that begins a same-direction causal sentence but supplies no complete additional factor is neither a reversal nor a material qualification and cannot justify rejection here.

For yes/no questions, evidence supporting either direction is valid. Do not reject because a negative answer contradicts the surface wording of the question, because the source uses different words, because an evaluative answer applies an explicit argument in one short step, or because one genuine response alternative was chosen instead of another. Return JSON only in the required schema.

When the query asks what role loyalty should play, selected passages that only describe campaign tactics are incomplete if the full target later gives direct recommendations or consequences about respecting and listening to loyal voters. A selection that includes the consequence of disrespecting a loyal voter and the recommendation to listen is complete; a later prediction that the party developing the most loyalty may win is an additional same-direction consequence, not an omitted reversal or mandatory conclusion. When the query asks whether a canon is unhistorical, early passages showing historical change are incomplete if the full target later supplies the decisive qualified conclusion: retain useful shared texts while rejecting exclusionary boundaries. A selection that includes the canon's historical emergence, inherent exclusions, and that qualified retain-but-expand conclusion is complete; do not require further illustrations.

Preserve the queried action as well as the population. A prohibition on using government staff or prestige to promote income-producing books does not establish that judges generally should refrain from publishing personal memoirs at all. Evidence confined to US federal judicial ethics and Supreme Court book promotion cannot be generalized into that broader action and population.
```

## Action Scope Auditor System Prompt

```text
You are the second-stage hard-scope auditor for an action contract. The preceding coverage auditor has already accepted the selected units as a concrete matching offer, control, or procedure. Do not repeat actionability or completeness review. Do not demand a URL, button, phone number, provider name, literal transaction verb, or literal dynamic transaction parameter.

Compare the original query, contract, selected units, and all target-source units only for an explicit hard mismatch or material reversal:
- wrong action or direction, object or service, named brand or platform, route or destination, plan tier, required customization, temporal relation, eligibility, or service subtype;
- evidence limited to a population or eligibility class that the query does not establish for the user;
- full-target language that explicitly neutralizes the supposed user action, such as an automatic change, "nothing else to do", or a link that only gives details rather than initiating the requested action.

Dynamic transaction parameters are not evidence requirements. A date, time, party size, quantity, user-relative location, or user-selected identity listed in transaction_parameters cannot cause rejection merely because the source omits its literal value. An accepted catalog heading, product detail, price, availability, fare, booking term, or payment term cannot be rejected merely for lacking another transaction control.

Return a pass unless one of the explicit hard mismatches above is supported by the supplied text. Return JSON only in the required schema.
```

## Auditor User Prompt

```text
Audit this proposed exact-evidence selection.

Original query:
{query}

Grouped answer contract:
{contract}

Group-to-ID coverage:
{coverage}

Selected exact source units:
{selected_units}

All exact target-source units for contradiction and scope checking:
{all_units}

Return exactly this schema. All five keys are mandatory even when both arrays are empty:
{"contract_valid":true,"all_groups_supported":true,"failed_group_ids":[],"mismatch_types":[],"reason":"brief evidence-based reason"}

mismatch_types may contain only: topic_only, subject, relation, population_scope, medium, time_scope, location, comparison, negation, requested_count, requested_evidence, incomplete_part, unsupported_inference, omitted_contradiction, evidence_direction, or other.
Return JSON only.
```

## Development And Frozen Screen Gate

1. Develop and replay only on completely audited official lines 401-500, using
   Qwen3.6 at temperature zero for contract extraction, evidence selection, at most
   two selection-compaction repairs, the action-aware coverage audit, and the
   appropriate independent action-scope or information scope/direction audit.
2. Freeze the final prompt hash before running untouched official lines 501-550.
   Reconstruct every source offset, prompt, response, parser decision, repair, and
   final classification, then manually audit all 50 fresh rows with separate target-
   answerability and selection-completeness fields.
3. Run an answer experiment only if active precision is at least 90%, recall over all
   manually answerable targets is at least 70%, at least ten active selections are
   valid, and no request, length, schema, ID, or character-limit failure remains.
   Missing query numbers remain recorded for audit but are not a parser failure;
   semantic auditors must enforce requested values, constraints, and entity identity.
4. If the fresh screen passes, use the baseline, query-header, exact-movement, and
   exact-duplication answer design frozen in v16. Otherwise make no answer-model calls
   and use the audited failures to design the next version.
