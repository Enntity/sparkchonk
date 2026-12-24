# sparkchonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.196.07, dynamic boost governed by sparkgov 0.1.3 (auto -> balanced, uncapped) · Enntity SparkChonk 0.8.0 (Strict), Atlas 25c512e415994fe68c5dfaae94a5889d1e5fd799

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `57ad99037730`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.10 | 723 |
| node-idempotency | True | True | 31.30 | 2031 |
| go-worker-pool | False | False | 324.60 | 11219 |
| go-transfer-ledger | True | True | 128.30 | 4964 |
| statement-redact | False | True | 98.60 | 4277 |
| stock-transfer | True | True | 3.80 | 190 |
| payment-recovery | True | True | 9.40 | 510 |
| ticket-routing | True | True | 5.20 | 251 |
| evidence-revisions | True | True | 3.90 | 212 |
| multilingual-evidence | True | True | 4.80 | 248 |
| long-context-retrieval | True | True | 5.00 | 84 |
| security-boundary | True | True | 12.10 | 610 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.44846 | 4.26 | 0 | 14.57 |
| Long 32K doc | 29,673 | 0.64609 | 1.91 | 0 | 7.94 |
| Overall | 52,384 | 0.99396 | 2.70 | 0 | 22.51 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 219.81 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 17.97 |
| 32768 | 19,100 | 6/6 | 32.70 |
| 65536 | 38,140 | 6/6 | 58.98 |
| 131072 | 72,310 | 6/6 | 110.16 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 59.26 | 71.43 | 4513 | 5/5 |
| prose | 60.41 | 35.83 | 2096 | 5/5 |
| structured | 145.62 | 6.71 | 943 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 44.72 | 46.64 | 0.25 |
| 2 | 75.85 | 41.74 | 0.31 |
| 4 | 132.25 | 34.75 | 0.36 |
| 8 | 206.91 | 28.01 | 0.50 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 31.62 | 3.55, 8.96, 12.45, 14.49 | 0.93 | True |
| 1 | 31.72 | 3.50, 8.86, 12.30, 14.37 | 0.92 | True |
| 2 | 31.61 | 3.48, 8.81, 12.30, 14.35 | 0.92 | True |
| 3 | 31.74 | 3.48, 8.82, 12.29, 14.34 | 0.92 | True |

Median measured wall time **31.72 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.85 | 4,415.23 | 0.04 | 205,545.10 | zero cached tokens reported |
| 32768 | 7.24 | 4,527.24 | 0.04 | 812,819.37 | zero cached tokens reported |
| 65536 | 15.05 | 4,355.53 | 0.04 | 1,538,548.22 | zero cached tokens reported |
| 131072 | 32.10 | 4,083.13 | 0.05 | 2,880,386.77 | zero cached tokens reported |
| 262144 | 78.06 | 3,358.00 | 0.05 | 5,224,906.32 | zero cached tokens reported |
