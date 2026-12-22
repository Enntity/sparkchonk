# sparkchonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.196.07, dynamic boost governed by sparkgov 0.1.3 (auto -> balanced, uncapped) · Enntity SparkChonk 0.5.0 (Spark), Atlas 97a02c302c6ef1cea2610451278aa152488b9710

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `24600f7c33cd`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 13.70 | 1038 |
| node-idempotency | True | True | 25.80 | 2001 |
| go-worker-pool | True | True | 170.70 | 9484 |
| go-transfer-ledger | True | True | 86.20 | 4595 |
| statement-redact | False | True | 136.00 | 8824 |
| stock-transfer | True | True | 4.00 | 260 |
| payment-recovery | False | True | 9.30 | 616 |
| ticket-routing | True | True | 3.70 | 249 |
| evidence-revisions | True | True | 2.80 | 202 |
| multilingual-evidence | True | True | 3.60 | 254 |
| long-context-retrieval | True | True | 3.40 | 90 |
| security-boundary | True | True | 7.10 | 487 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.46065 | 4.31 | 0 | 12.32 |
| Long 32K doc | 29,673 | 0.65114 | 1.92 | 0 | 5.69 |
| Overall | 52,384 | 1.00210 | 2.72 | 0 | 18.01 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 156.00 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 13.02 |
| 32768 | 19,100 | 6/6 | 22.63 |
| 65536 | 38,140 | 6/6 | 41.43 |
| 131072 | 72,310 | 6/6 | 78.92 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 76.84 | 62.25 | 4818 | 5/5 |
| prose | 65.80 | 25.35 | 1655 | 5/5 |
| structured | 120.16 | 8.03 | 943 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 69.09 | 73.11 | 0.22 |
| 2 | 109.03 | 59.06 | 0.25 |
| 4 | 187.16 | 50.23 | 0.28 |
| 8 | 276.50 | 38.46 | 0.36 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 21.88 | 2.46, 10.65, 4.42, 6.58 | 0.81 | True |
| 1 | 21.93 | 2.45, 5.37, 9.59, 6.53 | 0.81 | True |
| 2 | 21.74 | 2.47, 8.58, 4.43, 8.61 | 0.80 | True |
| 3 | 21.72 | 2.44, 5.37, 9.57, 6.51 | 0.81 | True |

Median measured wall time **21.74 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.29 | 6,365.35 | 0.03 | 329,194.29 | zero cached tokens reported |
| 32768 | 5.00 | 6,559.96 | 0.03 | 1,048,508.90 | zero cached tokens reported |
| 65536 | 10.62 | 6,173.46 | 0.04 | 1,874,331.47 | zero cached tokens reported |
| 131072 | 23.74 | 5,520.24 | 0.05 | 2,530,591.76 | zero cached tokens reported |
| 262144 | 60.93 | 4,302.53 | 0.08 | 3,466,366.94 | zero cached tokens reported |
