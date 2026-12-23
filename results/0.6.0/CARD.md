# sparkchonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.196.07, dynamic boost governed by sparkgov 0.1.3 (auto -> balanced, uncapped) · Enntity SparkChonk 0.6.0 (Spark), Atlas 06545bcb34bc974e5fad4f2ee7f09d5ff81c9e99

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `f69e4fda7cc9`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.60 | 983 |
| node-idempotency | True | True | 23.80 | 2159 |
| go-worker-pool | True | True | 246.60 | 16533 |
| go-transfer-ledger | True | True | 134.60 | 8352 |
| statement-redact | False | True | 106.00 | 7492 |
| stock-transfer | True | True | 3.70 | 295 |
| payment-recovery | True | True | 6.40 | 512 |
| ticket-routing | True | True | 3.50 | 248 |
| evidence-revisions | True | True | 2.60 | 217 |
| multilingual-evidence | True | True | 3.00 | 259 |
| long-context-retrieval | True | True | 2.80 | 101 |
| security-boundary | True | True | 6.20 | 468 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.46139 | 4.31 | 0 | 12.29 |
| Long 32K doc | 29,673 | 0.65705 | 1.93 | 0 | 4.53 |
| Overall | 52,384 | 1.00577 | 2.73 | 0 | 16.82 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 119.52 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 10.52 |
| 32768 | 19,100 | 6/6 | 17.76 |
| 65536 | 38,140 | 6/6 | 32.18 |
| 131072 | 72,310 | 6/6 | 59.06 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 87.42 | 47.03 | 4080 | 5/5 |
| prose | 73.22 | 17.10 | 1238 | 5/5 |
| structured | 141.18 | 6.82 | 942 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 71.69 | 76.11 | 0.22 |
| 2 | 121.36 | 67.78 | 0.24 |
| 4 | 199.32 | 52.68 | 0.28 |
| 8 | 300.18 | 39.77 | 0.29 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 16.75 | 1.90, 4.15, 5.28, 5.09 | 1.08 | True |
| 1 | 16.91 | 1.88, 4.11, 5.25, 5.07 | 1.07 | True |
| 2 | 17.11 | 1.88, 4.13, 5.28, 5.09 | 1.08 | True |
| 3 | 16.87 | 1.88, 4.13, 5.27, 5.08 | 1.08 | True |

Median measured wall time **16.91 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.00 | 8,160.43 | 0.02 | 385,687.38 | zero cached tokens reported |
| 32768 | 3.80 | 8,620.03 | 0.03 | 1,199,546.07 | zero cached tokens reported |
| 65536 | 7.79 | 8,414.35 | 0.04 | 1,869,146.08 | zero cached tokens reported |
| 131072 | 16.47 | 7,956.29 | 0.05 | 2,605,080.10 | zero cached tokens reported |
| 262144 | 36.80 | 7,124.13 | 0.07 | 3,642,710.24 | zero cached tokens reported |
