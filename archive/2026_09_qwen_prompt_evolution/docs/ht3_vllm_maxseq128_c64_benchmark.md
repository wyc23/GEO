# HT-3 vLLM Concurrency Benchmark

- Model: `qwen3.6-27b`
- Query: mention the names of any 3 famous folklore sports in karnataka state
- Prompt characters: 38580
- Requests per batch: 64
- Maximum output tokens per request: 128
- Thinking disabled; temperature 0

| Concurrency | Success | Wall time (s) | Mean latency (s) | Output tok/s | Requests/s | Speedup vs c=1 |
|---:|---:|---:|---:|---:|---:|---:|
| 64 | 64/64 | 66.84 | 66.74 | 122.56 | 0.9575 | 1.00x |

## Per-request Latency

- Concurrency 64: 66.64s, 66.69s, 66.69s, 66.71s, 66.69s, 66.69s, 66.71s, 66.69s, 66.69s, 66.69s, 66.69s, 66.68s, 66.68s, 66.70s, 66.70s, 66.72s, 66.72s, 66.72s, 66.72s, 66.72s, 66.73s, 66.72s, 66.72s, 66.72s, 66.72s, 66.72s, 66.72s, 66.72s, 66.72s, 66.72s, 66.77s, 66.75s, 66.77s, 66.77s, 66.77s, 66.75s, 66.77s, 66.76s, 66.74s, 66.76s, 66.76s, 66.74s, 66.74s, 66.74s, 66.76s, 66.78s, 66.78s, 66.77s, 66.77s, 66.78s, 66.78s, 66.76s, 66.77s, 66.77s, 66.77s, 66.77s, 66.77s, 66.77s, 66.77s, 66.77s, 66.77s, 66.77s, 66.77s, 66.78s

## Server Configuration

The benchmark was run while HT-3 vLLM was configured with `--max-num-seqs 128`.

