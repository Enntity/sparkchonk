# sparkchonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.196.07, dynamic boost governed by sparkgov 0.1.3 (auto -> balanced, uncapped) · Enntity SparkChonk 0.5.0 (Strict, Native), Atlas 97a02c302c6ef1cea2610451278aa152488b9710

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `24600f7c33cd`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.00 | 723 |
| node-idempotency | True | True | 35.30 | 1803 |
| go-worker-pool | False | False | 323.40 | 7395 |
| go-transfer-ledger | True | True | 241.30 | 9494 |
| statement-redact | False | True | 140.60 | 5692 |
| stock-transfer | True | True | 4.50 | 190 |
| payment-recovery | True | True | 11.70 | 522 |
| ticket-routing | True | True | 5.50 | 259 |
| evidence-revisions | True | True | 4.00 | 207 |
| multilingual-evidence | True | True | 5.30 | 238 |
| long-context-retrieval | True | True | 4.80 | 81 |
| security-boundary | True | True | 9.70 | 439 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.44872 | 4.26 | 0 | 14.71 |
| Long 32K doc | 29,673 | 0.64561 | 1.91 | 0 | 7.70 |
| Overall | 52,384 | 0.99380 | 2.70 | 0 | 22.41 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 223.60 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 19.19 |
| 32768 | 19,100 | 6/6 | 33.38 |
| 65536 | 38,140 | 6/6 | 60.09 |
| 131072 | 72,310 | 6/6 | 110.94 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 48.30 | 101.89 | 5002 | 5/5 |
| prose | 46.03 | 85.68 | 3932 | 5/5 |
| structured | 80.22 | 12.03 | 943 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 41.59 | 43.56 | 0.30 |
| 2 | 71.78 | 38.26 | 0.32 |
| 4 | 119.77 | 31.90 | 0.36 |
| 8 | 188.81 | 25.27 | 0.49 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 32.53 | 3.52, 8.96, 12.45, 14.54 | 0.94 | True |
| 1 | 32.57 | 3.50, 8.95, 12.47, 14.56 | 0.93 | True |
| 2 | 32.87 | 3.53, 9.01, 12.50, 14.61 | 0.95 | True |
| 3 | 32.73 | 3.54, 16.71, 8.05, 11.59 | 0.95 | True |

Median measured wall time **32.73 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.90 | 4,317.95 | 0.04 | 189,017.07 | zero cached tokens reported |
| 32768 | 7.33 | 4,469.12 | 0.05 | 654,770.71 | zero cached tokens reported |
| 65536 | 15.24 | 4,300.62 | 0.06 | 1,164,049.73 | zero cached tokens reported |
| 131072 | 32.76 | 4,001.35 | 0.07 | 1,741,218.98 | zero cached tokens reported |
| 262144 | 78.72 | 3,330.09 | 0.10 | 2,701,735.58 | zero cached tokens reported |
