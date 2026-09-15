# HT-3 vLLM Concurrency Benchmark

- Model: `qwen3.6-27b`
- Query: mention the names of any 3 famous folklore sports in karnataka state
- Prompt characters: 38580
- Requests per batch: 4
- Maximum output tokens per request: 128
- Thinking disabled; temperature 0

| Concurrency | Success | Wall time (s) | Mean latency (s) | Output tok/s | Requests/s | Speedup vs c=1 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4/4 | 13.92 | 3.48 | 36.78 | 0.2874 | 1.00x |
| 2 | 4/4 | 13.40 | 5.88 | 38.20 | 0.2984 | 1.04x |
| 4 | 4/4 | 13.49 | 8.56 | 37.95 | 0.2965 | 1.03x |

## Interpretation

- Client concurrency did not materially improve throughput. Concurrency 2 and 4 reduced wall time by only 3-4%, which is within normal run-to-run variation.
- Mean request latency increased from 3.48s at concurrency 1 to 8.56s at concurrency 4 because requests waited in the server queue.
- HT-3 vLLM is currently launched with `--max-num-seqs 1`, so it cannot schedule multiple generation sequences concurrently.
- In `official_geo_qwen36_pilot5_diagnostics.jsonl`, the five queries took 2070.849s in total. Unique vLLM API attempts account for 2069.597s (99.94%); all other local GEO and evaluation work accounts for about 1.252s.

The current end-to-end bottleneck is therefore HT-3 model inference. Increasing client concurrency alone cannot accelerate the experiment under the current server configuration.

## Per-request Latency

- Concurrency 1: 3.45s, 3.48s, 3.47s, 3.52s
- Concurrency 2: 3.54s, 6.82s, 6.56s, 6.58s
- Concurrency 4: 10.20s, 3.64s, 13.49s, 6.92s

## Server Configuration

The benchmark was run while HT-3 vLLM was configured with `--max-num-seqs 1`.
