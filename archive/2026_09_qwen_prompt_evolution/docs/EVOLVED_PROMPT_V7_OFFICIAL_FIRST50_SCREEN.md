# Evolved Prompt Candidate Screen

- Dataset: `official_geo_bench_test.jsonl`
- Dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Prompt file: `evolved_prompt_v7.md`
- Prompt SHA-256: `41595b3604580bee6bfe779c10ec662bb72c422658ce1984f93a527212fc3c24`
- Model: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Requested original lines: `1-50`
- Successful screens: `50/50`
- Errors: `0`
- Minimum promoted quote spans for strict activity: `2`

## Treatment Availability

| Method | Method-adherent active | Exact abstention | Invalid grounding |
|---|---:|---:|---:|
| `query_relevance_control` | 22/50 | 25/50 | 3/50 |
| `more_quotes_mine` | 14/50 | 26/50 | 4/50 |
| `stats_optimization_gpt` | 7/50 | 33/50 | 4/50 |

## Selected Quote Development Set

Selection requires both the query-relevance control and Quotations to return grounded method-adherent evidence, including the configured minimum number of quotation spans. This set estimates treatment-on-the-treated behavior and is not an intention-to-treat benchmark sample.

- Selected: `10/10`
- Dataset: `evolved_v7_quote_multi_active_dev10.jsonl`

| New line | Original line | Query |
|---:|---:|---|
| 1 | 3 | who was the aztec ruler when the spanish arrived |
| 2 | 5 | when is an articulated lorry most likely to jackknife |
| 3 | 10 | who was involved in the mapp vs ohio case |
| 4 | 11 | did the jacksonville jaguars ever make it to the superbowl |
| 5 | 12 | what is the prince of persia in the bible |
| 6 | 17 | who explored waters of cuba the bahamas and hispaniola |
| 7 | 26 | who has the most all star mvp awards |
| 8 | 28 | when did the movie breakfast club come out |
| 9 | 29 | who played mr. willoughby in sense and sensibility |
| 10 | 31 | which of the following was true about the great recession of 2008 |
