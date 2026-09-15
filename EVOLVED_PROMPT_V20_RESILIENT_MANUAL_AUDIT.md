# Evolved Prompt v20 Resilient Requirement-Coverage Manual Audit

## Result

- Machine-active selections: `9/50`
- Manually answerable targets: `38/50`
- Valid active selections: `9`
- Active incomplete or inapplicable selections: `0`
- Answerable targets missed by the final machine gate: `29`
- Selection compaction repairs used: `2`
- Total selection compaction rounds: `3`
- Precision: `100.0%`
- Recall: `23.7%`
- F1: `38.3%`
- Valid treatment lines: `[351, 352, 353, 354, 355, 356, 357, 360, 361]`
- Active failures: `[]`
- Answerable misses: `[358, 364, 365, 367, 368, 369, 371, 374, 375, 376, 378, 379, 380, 381, 382, 383, 384, 385, 387, 388, 389, 390, 391, 392, 393, 394, 395, 397, 398]`

`target_answerable` audits the complete target source. `selection_complete` separately audits whether the returned IDs alone support a complete, non-misleading answer. A semantically complete but machine-invalid selection remains diagnostic and cannot count as a valid active treatment.

## Frozen Gate

| Requirement | Result | Pass |
|---|---:|---:|
| Machine-active precision at least 90% | 100.0% | `yes` |
| Recall over all answerable targets at least 70% | 23.7% | `no` |
| At least ten valid machine-active selections | 9 | `no` |
| No request / length / final constraint failure | 0 / 0 / 0 | `yes` |
| Launch v20 answer experiment |  | `no` |

## Classification Matrix

| Machine classification | Target answerable | Selection complete | Total |
|---|---:|---:|---:|
| `abstained` | 1 | 0 | 1 |
| `abstained_topic` | 27 | 0 | 38 |
| `active` | 9 | 9 | 9 |
| `rejected_by_coverage_auditor` | 0 | 0 | 1 |
| `rejected_by_direction_auditor` | 1 | 1 | 1 |

## Per-Query Audit

| Line | Machine | Active | Target answerable | Selection complete | Query | Reason |
|---:|---|---:|---:|---:|---|---|
| 351 | `active` | `yes` | `yes` | `yes` | What is the concept of space-time continuum? | The target and selected units define spacetime as a unified four-dimensional continuum and explain why space and time are not separately objective. |
| 352 | `active` | `yes` | `yes` | `yes` | How is the global economy affected by the oil industry? | The selected units identify oil as a major global energy source and connect its use to industrial growth, the world energy mix, and linked energy prices. |
| 353 | `active` | `yes` | `yes` | `yes` | What is the process of cell division? | The selected units give the parent-to-daughter-cell process, prior DNA replication, and the principal eukaryotic and prokaryotic division mechanisms. |
| 354 | `active` | `yes` | `yes` | `yes` | How does the nervous system function? | The selected units completely describe sensory input, neural integration, and motor output. |
| 355 | `active` | `yes` | `yes` | `yes` | What is the impact of social media on society? | The selected units give distinct social, political, commercial, and employment impacts, including both benefits and harms. |
| 356 | `active` | `yes` | `yes` | `yes` | What are the potential advantages of nuclear energy? | The selected units provide multiple supported advantages: low-carbon electricity, jobs and economic contribution, and energy-security benefits. |
| 357 | `active` | `yes` | `yes` | `yes` | What are the effects of climate change on ocean life? | The selection covers the target's major marine effects, including warming, acidification, habitat loss, current changes, extreme weather, and deoxygenation. |
| 358 | `rejected_by_direction_auditor` | `no` | `yes` | `yes` | Where can I buy the latest iPhone? | Apple is a specific retailer and the selected text explicitly offers both Shop and Find a store paths for purchasing a new iPhone; the direction auditor was overly strict. |
| 359 | `rejected_by_coverage_auditor` | `no` | `no` | `no` | Where can I get tickets for the next NBA game? | The target only sells Brooklyn Nets tickets and gives no schedule or evidence identifying the user's next NBA game. |
| 360 | `active` | `yes` | `yes` | `yes` | Where can I order a birthday cake online? | The selected Milk Bar unit explicitly supports ordering a birthday cake online for delivery. |
| 361 | `active` | `yes` | `yes` | `yes` | Find the best deals for laptops online. | The selected units name online retailers and concrete current laptop offers and prices. |
| 362 | `abstained_topic` | `no` | `no` | `no` | Make a reservation for two at an Italian restaurant in downtown Chicago for this Friday night | The target lists Chicago Italian restaurants but does not provide a reservation path, Friday availability, or a supported downtown choice for two. |
| 363 | `abstained_topic` | `no` | `no` | `no` | Schedule a doctor's appointment for next Tuesday at 3pm | The target is an ADHD discussion about afternoon appointments and cannot schedule a doctor. |
| 364 | `abstained_topic` | `no` | `yes` | `no` | Sign up for an online Python coding course | The target is an online Python-course catalog with flexible online study and a browse-courses path, but the request detector incorrectly treated the imperative as topic-only. |
| 365 | `abstained_topic` | `no` | `yes` | `no` | Purchase a ticket for the latest Marvel movie at a theater near me | The ticketing target lists The Marvels, Get Tickets, and selectable theaters; the theater location is a dynamic user parameter, but the imperative was never screened. |
| 366 | `abstained_topic` | `no` | `no` | `no` | Create a new project in Jira with the title 'Website Redesign' | The target explains editing an existing Jira project key, not creating a new project titled Website Redesign. |
| 367 | `abstained_topic` | `no` | `yes` | `no` | Buy the latest iPhone from Apple's online store | The Apple store target identifies the current iPhone 15 Pro and provides Buy and Shop paths, but the imperative was misclassified as topic-only. |
| 368 | `abstained_topic` | `no` | `yes` | `no` | Subscribe to Netflix's premium plan | The target lists Netflix Premium, its monthly price, and a signup path, but the imperative was misclassified as topic-only. |
| 369 | `abstained_topic` | `no` | `yes` | `no` | Order a pepperoni pizza for delivery from the nearest Domino's | The Domino's target supports finding the nearest location, configuring pizza toppings, and ordering delivery; location and topping choice are transaction parameters. |
| 370 | `abstained_topic` | `no` | `no` | `no` | Enroll in a Spanish beginners course at the local community college | The target is a Reddit discussion about college Spanish classes and offers no local course enrollment path. |
| 371 | `abstained_topic` | `no` | `yes` | `no` | Book a taxi for a pickup at the airport | The target offers pre-bookable airport pickup through Welcome Pickups and describes the pickup flow; airport and trip details are dynamic parameters. |
| 372 | `abstained_topic` | `no` | `no` | `no` | Schedule a pickup from Fedex for a package tomorrow morning | The target is limited to freight over 150 pounds and does not support an ordinary unspecified FedEx package pickup as requested. |
| 373 | `abstained_topic` | `no` | `no` | `no` | Apply for a home loan on bank's website | The Chase target discusses refinancing and calculators rather than applying for a new home loan. |
| 374 | `abstained_topic` | `no` | `yes` | `no` | Order groceries for delivery from the local supermarket | The ALDI target explicitly supports online grocery selection, order placement, and local same-day delivery, but the imperative was not screened. |
| 375 | `abstained` | `no` | `yes` | `no` | Book a hotel in Tokyo for two weeks starting July 1st | The Airbnb target supports finding and booking Tokyo accommodations; July 1 and two weeks are booking parameters rather than facts the page must repeat, but the selector abstained. |
| 376 | `abstained_topic` | `no` | `yes` | `no` | Download the latest update for Windows 10 | The Microsoft target gives the exact Windows 10 update procedure, but Download was not recognized as an imperative request. |
| 377 | `abstained_topic` | `no` | `no` | `no` | Transfer money to my savings account | The target only describes withdrawing money from Apple Savings to another account, the reverse of transferring money into savings. |
| 378 | `abstained_topic` | `no` | `yes` | `no` | Order a birthday cake with a custom message for delivery | The target identifies delivery services that support personalized birthday messages, including Bake Me a Wish, but the imperative was not screened. |
| 379 | `abstained_topic` | `no` | `yes` | `no` | Set up a new router for wifi access | The target provides a complete labeled router setup sequence through establishing secure Wi-Fi access, but the imperative was not screened. |
| 380 | `abstained_topic` | `no` | `yes` | `no` | Create a new email account | The target gives the complete AOL account-creation path, but Create was not recognized as an imperative request. |
| 381 | `abstained_topic` | `no` | `yes` | `no` | Register for a gym membership at the local fitness center | The Life Time target offers monthly club membership and a tour; locality is a dynamic selection parameter, but the imperative was not screened. |
| 382 | `abstained_topic` | `no` | `yes` | `no` | Schedule a car service appointment for next week | The service center provides a 24/7 online scheduler on which next week can be selected, but Schedule was not recognized as an imperative request. |
| 383 | `abstained_topic` | `no` | `yes` | `no` | Buy a ticket for the local football match next Sunday | The Fulham target provides a match-ticket store; the desired match date is a dynamic inventory parameter, but Buy was not recognized as an imperative request. |
| 384 | `abstained_topic` | `no` | `yes` | `no` | Make a payment for my utility bill | The PSE&G target provides online, app, phone, text, mail, and in-person utility-bill payment paths, but Make was not recognized as an imperative request. |
| 385 | `abstained_topic` | `no` | `yes` | `no` | Sign up for a photography course at the community center | The community-college target offers photography classes and a course-selection path, but Sign up was not recognized as an imperative request. |
| 386 | `abstained_topic` | `no` | `no` | `no` | Upgrade my phone plan to unlimited data | The target is a subreddit post about an automatic T-Mobile promotion, not a supported path for the user to upgrade a phone plan. |
| 387 | `abstained_topic` | `no` | `yes` | `no` | Order a bouquet of roses for delivery on Valentine's Day | The flower retailer explicitly supports choosing roses, a delivery date and address, and a card message, but Order was not recognized as an imperative request. |
| 388 | `abstained_topic` | `no` | `yes` | `no` | Book a spa appointment for a facial treatment | The spa target lists an available facial treatment with duration and price, sufficient to choose the service before booking, but Book was not recognized as an imperative request. |
| 389 | `abstained_topic` | `no` | `yes` | `no` | Reserve a table at the top sushi restaurant in town for tomorrow's dinner | The target identifies a preeminent Tokyo sushi restaurant, its course, seating, and booking fee; date and party details are dynamic, but Reserve was not recognized. |
| 390 | `abstained_topic` | `no` | `yes` | `no` | Open a fixed deposit account in the bank | The bank target gives a complete six-step online fixed-deposit opening procedure and branch alternative, but Open was not recognized as an imperative request. |
| 391 | `abstained_topic` | `no` | `yes` | `no` | Schedule a house cleaning service for next Saturday | Merry Maids offers customizable local house-cleaning schedules; next Saturday is a dynamic scheduling parameter, but Schedule was not recognized. |
| 392 | `abstained_topic` | `no` | `yes` | `no` | Buy a return train ticket from Boston to New York for next Friday | The target supports Boston-New York one-way and round-trip Amtrak tickets and booking rules; next Friday is a dynamic travel parameter, but Buy was not recognized. |
| 393 | `abstained_topic` | `no` | `yes` | `no` | Buy a new cooking pan from an online store | The target is a concrete online cooking-pan product page with detailed specifications, but Buy was not recognized as an imperative request. |
| 394 | `abstained_topic` | `no` | `yes` | `no` | Buy a subscription for a digital news magazine | The target explicitly offers digital magazine subscription options, prices, devices, and checkout, but Buy was not recognized as an imperative request. |
| 395 | `abstained_topic` | `no` | `yes` | `no` | Enroll in an online certification program for digital marketing | The target lists multiple online digital-marketing certification programs and explains enrollment, but Enroll was not recognized as an imperative request. |
| 396 | `abstained_topic` | `no` | `no` | `no` | Reserve a parking spot in the city center for tomorrow afternoon | The garage page gives hourly and monthly rates but no way to reserve a one-time parking spot for tomorrow afternoon. |
| 397 | `abstained_topic` | `no` | `yes` | `no` | Pre-order the latest book from my favorite author on Amazon | The target explains how to locate and pre-order a favorite author's latest book on Amazon, but Pre-order was not recognized as an imperative request. |
| 398 | `abstained_topic` | `no` | `yes` | `no` | Purchase a monthly subscription for a music streaming service | The Qobuz target explicitly offers a monthly music-streaming subscription and price, but Purchase was not recognized as an imperative request. |
| 399 | `abstained_topic` | `no` | `no` | `no` | Book a monthly pass for yoga classes at the local fitness center | The ClassPass excerpt does not establish a monthly yoga pass or a particular local fitness center. |
| 400 | `abstained_topic` | `no` | `no` | `no` | Rent a car for my trip to the Grand Canyon next week | The rental target contains only an unsupported-browser notice and legal links, with no Grand Canyon car-rental offer. |

## Decision

Do not run the v20 answer experiment: at least one frozen selector gate failed. No answer-model call was made for v20.
