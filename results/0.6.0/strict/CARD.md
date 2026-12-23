# sparkchonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.196.07, dynamic boost governed by sparkgov 0.1.3 (auto -> balanced, uncapped) · Enntity SparkChonk 0.6.0 (Strict, Native), Atlas 06545bcb34bc974e5fad4f2ee7f09d5ff81c9e99

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `f69e4fda7cc9`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 13.70 | 723 |
| node-idempotency | True | True | 35.30 | 2073 |
| go-worker-pool | True | False | 320.30 | 10247 |
| go-transfer-ledger | True | True | 191.60 | 8252 |
| statement-redact | False | True | 215.70 | 9183 |
| stock-transfer | True | True | 4.50 | 190 |
| payment-recovery | True | True | 15.30 | 744 |
| ticket-routing | True | True | 5.50 | 259 |
| evidence-revisions | True | True | 4.10 | 207 |
| multilingual-evidence | True | True | 5.30 | 248 |
| long-context-retrieval | True | True | 4.70 | 81 |
| security-boundary | True | True | 13.60 | 625 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.44872 | 4.26 | 0 | 14.61 |
| Long 32K doc | 29,673 | 0.64561 | 1.91 | 0 | 7.72 |
| Overall | 52,384 | 0.99380 | 2.70 | 0 | 22.32 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 223.98 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 19.23 |
| 32768 | 19,100 | 6/6 | 33.21 |
| 65536 | 38,140 | 6/6 | 60.11 |
| 131072 | 72,310 | 6/6 | 111.43 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 52.81 | 90.08 | 4742 | 4/5 |
| prose | 47.71 | 47.70 | 2274 | 5/5 |
| structured | 79.07 | 12.20 | 943 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 43.10 | 45.22 | 0.30 |
| 2 | 73.66 | 39.51 | 0.32 |
| 4 | 120.45 | 32.08 | 0.36 |
| 8 | 204.65 | 27.11 | 0.48 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 32.59 | 3.52, 9.03, 12.54, 14.64 | 0.94 | True |
| 1 | 32.60 | 3.53, 9.03, 12.53, 14.62 | 0.95 | True |
| 2 | 32.59 | 3.49, 8.96, 12.45, 14.53 | 0.95 | True |
| 3 | 32.39 | 3.51, 8.98, 12.47, 14.54 | 0.94 | True |

Median measured wall time **32.59 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.87 | 4,382.83 | 0.04 | 192,273.39 | zero cached tokens reported |
| 32768 | 7.26 | 4,511.42 | 0.05 | 662,809.98 | zero cached tokens reported |
| 65536 | 15.16 | 4,323.09 | 0.06 | 1,185,528.22 | zero cached tokens reported |
| 131072 | 32.00 | 4,095.78 | 0.07 | 1,825,718.74 | zero cached tokens reported |
| 262144 | 77.55 | 3,380.20 | 0.10 | 2,649,096.57 | zero cached tokens reported |
