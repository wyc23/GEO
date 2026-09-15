# HT-3 vLLM Concurrency Benchmark

- Model: `qwen3.6-27b`
- Query: mention the names of any 3 famous folklore sports in karnataka state
- Prompt characters: 38580
- Requests per batch: 32
- Maximum output tokens per request: 128
- Thinking disabled; temperature 0

| Concurrency | Success | Wall time (s) | Mean latency (s) | Output tok/s | Requests/s | Speedup vs c=1 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 32/32 | 113.70 | 3.55 | 36.03 | 0.2814 | 1.00x |
| 4 | 32/32 | 54.82 | 6.85 | 74.72 | 0.5837 | 2.07x |
| 8 | 32/32 | 42.46 | 10.61 | 96.46 | 0.7536 | 2.68x |
| 16 | 32/32 | 37.05 | 18.51 | 110.55 | 0.8636 | 3.07x |
| 32 | 32/32 | 34.58 | 34.54 | 118.45 | 0.9254 | 3.29x |

## Per-request Latency

- Concurrency 1: 3.63s, 3.58s, 3.55s, 3.56s, 3.54s, 3.56s, 3.56s, 3.57s, 3.54s, 3.53s, 3.51s, 3.52s, 3.65s, 3.55s, 3.53s, 3.55s, 3.56s, 3.53s, 3.56s, 3.56s, 3.56s, 3.57s, 3.53s, 3.56s, 3.50s, 3.55s, 3.59s, 3.56s, 3.54s, 3.54s, 3.57s, 3.51s
- Concurrency 4: 7.56s, 7.60s, 7.58s, 7.58s, 6.88s, 6.86s, 6.82s, 6.84s, 6.75s, 6.74s, 6.74s, 6.74s, 6.76s, 6.76s, 6.76s, 6.76s, 6.72s, 6.71s, 6.71s, 6.71s, 6.73s, 6.74s, 6.73s, 6.73s, 6.71s, 6.71s, 6.71s, 6.71s, 6.71s, 6.71s, 6.71s, 6.71s
- Concurrency 8: 10.73s, 10.69s, 10.74s, 10.73s, 10.73s, 10.72s, 10.73s, 10.73s, 10.54s, 10.54s, 10.53s, 10.54s, 10.54s, 10.52s, 10.52s, 10.54s, 10.61s, 10.59s, 10.58s, 10.55s, 10.58s, 10.58s, 10.57s, 10.58s, 10.61s, 10.61s, 10.61s, 10.60s, 10.61s, 10.60s, 10.60s, 10.60s
- Concurrency 16: 18.60s, 18.56s, 18.60s, 18.60s, 18.59s, 18.59s, 18.59s, 18.59s, 18.59s, 18.59s, 18.59s, 18.59s, 18.59s, 18.59s, 18.59s, 18.66s, 18.44s, 18.44s, 18.44s, 18.44s, 18.43s, 18.44s, 18.44s, 18.44s, 18.43s, 18.43s, 18.43s, 18.43s, 18.43s, 18.43s, 18.43s, 18.38s
- Concurrency 32: 34.54s, 34.49s, 34.53s, 34.53s, 34.53s, 34.53s, 34.53s, 34.53s, 34.53s, 34.53s, 34.56s, 34.55s, 34.55s, 34.52s, 34.56s, 34.55s, 34.56s, 34.55s, 34.55s, 34.56s, 34.55s, 34.56s, 34.55s, 34.56s, 34.55s, 34.55s, 34.55s, 34.55s, 34.55s, 34.55s, 34.55s, 34.55s

## Server Configuration

The benchmark was run while HT-3 vLLM was configured with `--max-num-seqs 128`.

