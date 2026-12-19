# sparkchonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.178.04, house protocol with a 2,200 MHz GPU ceiling (peak sampled 2,190 MHz) · Enntity SparkChonk 0.2.0 (Spark), Atlas fe5a81782566ab71680012e521a7d602cdc6bd86

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-sparkchonk-020-20261218` · suite `c4cd32f846c7`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 18.40 | 995 |
| node-idempotency | True | True | 45.00 | 2639 |
| go-worker-pool | True | False | 319.10 | 15125 |
| go-transfer-ledger | True | True | 164.20 | 7938 |
| statement-redact | False | True | 173.10 | 9522 |
| stock-transfer | True | True | 5.20 | 270 |
| payment-recovery | True | True | 10.10 | 530 |
| ticket-routing | True | True | 5.10 | 259 |
| evidence-revisions | True | True | 4.10 | 227 |
| multilingual-evidence | True | True | 5.10 | 275 |
| long-context-retrieval | True | True | 4.00 | 83 |
| security-boundary | True | True | 8.80 | 498 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45212 | 4.27 | 0 | 13.64 |
| Long 32K doc | 29,673 | 0.64620 | 1.91 | 0 | 6.26 |
| Overall | 52,384 | 0.99561 | 2.71 | 0 | 19.90 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 173.76 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 14.50 |
| 32768 | 19,100 | 6/6 | 24.95 |
| 65536 | 38,140 | 6/6 | 45.79 |
| 131072 | 72,310 | 6/6 | 88.52 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 59.06 | 83.51 | 4911 | 5/5 |
| prose | 54.95 | 30.63 | 1655 | 5/5 |
| structured | 68.42 | 13.91 | 937 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 56.93 | 59.99 | 0.24 |
| 2 | 97.02 | 51.45 | 0.28 |
| 4 | 162.26 | 43.34 | 0.32 |
| 8 | 256.62 | 34.55 | 0.40 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 29.79 | 2.69, 15.68, 14.68, 13.68 | 0.53 | True |
| 1 | 29.74 | 2.70, 15.71, 14.71, 13.71 | 0.53 | True |
| 2 | 29.99 | 2.69, 15.69, 14.69, 13.69 | 0.53 | True |
| 3 | 29.78 | 2.69, 15.70, 14.70, 13.70 | 0.53 | True |

Median measured wall time **29.78 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.45 | 5,642.90 | 0.03 | 300,645.92 | zero cached tokens reported |
| 32768 | 5.58 | 5,869.12 | 0.03 | 1,018,272.22 | zero cached tokens reported |
| 65536 | 11.97 | 5,475.82 | 0.04 | 1,564,403.71 | zero cached tokens reported |
| 131072 | 27.36 | 4,790.26 | 0.06 | 2,296,004.34 | zero cached tokens reported |
| 262144 | 86.51 | 3,030.22 | 0.07 | 3,782,796.29 | zero cached tokens reported |
