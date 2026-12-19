# sparkchonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.178.04, 2,200 MHz house GPU clock ceiling · Enntity SparkChonk 0.3.0 (Spark), Atlas 5623e168eb51617178ca84729aca161b84bc0bb9

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-sparkchonk-030-20261219` · suite `3876718536db`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 16.50 | 1151 |
| node-idempotency | True | True | 38.10 | 2742 |
| go-worker-pool | True | True | 230.90 | 12549 |
| go-transfer-ledger | True | True | 177.50 | 9706 |
| statement-redact | False | True | 171.10 | 10079 |
| stock-transfer | True | True | 3.10 | 197 |
| payment-recovery | True | True | 9.10 | 581 |
| ticket-routing | True | True | 4.00 | 244 |
| evidence-revisions | True | True | 3.80 | 262 |
| multilingual-evidence | True | True | 3.90 | 271 |
| long-context-retrieval | True | True | 3.60 | 90 |
| security-boundary | True | True | 5.90 | 380 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45868 | 4.30 | 0 | 12.73 |
| Long 32K doc | 29,673 | 0.65108 | 1.92 | 0 | 6.01 |
| Overall | 52,384 | 1.00121 | 2.72 | 0 | 18.73 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 162.58 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 13.49 |
| 32768 | 19,100 | 6/6 | 23.85 |
| 65536 | 38,140 | 6/6 | 43.43 |
| 131072 | 72,310 | 6/6 | 81.81 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 70.96 | 71.85 | 5127 | 5/5 |
| prose | 66.64 | 29.62 | 1976 | 5/5 |
| structured | 104.11 | 9.25 | 943 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 62.96 | 66.47 | 0.23 |
| 2 | 103.64 | 54.81 | 0.26 |
| 4 | 166.33 | 43.55 | 0.30 |
| 8 | 240.59 | 32.55 | 0.36 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 23.42 | 2.54, 5.91, 7.82, 7.91 | 1.46 | True |
| 1 | 23.27 | 2.55, 5.89, 7.80, 7.89 | 1.47 | True |
| 2 | 23.55 | 2.55, 5.90, 8.89, 6.80 | 1.45 | True |
| 3 | 23.40 | 2.54, 9.90, 4.90, 6.80 | 1.46 | True |

Median measured wall time **23.40 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.35 | 6,055.74 | 0.03 | 310,244.27 | zero cached tokens reported |
| 32768 | 5.30 | 6,180.86 | 0.03 | 1,002,999.69 | zero cached tokens reported |
| 65536 | 11.13 | 5,889.50 | 0.04 | 1,789,574.29 | zero cached tokens reported |
| 131072 | 24.57 | 5,333.49 | 0.05 | 2,449,989.72 | zero cached tokens reported |
| 262144 | 62.30 | 4,207.63 | 0.08 | 3,333,977.72 | zero cached tokens reported |
