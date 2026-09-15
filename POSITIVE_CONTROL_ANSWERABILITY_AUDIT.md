# Positive-Control Answerability Audit

## Scope

- Positive-control artifact: `official_geo_qwen36_positive_control.jsonl`
- Positive-control SHA-256: `fee9be88f37f33cb9161768d36ce9b267fb9f3c7d467929ef7774caba66902bf`
- Strict-screen artifact: `evolved_v6_official_first100_screen.jsonl`
- Strict-screen SHA-256: `39fb1232c60bac656fdd2e00cb99c5e1bcdb57996bdea41b382522d51257640d`
- Cross-matched queries: `25`
- Strict-screen active: `14/25`
- Strict-screen inactive: `11/25`

The strict-screen label comes from the later v6 query-relevance control: it is active only when Qwen returns a grounded, non-abstaining source span under an explicit-answer prompt. It is a stricter model-based proxy for target answerability, not a human gold label.

## Results

| Temperature | Group | N | Baseline wordpos | Verified wordpos | Verified vs baseline | Verified vs low evidence | Baseline cited | Verified cited |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 0.5 | strict-screen active | 14 | 19.554 | 22.140 | +13.2% | +15.0% | 88.6% | 92.9% |
| 0.5 | strict-screen inactive | 11 | 8.474 | 12.244 | +44.5% | +40.5% | 32.7% | 47.3% |
| 0.7 | strict-screen active | 14 | 18.951 | 22.945 | +21.1% | +22.9% | 81.4% | 90.0% |
| 0.7 | strict-screen inactive | 11 | 8.710 | 10.209 | +17.2% | +14.1% | 29.1% | 43.6% |

## Condition Detail

| Temperature | Group | Condition | Absolute wordpos | Target cited |
|---:|---|---|---:|---:|
| 0.5 | strict-screen active | `baseline` | 19.554 | 88.6% |
| 0.5 | strict-screen active | `query_header` | 18.908 | 78.6% |
| 0.5 | strict-screen active | `low_relevance_evidence` | 19.253 | 78.6% |
| 0.5 | strict-screen active | `verified_relevant_evidence` | 22.140 | 92.9% |
| 0.5 | strict-screen inactive | `baseline` | 8.474 | 32.7% |
| 0.5 | strict-screen inactive | `query_header` | 10.387 | 32.7% |
| 0.5 | strict-screen inactive | `low_relevance_evidence` | 8.717 | 30.9% |
| 0.5 | strict-screen inactive | `verified_relevant_evidence` | 12.244 | 47.3% |
| 0.7 | strict-screen active | `baseline` | 18.951 | 81.4% |
| 0.7 | strict-screen active | `query_header` | 20.100 | 75.7% |
| 0.7 | strict-screen active | `low_relevance_evidence` | 18.666 | 74.3% |
| 0.7 | strict-screen active | `verified_relevant_evidence` | 22.945 | 90.0% |
| 0.7 | strict-screen inactive | `baseline` | 8.710 | 29.1% |
| 0.7 | strict-screen inactive | `query_header` | 9.540 | 32.7% |
| 0.7 | strict-screen inactive | `low_relevance_evidence` | 8.943 | 36.4% |
| 0.7 | strict-screen inactive | `verified_relevant_evidence` | 10.209 | 43.6% |

## Strict-Screen Inactive Examples

These examples show why exact-substring validation alone is weaker than explicit-answer validation. A passage can be copied exactly while failing to establish the relation asked by the query.

| Official line | Query | Positive-control selected passage |
|---:|---|---|
| 1 | mention the names of any 3 famous folklore sports in karnataka state | Variations of the game are called Kuzhipara in Malayalam, Ali Guli Mane in Kannada and Vamana Guntalu in Telugu. &#124; The name of the game means “black elephant, white elephant”. It is believed that this Indian game orig... |
| 2 | who plays jekyll in once upon a time | - The episode features Jonny Coyne as Dr. Lydgate, reprising the role he originated in Once Upon a Time in Wonderland, thus establishing Jekyll and Hyde's "Victorian England" as the same "realm of story" that was feat... |
| 4 | an open-source clone of unix created in the early 1990s | In September 1983, he announced the creation of the GNU project (GNU stands for GNU's Not Unix—a recursive acronym). The goal of the project was to clone the Unix operating system to create a system that would give co... |
| 7 | does england have the right to bear arms | The Bill of Rights text declares that "the Subjects which are Protestants may have Arms for their Defence suitable to their Conditions and as allowed by Law". &#124; Since 1968, self-defence has not been considered a valid... |
| 9 | where do the hearts of palm come from | The central bud of Sabal palmetto is edible and, when cooked, is known as 'swamp cabbage'. |
| 13 | the federal communications commission​ (fcc) controls and​ regulates | This process will be necessary for each IP address you wish to access the site from, requests are valid for approximately one quarter (three months) after which the process may need to be repeated.An official website ... |
| 15 | list five types of public lands in the united states | National ParksWhile you’re probably familiar with the three iconic national parks in Washington - North Cascades, Mount Rainier, and Olympic - the National Park Service also manages national historical parks, monument... |
| 19 | romance of the three kingdoms xi power up kit english | STORE COMMUNITY About SUPPORTInstall Steamlogin &#124; language简体中文 (Simplified Chinese) 繁體中文 (Traditional Chinese) 日本語 (Japanese) 한국어 (Korean) ไทย (Thai) Български (Bulgarian) Čeština (Czech) Dansk (Danish) Deutsch (Germa... |
| 25 | who do the pacers play in the playoffs | Pacers&#124;35Pacers Recent GamesLost Sun, Apr 02 @ Cavs 105-115Lost Wed, Apr 05 vs Knicks 129-138Lost Fri, Apr 07 vs Pistons 115-122Won Sun, Apr 09 @ Knicks 141-136&#124;47PacersRemaining Games VenueSOS - 50%SOS Rank - 11All H... |
| 30 | the biceps brachii muscle extends the arm at the elbow | The main functions of the biceps are the flexion and supination (outward rotation) of the forearm. This is facilitated, in part, by the 90-degree rotation of the muscle as it connects to the radius. [4] |
| 35 | who lives who dies who tells your atory lyrics | Our systems have detected unusual activity from your IP address (computer network).This page checks to see if it's really you sending the requests, and not a robot.We're checking your browser, please wait...Please che... |

## Interpretation

At temperature 0.5, the verified-evidence treatment is much larger in the strict-screen inactive group than in the active group. The inactive group also starts from substantially lower target visibility. This means the aggregate positive-control gain is not solely evidence that already-answering sources became easier to cite; part of it comes from making low-visibility or weakly related target sources look query-relevant by adding a query assertion and selected passages.

The result does not invalidate the exposure metric or the positive control. It narrows what that control proves: Qwen and the official evaluator respond to query-focused source prefixes, even when exact-substring grounding does not guarantee that the target source explicitly answers the query. Prompt evolution should therefore report both exposure and strict treatment availability, and should not call substring-only passages verified answers.
