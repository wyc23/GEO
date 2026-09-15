# HT-3 vLLM Concurrency Benchmark

- Model: `qwen3.6-27b`
- Query: mention the names of any 3 famous folklore sports in karnataka state
- Prompt characters: 38580
- Requests per batch: 128
- Maximum output tokens per request: 128
- Thinking disabled; temperature 0

| Concurrency | Success | Wall time (s) | Mean latency (s) | Output tok/s | Requests/s | Speedup vs c=1 |
|---:|---:|---:|---:|---:|---:|---:|
| 128 | 128/128 | 130.23 | 130.01 | 125.81 | 0.9829 | 1.00x |

## Per-request Latency

- Concurrency 128: 129.78s, 129.85s, 129.85s, 129.84s, 129.84s, 129.84s, 129.84s, 129.84s, 129.84s, 129.84s, 129.86s, 129.86s, 129.86s, 129.84s, 129.84s, 129.90s, 129.90s, 129.90s, 129.90s, 129.90s, 129.90s, 129.90s, 129.90s, 129.90s, 129.89s, 129.90s, 129.92s, 129.89s, 129.89s, 129.95s, 129.89s, 129.95s, 129.95s, 129.95s, 129.96s, 129.95s, 129.95s, 129.95s, 129.96s, 129.94s, 129.95s, 129.95s, 129.95s, 129.95s, 129.95s, 129.99s, 129.99s, 129.99s, 130.00s, 129.99s, 129.99s, 129.99s, 129.99s, 129.99s, 129.99s, 129.99s, 129.99s, 129.99s, 129.99s, 130.02s, 130.06s, 130.03s, 130.03s, 130.06s, 130.03s, 130.05s, 130.03s, 130.03s, 130.03s, 130.03s, 130.05s, 130.03s, 130.05s, 130.05s, 130.05s, 130.07s, 130.07s, 130.07s, 130.07s, 130.07s, 130.07s, 130.07s, 130.07s, 130.07s, 130.06s, 130.06s, 130.06s, 130.08s, 130.06s, 130.06s, 130.10s, 130.10s, 130.10s, 130.10s, 130.10s, 130.10s, 130.10s, 130.09s, 130.09s, 130.09s, 130.09s, 130.09s, 130.09s, 130.11s, 130.09s, 130.12s, 130.12s, 130.12s, 130.12s, 130.12s, 130.12s, 130.12s, 130.11s, 130.11s, 130.11s, 130.11s, 130.11s, 130.11s, 130.11s, 130.14s, 130.13s, 130.13s, 130.14s, 130.13s, 130.13s, 130.13s, 130.13s, 130.13s

## Server Configuration

The benchmark was run while HT-3 vLLM was configured with `--max-num-seqs 128`.

