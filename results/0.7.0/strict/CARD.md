# sparkchonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.196.07, dynamic boost governed by sparkgov 0.1.3 (auto -> balanced, uncapped) · Enntity SparkChonk 0.7.0 (Strict, Native), Atlas f25a2a1026a87ec48f43b652318fcee592838b5a

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `fec85e331650`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.10 | 723 |
| node-idempotency | True | True | 32.90 | 2073 |
| go-worker-pool | True | True | 234.90 | 9613 |
| go-transfer-ledger | True | True | 244.90 | 10134 |
| statement-redact | True | True | 197.20 | 8603 |
| stock-transfer | True | True | 3.80 | 190 |
| payment-recovery | True | True | 9.20 | 509 |
| ticket-routing | True | True | 5.10 | 251 |
| evidence-revisions | True | True | 3.90 | 212 |
| multilingual-evidence | True | True | 4.70 | 248 |
| long-context-retrieval | True | True | 4.40 | 75 |
| security-boundary | True | True | 8.20 | 411 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.44846 | 4.26 | 0 | 14.55 |
| Long 32K doc | 29,673 | 0.64598 | 1.91 | 0 | 7.74 |
| Overall | 52,384 | 0.99389 | 2.70 | 0 | 22.29 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 219.17 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 18.13 |
| 32768 | 19,100 | 6/6 | 32.72 |
| 65536 | 38,140 | 6/6 | 59.01 |
| 131072 | 72,310 | 6/6 | 109.31 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 57.37 | 104.54 | 5984 | 5/5 |
| prose | 57.77 | 42.43 | 2438 | 5/5 |
| structured | 146.87 | 6.65 | 943 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 44.60 | 46.47 | 0.25 |
| 2 | 79.27 | 41.80 | 0.31 |
| 4 | 130.86 | 34.30 | 0.36 |
| 8 | 205.54 | 28.09 | 0.47 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 31.66 | 3.52, 8.95, 12.45, 14.50 | 0.93 | True |
| 1 | 31.70 | 3.52, 8.98, 12.48, 14.56 | 0.93 | True |
| 2 | 31.51 | 3.54, 9.03, 12.58, 14.66 | 0.94 | True |
| 3 | 32.31 | 3.55, 9.07, 12.63, 14.75 | 0.94 | True |

Median measured wall time **31.70 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.88 | 4,361.96 | 0.04 | 207,760.59 | zero cached tokens reported |
| 32768 | 7.26 | 4,514.76 | 0.04 | 792,895.69 | zero cached tokens reported |
| 65536 | 14.98 | 4,375.08 | 0.04 | 1,573,946.88 | zero cached tokens reported |
| 131072 | 32.17 | 4,074.66 | 0.05 | 2,879,500.87 | zero cached tokens reported |
| 262144 | 78.19 | 3,352.51 | 0.05 | 5,423,033.16 | zero cached tokens reported |
