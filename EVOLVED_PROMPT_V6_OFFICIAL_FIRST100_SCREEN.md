# Evolved v6 Official Candidate Screen

- Dataset: `official_geo_bench_test.jsonl`
- Dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Prompt file: `evolved_prompt_v4.md`
- Prompt SHA-256: `43dce1f0c74226c1218b5d241e221d1e889d32a9d088f74ac6cee8c7054f40a4`
- Model: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Requested original lines: `1-100`
- Successful screens: `100/100`
- Errors: `0`

## Treatment Availability

| Method | Method-adherent active | Exact abstention | Invalid grounding |
|---|---:|---:|---:|
| `query_relevance_control` | 54/100 | 37/100 | 9/100 |
| `more_quotes_mine` | 16/100 | 38/100 | 7/100 |
| `stats_optimization_gpt` | 19/100 | 47/100 | 10/100 |

## Selected Quote Development Set

Selection requires both the query-relevance control and Quotations to return a grounded active span. This set estimates treatment-on-the-treated behavior and is not an intention-to-treat benchmark sample.

- Selected: `10/10`
- Dataset: `evolved_v6_quote_strict_active_dev10.jsonl`

| New line | Original line | Query |
|---:|---:|---|
| 1 | 3 | who was the aztec ruler when the spanish arrived |
| 2 | 6 | how many mla and mp seats in telangana |
| 3 | 11 | did the jacksonville jaguars ever make it to the superbowl |
| 4 | 17 | who explored waters of cuba the bahamas and hispaniola |
| 5 | 20 | 2003 world series of poker main event results |
| 6 | 22 | when does the turn of the screw take place |
| 7 | 26 | who has the most all star mvp awards |
| 8 | 28 | when did the movie breakfast club come out |
| 9 | 41 | where did they film the theory of everything |
| 10 | 44 | what are the most common last names in italy |
