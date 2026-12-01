# HT-3 vLLM Concurrency Report

## Configuration

- Model: `qwen3.6-27b`
- Tensor parallel size: 8
- Maximum model length: 262144
- Maximum batched tokens: 131072
- Maximum sequences: 128
- Prompt: official GEO test line 1, 38580 characters and about 8757 input tokens
- Output: 128 tokens per request, temperature 0, thinking disabled

## Results

Every request completed successfully. The concurrency 1-32 runs used 32 total requests per batch. The concurrency 64 and 128 stress runs used 64 and 128 requests respectively so that all available workers were active.

| Concurrency | Requests | Success | Wall time (s) | Mean latency (s) | Output tok/s | Requests/s | Throughput vs c=1 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 32 | 32/32 | 113.70 | 3.55 | 36.03 | 0.2814 | 1.00x |
| 4 | 32 | 32/32 | 54.82 | 6.85 | 74.72 | 0.5837 | 2.07x |
| 8 | 32 | 32/32 | 42.46 | 10.61 | 96.46 | 0.7536 | 2.68x |
| 16 | 32 | 32/32 | 37.05 | 18.51 | 110.55 | 0.8636 | 3.07x |
| 32 | 32 | 32/32 | 34.58 | 34.54 | 118.45 | 0.9254 | 3.29x |
| 64 | 64 | 64/64 | 66.84 | 66.74 | 122.56 | 0.9575 | 3.40x |
| 128 | 128 | 128/128 | 130.23 | 130.01 | 125.81 | 0.9829 | 3.49x |

## Interpretation

Changing `--max-num-seqs` from 1 to 128 made client concurrency effective. Concurrency 16 delivers about 3.07 times serial throughput, and concurrency 32 delivers about 3.29 times serial throughput.

The server approaches saturation around concurrency 32. Raising concurrency from 32 to 64 adds only 3.5% throughput, and raising it from 64 to 128 adds only another 2.7%. Meanwhile, per-request latency grows almost linearly once the server is saturated.

For the full GEO experiment, start with 8 concurrent query workers. One GEO answer request asks for five completions, so eight query workers can create up to roughly 40 active generation sequences during answer phases. If the run remains stable, 12-16 query workers can be tested, but 32 query workers would often create more sequence demand than this benchmark's concurrency-32 row and is unlikely to improve throughput materially.

These measurements use fixed 128-token outputs. GEO optimizer outputs are often much longer, so a short multi-query pilot should be run before launching the entire dataset in parallel.

## Artifacts

- `ht3_vllm_maxseq128_concurrency_benchmark.json`: concurrency 1-32 raw results
- `ht3_vllm_maxseq128_c64_benchmark.json`: concurrency 64 raw results
- `ht3_vllm_maxseq128_c128_benchmark.json`: concurrency 128 raw results
- `benchmark_ht3_vllm_concurrency.py`: benchmark implementation
