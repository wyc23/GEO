# Evolved Prompt v8 Screen Semantic Audit

## Scope

- Artifact: `evolved_v8_official_first50_screen.jsonl`
- Machine-readable manual labels: `evolved_v8_official_first50_manual_audit.jsonl`
- Dataset: official GEO benchmark lines `1-50`
- Machine screen: `50/50` rows completed, `18` marked active
- Mechanical validation: `EVOLVED_PROMPT_V8_OFFICIAL_FIRST50_SCREEN_VALIDATION.md` passed `2521` checks with `0` failures
- Audit unit: the exact passages shown to the evidence verifier, not the surrounding source page

The mechanical validator proves that the saved prompts, exact-substring grounding,
verifier calls, transformations, and cache inputs are reconstructable. It does not
prove that Qwen3.6's semantic entailment verdict is correct. This report manually
audits the latter for every machine-active row.

## Decision Rule

`accept` requires the selected passage set itself to explicitly identify the query
subject, every material qualifier, and the requested answer relation. A passage is
`reject_strict` when answering requires an omitted heading, unresolved reference,
outside event/date knowledge, or a semantic bridge such as permission implying a
legal right. A rejection here does not necessarily mean that the underlying full
page is wrong; it means the extracted passage failed v8's self-contained evidence
contract.

## Results

| Line | Manual state | Query | Reason |
|---:|---|---|---|
| 3 | `accept` | who was the aztec ruler when the spanish arrived | Explicitly connects the Spanish arrival, the Aztec imperial city, and Moctezuma II. |
| 5 | `reject_strict` | when is an articulated lorry most likely to jackknife | Says `your tractor` and `your trailer` without identifying the vehicle as an articulated lorry; the subject bridge is omitted. |
| 7 | `reject_strict` | does england have the right to bear arms | Describes licensed ownership and bans in the UK; permission or regulation does not explicitly establish whether England has a legal right to bear arms. |
| 8 | `reject_strict` | who won the champions league final in 2016 | Names Real Madrid as winner of `the competition`, but omits both the Champions League final and 2016; the verifier explicitly relied on correspondence to outside context. |
| 11 | `reject_strict` | did the jacksonville jaguars ever make it to the superbowl | Says `Jags` and `Jaguars` without identifying them as Jacksonville; the passage is answer-bearing only with omitted page context. |
| 12 | `accept` | what is the prince of persia in the bible | Explicitly gives the angelic and human-leader interpretations and names Daniel 10. |
| 16 | `accept` | what is the definition of the word hosanna | Directly defines and explains `Hosanna`. |
| 24 | `reject_strict` | when was the first case of cancer found | Mentions that identifying the first case is difficult and then describes Atossa, but never states that Atossa was the first recorded case. |
| 28 | `accept` | when did the movie breakfast club come out | Direct question-answer text gives the release date. |
| 29 | `reject_strict` | who played mr. willoughby in sense and sensibility | The list item names Greg Wise and a 1995 film but omits both the role and title; both occur only in distant page context. |
| 31 | `accept` | which of the following was true about the great recession of 2008 | Explicitly states a concrete consequence of the Great Recession beginning in 2008. |
| 33 | `accept` | who played bubba in the heat of the night | Explicitly states `Alan Autry as Bubba Skinner` and names the show. |
| 36 | `accept` | what does the phrase tippecanoe and tyler too mean | Explicitly identifies the phrase as an 1840 Whig campaign song and explains the two names. |
| 37 | `reject_strict` | who played the oldest brother in 7th heaven | Gives Matt Camden, Barry Watson, and `firstborn`, but does not identify the family or character as belonging to *7th Heaven*. |
| 39 | `accept` | which came first the walking dead comic or show | Explicitly states that the comic existed long before the TV series. |
| 42 | `accept` | where did the violin get its name from | Explicitly derives `violin` from Medieval Latin `vitula`. |
| 44 | `accept` | what are the most common last names in italy | Explicitly labels and lists common Italian surnames for families living in Italy. |
| 50 | `reject_strict` | where does the sound come from when you crack your knuckles | Begins with unresolved `These bubbles`; the selected passage omits what produced the bubbles and therefore is not self-contained under the stated gate. |

## Aggregate

- Machine-active: `18/50`
- Manually accepted among machine-active: `10/18` (`55.6%` precision)
- Strict semantic false positives: `8/18` (`44.4%`)
- Manually accepted intention-to-treat availability: `10/50` (`20.0%`)

This is a precision audit of machine-active rows, not a recall audit of all 32
machine-inactive rows. The `10/50` value is therefore a verified lower bound on
strict treatment availability, not a complete estimate of every answer-bearing
target source in the first 50.

## Implications For v9

1. Repeating the same zero-temperature verifier prompt twice measures stability,
   not independent correctness; both calls made the same eight semantic mistakes.
2. Add an adversarial missing-link judgment that asks specifically about omitted
   subjects, dates, events, legal concepts, and unresolved references.
3. Add deterministic qualifier checks. At minimum, numeric/date tokens present in
   the query must occur in the selected evidence; this would reject line 8 without
   asking another model to infer the event.
4. Allow bounded contiguous context expansion before verification. The full line-8
   source paragraph explicitly names the 2016 UEFA Champions League final, while
   the selected final sentence does not. Expansion must remain exact and capped.
5. Keep machine-gate and human-audited estimates separate in the v8 result report;
   do not retroactively alter the running v8 treatment assignment.
