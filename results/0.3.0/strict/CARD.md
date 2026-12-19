# sparkchonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.178.04, 2,200 MHz house GPU clock ceiling · Enntity SparkChonk 0.3.0 (Strict), Atlas 5623e168eb51617178ca84729aca161b84bc0bb9

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-sparkchonk-030-strict-20261219` · suite `3876718536db`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 16.40 | 751 |
| node-idempotency | True | True | 38.50 | 1715 |
| go-worker-pool | True | False | 324.50 | 11407 |
| go-transfer-ledger | True | True | 184.00 | 5757 |
| statement-redact | False | True | 254.80 | 9758 |
| stock-transfer | True | True | 4.80 | 190 |
| payment-recovery | True | True | 14.90 | 578 |
| ticket-routing | True | True | 6.30 | 259 |
| evidence-revisions | True | True | 4.80 | 213 |
| multilingual-evidence | True | True | 5.50 | 242 |
| long-context-retrieval | True | True | 5.30 | 81 |
| security-boundary | True | True | 11.80 | 448 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.44872 | 4.26 | 0 | 16.47 |
| Long 32K doc | 29,673 | 0.64561 | 1.91 | 0 | 8.22 |
| Overall | 52,384 | 0.99380 | 2.70 | 0 | 24.68 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 239.43 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 20.79 |
| 32768 | 19,100 | 6/6 | 35.91 |
| 65536 | 38,140 | 6/6 | 64.63 |
| 131072 | 72,310 | 6/6 | 118.10 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 43.78 | 143.87 | 6315 | 5/5 |
| prose | 40.38 | 53.09 | 2142 | 5/5 |
| structured | 69.68 | 13.82 | 943 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 36.49 | 38.23 | 0.33 |
| 2 | 63.59 | 33.97 | 0.36 |
| 4 | 112.95 | 29.84 | 0.41 |
| 8 | 192.06 | 25.44 | 0.51 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 34.22 | 3.75, 9.48, 13.48, 13.62 | 1.71 | True |
| 1 | 35.00 | 3.76, 9.46, 13.45, 13.60 | 1.70 | True |
| 2 | 34.61 | 3.76, 14.46, 14.60, 7.47 | 1.71 | True |
| 3 | 34.53 | 3.75, 14.45, 14.60, 7.46 | 1.70 | True |

Median measured wall time **34.61 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.01 | 4,073.25 | 0.05 | 179,275.63 | zero cached tokens reported |
| 32768 | 7.73 | 4,238.45 | 0.05 | 630,614.68 | zero cached tokens reported |
| 65536 | 15.91 | 4,118.42 | 0.06 | 1,071,812.90 | zero cached tokens reported |
| 131072 | 34.14 | 3,839.49 | 0.07 | 1,858,860.90 | zero cached tokens reported |
| 262144 | 82.04 | 3,195.21 | 0.09 | 2,776,566.79 | zero cached tokens reported |
