# sparkchonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.178.04, dynamic boost governed by sparkgov 0.1.3 (auto -> balanced, uncapped) · Enntity SparkChonk 0.4.0 (Strict), Atlas 2e6ff136e58e721b69990ee359589161c744e5e0

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-sparkchonk-040-strict-20261220` · suite `77d28509d085`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.70 | 723 |
| node-idempotency | True | True | 39.80 | 1767 |
| go-worker-pool | False | False | 257.10 | 9229 |
| go-transfer-ledger | True | True | 252.80 | 8445 |
| statement-redact | False | True | 146.60 | 4874 |
| stock-transfer | True | True | 4.70 | 190 |
| payment-recovery | False | True | 18.70 | 780 |
| ticket-routing | True | True | 7.80 | 333 |
| evidence-revisions | True | True | 4.60 | 207 |
| multilingual-evidence | True | True | 5.80 | 248 |
| long-context-retrieval | True | True | 5.40 | 81 |
| security-boundary | True | True | 10.80 | 438 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.44872 | 4.26 | 0 | 14.58 |
| Long 32K doc | 29,673 | 0.64561 | 1.91 | 0 | 7.71 |
| Overall | 52,384 | 0.99380 | 2.70 | 0 | 22.29 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 226.65 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 19.38 |
| 32768 | 19,100 | 6/6 | 33.49 |
| 65536 | 38,140 | 6/6 | 61.26 |
| 131072 | 72,310 | 6/6 | 112.52 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 45.13 | 106.05 | 4774 | 5/5 |
| prose | 42.35 | 60.45 | 2555 | 5/5 |
| structured | 76.15 | 12.65 | 943 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 36.89 | 38.40 | 0.29 |
| 2 | 69.17 | 36.34 | 0.32 |
| 4 | 114.25 | 30.08 | 0.37 |
| 8 | 185.37 | 24.84 | 0.48 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 33.34 | 3.48, 8.78, 12.28, 14.34 | 0.94 | True |
| 1 | 32.76 | 3.47, 8.83, 15.44, 11.35 | 0.94 | True |
| 2 | 33.33 | 3.49, 8.85, 12.34, 14.44 | 0.94 | True |
| 3 | 33.21 | 3.51, 8.88, 12.40, 14.49 | 0.94 | True |

Median measured wall time **33.21 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.87 | 4,371.66 | 0.04 | 182,824.50 | zero cached tokens reported |
| 32768 | 7.25 | 4,522.40 | 0.06 | 527,571.61 | zero cached tokens reported |
| 65536 | 15.04 | 4,357.79 | 0.07 | 949,301.81 | zero cached tokens reported |
| 131072 | 32.63 | 4,016.68 | 0.09 | 1,547,119.92 | zero cached tokens reported |
| 262144 | 86.81 | 3,019.86 | 0.10 | 2,545,532.23 | zero cached tokens reported |
