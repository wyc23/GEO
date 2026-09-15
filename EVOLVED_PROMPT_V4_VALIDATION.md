# GEO Experiment Validation

- Artifact: `evolved_prompt_v4_qwen36_official_first3.jsonl`
- Rows: `3/3`
- Expected sources per row: `5`
- Prompt profile: `refined`
- Optimizer: `qwen3.6-27b`
- Answer model: `qwen3.6-27b`
- Validation: `FAIL`
- Additional retry attempts: `0`
- Optimizer length finishes: `0`
- Answer length finishes: `0`
- Unrecovered optimizer length finishes: `0`
- Unrecovered answer length finishes: `0`

## Method Execution

| Method | No-op | Refusal |
|---|---:|---:|
| `identity` | 3/3 | 0/3 |
| `query_relevance_control` | 0/3 | 0/3 |
| `more_quotes_mine` | 0/3 | 0/3 |
| `stats_optimization_gpt` | 0/3 | 0/3 |

## Errors

- line 1 more_quotes_mine: duplicate answer prompt made another API call
- line 1 more_quotes_mine: answers differ from cached query_relevance_control
- line 1 more_quotes_mine: scores differ from cached query_relevance_control
- line 1 stats_optimization_gpt: duplicate answer prompt made another API call
- line 1 stats_optimization_gpt: answers differ from cached query_relevance_control
- line 1 stats_optimization_gpt: scores differ from cached query_relevance_control
- line 1: answer_api_calls=4 != unique answer prompts=2
- line 1 query_relevance_control: inconsistent abstention marker
- line 1 more_quotes_mine: inconsistent abstention marker
- line 1 stats_optimization_gpt: inconsistent abstention marker
- line 2 more_quotes_mine: duplicate answer prompt made another API call
- line 2 more_quotes_mine: answers differ from cached query_relevance_control
- line 2 more_quotes_mine: scores differ from cached query_relevance_control
- line 2 stats_optimization_gpt: duplicate answer prompt made another API call
- line 2 stats_optimization_gpt: answers differ from cached query_relevance_control
- line 2 stats_optimization_gpt: scores differ from cached query_relevance_control
- line 2: answer_api_calls=4 != unique answer prompts=2
- line 2 query_relevance_control: inconsistent abstention marker
- line 2 more_quotes_mine: inconsistent abstention marker
- line 2 stats_optimization_gpt: inconsistent abstention marker
- line 3 stats_optimization_gpt: duplicate answer prompt made another API call
- line 3 stats_optimization_gpt: answers differ from cached query_relevance_control
- line 3 stats_optimization_gpt: scores differ from cached query_relevance_control
- line 3: answer_api_calls=4 != unique answer prompts=3
