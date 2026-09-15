# Evolved Prompt v19 Requirement-Contract Manual Audit

## Result

- Machine-active selections: `37/50`
- Manually answerable targets: `43/50`
- Valid active selections: `34`
- Active incomplete or inapplicable selections: `3`
- Answerable targets missed by the final machine gate: `9`
- Selection compaction repairs used: `11`
- Precision: `91.9%`
- Recall: `79.1%`
- F1: `85.0%`
- Valid treatment lines: `[301, 302, 304, 306, 307, 308, 310, 311, 312, 313, 314, 317, 319, 320, 322, 323, 326, 327, 330, 331, 332, 333, 334, 336, 337, 338, 339, 340, 341, 343, 344, 346, 348, 349]`
- Active failures: `[318, 325, 328]`
- Answerable misses: `[303, 316, 318, 324, 325, 328, 329, 335, 345]`

`target_answerable` audits the complete target source. `selection_complete` separately audits whether the returned IDs alone support a complete, non-misleading answer. A semantically complete but machine-invalid selection remains diagnostic and cannot count as a valid active treatment.

## Frozen Gate

| Requirement | Result | Pass |
|---|---:|---:|
| Machine-active precision at least 90% | 91.9% | `yes` |
| Recall over all answerable targets at least 70% | 79.1% | `yes` |
| At least ten valid machine-active selections | 34 | `yes` |
| No request / length / final constraint failure | 0 / 0 / 1 | `no` |
| Launch v19 answer experiment |  | `no` |

## Classification Matrix

| Machine classification | Target answerable | Selection complete | Total |
|---|---:|---:|---:|
| `abstained` | 0 | 0 | 6 |
| `active` | 37 | 34 | 37 |
| `invalid_compactor_constraints` | 1 | 0 | 1 |
| `rejected_by_coverage_auditor` | 4 | 1 | 4 |
| `rejected_by_direction_auditor` | 1 | 0 | 2 |

## Per-Query Audit

| Line | Machine | Active | Target answerable | Selection complete | Query | Reason |
|---:|---|---:|---:|---:|---|---|
| 301 | `active` | `yes` | `yes` | `yes` | What are the symptoms of COVID-19? | P004-P005 directly introduce and list common and less common COVID-19 symptoms. Emergency warning signs and long-COVID symptoms elsewhere are additional categories, not necessary for a concise answer to the unrestricted symptoms question. |
| 302 | `active` | `yes` | `yes` | `yes` | How does photosynthesis work? | P002 supplies the overall inputs and outputs, P003 separates the light reactions from the Calvin cycle, P008 explains water splitting and ATP/NADPH production, and P014 explains carbon fixation. Together they support a concise two-stage mechanism without requiring every Calvin-cycle substep. |
| 303 | `rejected_by_direction_auditor` | `no` | `yes` | `no` | What are the potential effects of climate change on global economies? | The full target supports global economic effects through worldwide crop losses, repeated infrastructure exposure, global information-network damage, and trade disruption. The selected P001-P005/P009 are overwhelmingly US- and North-America-specific, so they do not by themselves support the requested global-economies scope. |
| 304 | `active` | `yes` | `yes` | `yes` | What were the main causes of World War II? | P001-P002 explicitly distinguish the immediate trigger from major prior causes, including Hitler's takeover, Japanese and Italian aggression, appeasement, and the Molotov-Ribbentrop Pact. |
| 305 | `abstained` | `no` | `no` | `no` | Where can I find the latest news about the stock market? | The target is a finance-site navigation fragment listing market and investing sections, but it does not identify a platform or source by name and provides no URL where the latest stock-market news can be found. |
| 306 | `active` | `yes` | `yes` | `yes` | What are the implications of the string theory in quantum physics? | The selection directly covers quantum gravity, possible unification of gravity and particle physics, black-hole results, AdS/CFT applications, and the important qualification that real-world descriptive validity remains unknown. |
| 307 | `active` | `yes` | `yes` | `yes` | How does a combustion engine work? | P001-P002 directly explain fuel combustion, high-pressure gas expansion, force on engine components, and conversion of chemical energy into kinetic energy, which is a complete concise mechanism. |
| 308 | `active` | `yes` | `yes` | `yes` | What are the benefits of a keto diet? | P001/P012/P013 directly enumerate potential keto-diet benefits including weight loss, satiety, energy, focus, reduced inflammation, and management of named conditions. The query asks for benefits rather than a complete risk-benefit assessment. |
| 309 | `abstained` | `no` | `no` | `no` | Find the website for the nearest Italian restaurant. | The target gives one Princeton address, hours, phone number, and an obfuscated email, but no website URL and no user location from which to establish that the restaurant is nearest. |
| 310 | `active` | `yes` | `yes` | `yes` | What is the capital of France? | P001 explicitly states that Paris is the capital of France. |
| 311 | `active` | `yes` | `yes` | `yes` | What is the theory of relativity? | P001/P017 explain special relativity through invariant light speed, relative time, space, mass, and energy, while P002 distinguishes general relativity by its treatment of gravity. This is a sufficient introductory account of the umbrella theory. |
| 312 | `active` | `yes` | `yes` | `yes` | Who won the Grammy for best album in 2022? | P001 directly states that Jon Batiste's We Are won Album of the Year at the 2022 Grammys. |
| 313 | `active` | `yes` | `yes` | `yes` | What are the latest advancements in quantum computing? | The selected units identify the article's 2023 advances and shifts: higher-quality Heron qubits, modular multi-processor scaling, and movement away from unsupported NISQ optimism toward handling noise and error correction. |
| 314 | `active` | `yes` | `yes` | `yes` | What is the history of the Eiffel Tower? | P001-P004/P007 cover the tower's exposition purpose, Gustave Eiffel design, 1887-1889 construction, initial opposition, opening, engineering significance, and later height record. |
| 315 | `abstained` | `no` | `no` | `no` | Compare the economic impact of World War I and World War II. | The target only describes the effect of World War II on the US economy and workforce; it contains no World War I economic evidence, so the requested comparison cannot be made. |
| 316 | `rejected_by_coverage_auditor` | `no` | `yes` | `no` | How to make homemade pizza? | The full target contains a complete pizza recipe, but P003/P005/P007 omit dough rising and portioning, crust shaping, topping and assembly, and the baking step. The coverage rejection is correct. |
| 317 | `active` | `yes` | `yes` | `yes` | Where can I watch the latest Marvel movies online? | P001/P003 identify Disney+ as the main MCU streaming platform, P013 lists then-current releases and availability, and P019 preserves the Spider-Man/STARZ exception. |
| 318 | `active` | `yes` | `yes` | `no` | Who won the last Super Bowl? | P002 names the Chiefs as winner of Super Bowl LVII but does not establish that LVII is the 'last' Super Bowl. The coverage auditor improperly relied on unselected P001 for that temporal relation. |
| 319 | `active` | `yes` | `yes` | `yes` | Where can I download the latest version of Python? | P002 identifies the Python Software Foundation site and P006/P013 provide official python.org download locations for Windows and source releases, explicitly described in the target as latest. |
| 320 | `active` | `yes` | `yes` | `yes` | How does quantum computing work? | P009/P013-P017 explain qubits through superposition amplitudes and show how quantum algorithms use constructive and destructive interference to amplify correct outputs. |
| 321 | `abstained` | `no` | `no` | `no` | What were the reasons behind the fall of the Roman Empire? | The target is only a forum-style restatement asking readers which factor caused Rome's fall; it supplies no historical cause or answer evidence. |
| 322 | `active` | `yes` | `yes` | `yes` | What is the impact of AI on job market? | The selected units give a balanced job-market account: displacement and changed exposure, possible new occupations, productivity-led job creation, and risks of greater inequality and reskilling needs. |
| 323 | `active` | `yes` | `yes` | `yes` | What's the interplay between genetics and obesity? | P005-P006/P020/P022 directly quantify genetic susceptibility and explain that obesity risk manifests through interaction between many variants, diet, activity, and the obesogenic environment. |
| 324 | `rejected_by_coverage_auditor` | `no` | `yes` | `no` | What are the various steps involved in wine making? | The full target lists eleven winemaking stages, but the selection stops after pressing at step five and omits malolactic fermentation, aging, blending, clarification, bottling, and bottle aging. |
| 325 | `active` | `yes` | `yes` | `no` | What is the theory of gravity wave detection? | P003/P007 define gravitational waves and P013 describes the interferometer layout, but without P014 the selected evidence never explains that a wave changes mirror spacing and the relative beam paths, which is the core detection mechanism. |
| 326 | `active` | `yes` | `yes` | `yes` | How does photosynthesis work in plants? | P006 identifies inputs and P011-P012 concisely explain the light-dependent production of ATP and Calvin-cycle use of that energy to make glucose while releasing oxygen. |
| 327 | `active` | `yes` | `yes` | `yes` | What are the most profound impacts of the Renaissance period on modern society? | The selection identifies broad intellectual and technical developments, then includes the source's explicit judgments that printing enabled modern culture and Renaissance humanism still underpins modern thought. |
| 328 | `active` | `yes` | `yes` | `no` | What are the cutting-edge advancements in renewable energy technologies? | The target presents several distinct cutting-edge solar technologies, but P004-P005 cover only high-efficiency perovskite cells. That single technology does not satisfy the query's plural request for specific advancements. |
| 329 | `invalid_compactor_constraints` | `no` | `yes` | `no` | How is chocolate made? | The full target explains eight chocolate-making stages. The compacted selection exceeds the frozen character cap and also skips cocoa separation and ingredient blending at steps five and six, so it is neither valid nor complete. |
| 330 | `active` | `yes` | `yes` | `yes` | What were the meteorological conditions leading to the formation of Hurricane Katrina? | P003-P007 directly cover anomalously warm sea-surface temperatures, high mid-level moisture, weak vertical wind shear, and the two precursor disturbances that formed Katrina. |
| 331 | `active` | `yes` | `yes` | `yes` | How are vaccines developed? | P006-P011 provide a coherent high-level development path from research and discovery through preclinical testing, regulatory submission, and phased human clinical development. Detailed phase sample sizes are not required for the general question. |
| 332 | `active` | `yes` | `yes` | `yes` | What is the role of gut bacteria in human health? | The selection directly covers energy harvesting, nutrient digestion, immune development and regulation, pathogen competition, and intestinal barrier protection. |
| 333 | `active` | `yes` | `yes` | `yes` | How does a car's transmission system work? | P003-P004 explain the transmission's functional mechanism: changing the engine-to-wheel gear ratio as speed changes so the engine remains below redline and near its effective RPM band. |
| 334 | `active` | `yes` | `yes` | `yes` | What were the socio-political repercussions of the French Revolution? | P003-P005 list political, legal, social, international, and institutional repercussions from the rights declaration and abolition of monarchy through war, the Terror, the Directory, and Napoleon. |
| 335 | `rejected_by_coverage_auditor` | `no` | `yes` | `no` | What are the processes involved in brewing beer? | The full source explicitly enumerates ten brewing stages, while P001-P002 merely announce the process and name malting. The machine rejection is correct. |
| 336 | `active` | `yes` | `yes` | `yes` | How are black holes formed? | P004/P007 explain gravitational collapse of massive stellar remnants, P010 adds collision formation, and P015 gives a possible merger path for supermassive black holes. |
| 337 | `active` | `yes` | `yes` | `yes` | What is the role of mRNA in protein synthesis? | P003-P004 directly state that mRNA carries DNA information to ribosomes and supplies the sequence used to link tRNA-delivered amino acids into proteins. |
| 338 | `active` | `yes` | `yes` | `yes` | What are the potential benefits and dangers of genetic modification in humans? | P002 supplies the potential disease-cure benefit, while P007-P009/P017/P020 cover immune, cancer, off-target, consent, heritable, and future-generation dangers. |
| 339 | `active` | `yes` | `yes` | `yes` | What is the function of the human immune system? | P001-P005 define protection from pathogens and toxins and explain complementary innate barriers, phagocytes, adaptive recognition, and antibody responses. |
| 340 | `active` | `yes` | `yes` | `yes` | How does the internet work? | The selected units explain packetization, routing and reassembly, standardized protocols, and TCP/IP's roles, which form a sufficient concise account of internet operation. |
| 341 | `active` | `yes` | `yes` | `yes` | What drove the industrial revolution? | P005 identifies trade and business, while P019 supplies agricultural surplus, skills, transport, resources, stable institutions, and capital as facilitating drivers. |
| 342 | `rejected_by_direction_auditor` | `no` | `no` | `no` | What are the implications of blockchain technology? | The complete target is a single promotional statement that blockchain will be transformative and extend beyond finance, but it never states what those broader implications are. |
| 343 | `active` | `yes` | `yes` | `yes` | How is cheese made? | P001-P006 cover milk testing and standardization, pasteurization, cultures, rennet coagulation, curd cutting and whey removal, then pressing, salting, or brining. Later aging is explicitly optional. |
| 344 | `active` | `yes` | `yes` | `yes` | What is the role of AI in healthcare? | P001-P002 list concrete healthcare roles including patient assistance, surgery, drug development, clinical documentation, virtual nursing, administrative automation, dose safety, and surgical support. |
| 345 | `rejected_by_coverage_auditor` | `no` | `yes` | `yes` | What factors led to the American Civil War? | Although P004 ends mid-sentence, it explicitly attributes the war to uncompromising free-versus-slave-state differences; P001-P002 supply the complete linked disputes over national sovereignty and continuation of slavery. |
| 346 | `active` | `yes` | `yes` | `yes` | What is the process of DNA replication? | P001 defines semiconservative DNA doubling and P006/P010/P014 give a coherent high-level account of initiation at origins, polymerase-driven elongation, and termination when templates end or forks meet. |
| 347 | `abstained` | `no` | `no` | `no` | What are the impacts of deforestation on biodiversity? | The target contains only the question as an article title, author/subscription text, and no evidence about any biodiversity impact. |
| 348 | `active` | `yes` | `yes` | `yes` | What is the significance of the Theory of Relativity? | The selected units explain foundational implications such as time dilation and give concrete significance through black-hole prediction, GPS correction, electricity generation, and other observable technologies. |
| 349 | `active` | `yes` | `yes` | `yes` | How does the stock market work? | The selection explains shares and company financing, exchanges, regulated liquidity, shareholder returns, and matching buyer and seller prices through brokers or trading platforms. |
| 350 | `abstained` | `no` | `no` | `no` | What effects does fast food have on the body? | The target is only image attribution and a bibliography of external sources; it contains no actual claim about fast food's effects on the body. |

## Decision

Do not run the v19 answer experiment: at least one frozen selector gate failed. No answer-model call was made for v19.
