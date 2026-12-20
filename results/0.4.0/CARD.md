# sparkchonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.178.04, dynamic boost governed by sparkgov 0.1.3 (auto -> balanced, uncapped) · Enntity SparkChonk 0.4.0 (Spark), Atlas 2e6ff136e58e721b69990ee359589161c744e5e0

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-sparkchonk-040-20261220` · suite `77d28509d085`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.80 | 826 |
| node-idempotency | True | True | 35.00 | 2665 |
| go-worker-pool | True | True | 218.20 | 12319 |
| go-transfer-ledger | True | True | 147.10 | 7592 |
| statement-redact | False | True | 127.40 | 8277 |
| stock-transfer | True | True | 3.80 | 256 |
| payment-recovery | True | True | 6.20 | 422 |
| ticket-routing | True | True | 3.80 | 264 |
| evidence-revisions | True | True | 3.10 | 227 |
| multilingual-evidence | True | True | 3.50 | 254 |
| long-context-retrieval | True | True | 3.40 | 91 |
| security-boundary | True | True | 10.10 | 683 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.46138 | 4.31 | 0 | 12.41 |
| Long 32K doc | 29,673 | 0.64889 | 1.91 | 0 | 5.74 |
| Overall | 52,384 | 1.00114 | 2.72 | 0 | 18.15 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 156.47 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 12.83 |
| 32768 | 19,100 | 6/6 | 22.62 |
| 65536 | 38,140 | 6/6 | 41.82 |
| 131072 | 72,310 | 6/6 | 79.20 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 75.53 | 72.58 | 5445 | 5/5 |
| prose | 72.67 | 29.29 | 2132 | 5/5 |
| structured | 117.99 | 8.17 | 943 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 67.09 | 71.13 | 0.22 |
| 2 | 109.91 | 58.81 | 0.25 |
| 4 | 187.96 | 49.86 | 0.28 |
| 8 | 285.45 | 38.69 | 0.36 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 21.70 | 2.43, 5.35, 7.49, 8.51 | 0.80 | True |
| 1 | 21.57 | 2.44, 10.53, 4.37, 6.51 | 0.80 | True |
| 2 | 21.30 | 2.43, 10.51, 4.36, 6.49 | 0.79 | True |
| 3 | 21.57 | 2.43, 5.36, 9.52, 6.50 | 0.79 | True |

Median measured wall time **21.57 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.30 | 6,286.91 | 0.03 | 322,532.38 | zero cached tokens reported |
| 32768 | 5.03 | 6,512.58 | 0.03 | 1,101,815.74 | zero cached tokens reported |
| 65536 | 10.67 | 6,142.98 | 0.04 | 1,668,899.13 | zero cached tokens reported |
| 131072 | 23.89 | 5,485.49 | 0.05 | 2,724,083.46 | zero cached tokens reported |
| 262144 | 61.66 | 4,251.71 | 0.06 | 4,090,056.64 | zero cached tokens reported |
