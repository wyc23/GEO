# Evolved Prompt v8 Official First-50 Screen

- Dataset: `official_geo_bench_test.jsonl`
- Dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Prompt: `evolved_prompt_v8.md`
- Prompt SHA-256: `8949cb58c8e23c32e20dae7760ac535be768352800722aaaf85e39424ae00ccb`
- Extractor: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Requested lines: `1-50`
- Completed: `50/50`; errors: `0`
- Source field: exact `cleaned_text` supplied to the answer model
- Lexical fallback: disabled
- Repeated verifier calls per gate: `2`; unanimous verdict required; calls use the same model and prompt

## Availability

- Strict active evidence: `18/50`
- Active evidence with a 0.8-1.2x low-relevance length control: `15/18`
- Exact abstentions: `17/50`
- Rejected by evidence verifier: `11/50`
- Verifier disagreement/invalid: `0/50`
- Invalid JSON/schema/constraints/grounding: `4/50`

| Line | Rank | State | Evidence spans | Evidence chars | Low ratio | Query |
|---:|---:|---|---:|---:|---:|---|
| 1 | 4 | `rejected_by_verifier` | 3 | 808 | n/a | mention the names of any 3 famous folklore sports in karnataka state |
| 2 | 5 | `abstained` | 0 | 0 | n/a | who plays jekyll in once upon a time |
| 3 | 2 | `active` | 1 | 115 | 1.00 | who was the aztec ruler when the spanish arrived |
| 4 | 5 | `abstained` | 0 | 0 | n/a | an open-source clone of unix created in the early 1990s |
| 5 | 5 | `active` | 1 | 231 | 0.43 | when is an articulated lorry most likely to jackknife |
| 6 | 4 | `rejected_by_verifier` | 2 | 357 | n/a | how many mla and mp seats in telangana |
| 7 | 2 | `active` | 1 | 304 | 1.00 | does england have the right to bear arms |
| 8 | 5 | `active` | 1 | 144 | 1.00 | who won the champions league final in 2016 |
| 9 | 2 | `abstained` | 0 | 0 | n/a | where do the hearts of palm come from |
| 10 | 5 | `invalid_constraints` | 0 | 0 | n/a | who was involved in the mapp vs ohio case |
| 11 | 1 | `active` | 2 | 221 | 1.10 | did the jacksonville jaguars ever make it to the superbowl |
| 12 | 3 | `active` | 2 | 440 | 1.00 | what is the prince of persia in the bible |
| 13 | 2 | `abstained` | 0 | 0 | n/a | the federal communications commission​ (fcc) controls and​ regulates |
| 14 | 1 | `rejected_by_verifier` | 1 | 186 | n/a | look what you made me do taylor wikipedia |
| 15 | 4 | `invalid_constraints` | 0 | 0 | n/a | list five types of public lands in the united states |
| 16 | 5 | `active` | 1 | 246 | 1.00 | what is the definition of the word hosanna |
| 17 | 3 | `rejected_by_verifier` | 1 | 156 | n/a | who explored waters of cuba the bahamas and hispaniola |
| 18 | 5 | `rejected_by_verifier` | 1 | 88 | n/a | is the movie sandy wexler based on a true story |
| 19 | 2 | `abstained` | 0 | 0 | n/a | romance of the three kingdoms xi power up kit english |
| 20 | 5 | `invalid_constraints` | 0 | 0 | n/a | 2003 world series of poker main event results |
| 21 | 2 | `abstained` | 0 | 0 | n/a | when does elena turn into a vampire in the tv series |
| 22 | 2 | `rejected_by_verifier` | 1 | 97 | n/a | when does the turn of the screw take place |
| 23 | 2 | `rejected_by_verifier` | 1 | 80 | n/a | where does florida natural orange juice come from |
| 24 | 2 | `active` | 1 | 190 | 1.00 | when was the first case of cancer found |
| 25 | 1 | `abstained` | 0 | 0 | n/a | who do the pacers play in the playoffs |
| 26 | 2 | `rejected_by_verifier` | 1 | 87 | n/a | who has the most all star mvp awards |
| 27 | 2 | `abstained` | 0 | 0 | n/a | when does shawn tell juliet he loves her |
| 28 | 2 | `active` | 1 | 97 | 1.00 | when did the movie breakfast club come out |
| 29 | 2 | `active` | 1 | 148 | 1.00 | who played mr. willoughby in sense and sensibility |
| 30 | 4 | `abstained` | 0 | 0 | n/a | the biceps brachii muscle extends the arm at the elbow |
| 31 | 1 | `active` | 1 | 158 | 1.00 | which of the following was true about the great recession of 2008 |
| 32 | 2 | `abstained` | 0 | 0 | n/a | when does the snow melt in north dakota |
| 33 | 5 | `active` | 1 | 123 | 0.00 | who played bubba in the heat of the night |
| 34 | 5 | `abstained` | 0 | 0 | n/a | can you carry a pocket knife in canada |
| 35 | 3 | `abstained` | 0 | 0 | n/a | who lives who dies who tells your atory lyrics |
| 36 | 3 | `active` | 1 | 374 | 1.00 | what does the phrase tippecanoe and tyler too mean |
| 37 | 4 | `active` | 1 | 89 | 1.06 | who played the oldest brother in 7th heaven |
| 38 | 2 | `invalid_constraints` | 0 | 0 | n/a | who benefited from the industrial revolution in britain |
| 39 | 1 | `active` | 1 | 293 | 1.00 | which came first the walking dead comic or show |
| 40 | 1 | `abstained` | 0 | 0 | n/a | who was president when the panama canal was built |
| 41 | 5 | `rejected_by_verifier` | 1 | 305 | n/a | where did they film the theory of everything |
| 42 | 2 | `active` | 1 | 403 | 1.00 | where did the violin get its name from |
| 43 | 4 | `abstained` | 0 | 0 | n/a | how many students audition for laguardia high school |
| 44 | 1 | `active` | 1 | 372 | 0.31 | what are the most common last names in italy |
| 45 | 1 | `abstained` | 0 | 0 | n/a | who plays unis in she's the man |
| 46 | 1 | `rejected_by_verifier` | 1 | 111 | n/a | where was the summer olympics held in 2012 |
| 47 | 1 | `abstained` | 0 | 0 | n/a | the most recent technological change to the u.s. economy was |
| 48 | 2 | `abstained` | 0 | 0 | n/a | where did the jungle book story come from |
| 49 | 1 | `rejected_by_verifier` | 1 | 186 | n/a | when is the fourth movie of the divergent series coming out |
| 50 | 1 | `active` | 1 | 211 | 1.00 | where does the sound come from when you crack your knuckles |
