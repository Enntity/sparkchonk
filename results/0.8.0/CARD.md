# sparkchonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.196.07, dynamic boost governed by sparkgov 0.1.3 (auto -> balanced, uncapped) · Enntity SparkChonk 0.8.0 (Spark), Atlas 25c512e415994fe68c5dfaae94a5889d1e5fd799

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `57ad99037730`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 9.50 | 945 |
| node-idempotency | True | True | 18.20 | 1950 |
| go-worker-pool | True | True | 175.50 | 12764 |
| go-transfer-ledger | True | True | 129.50 | 8339 |
| statement-redact | True | True | 129.30 | 11455 |
| stock-transfer | True | True | 2.10 | 177 |
| payment-recovery | True | True | 4.40 | 423 |
| ticket-routing | True | True | 2.90 | 251 |
| evidence-revisions | True | True | 2.70 | 259 |
| multilingual-evidence | True | True | 2.60 | 253 |
| long-context-retrieval | True | True | 2.30 | 98 |
| security-boundary | True | True | 4.00 | 395 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.46137 | 4.31 | 0 | 11.94 |
| Long 32K doc | 29,673 | 0.65739 | 1.93 | 0 | 3.76 |
| Overall | 52,384 | 1.00596 | 2.73 | 0 | 15.70 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 89.65 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 8.01 |
| 32768 | 19,100 | 6/6 | 13.26 |
| 65536 | 38,140 | 6/6 | 24.19 |
| 131072 | 72,310 | 6/6 | 44.19 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 110.33 | 56.90 | 5968 | 5/5 |
| prose | 114.44 | 18.50 | 2098 | 5/5 |
| structured | 252.66 | 3.89 | 941 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 86.22 | 91.83 | 0.19 |
| 2 | 137.50 | 78.61 | 0.23 |
| 4 | 219.66 | 58.72 | 0.26 |
| 8 | 330.91 | 43.98 | 0.28 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 15.14 | 1.48, 3.04, 4.05, 4.36 | 0.51 | True |
| 1 | 15.03 | 1.46, 2.99, 3.99, 4.28 | 0.51 | True |
| 2 | 15.21 | 1.46, 3.00, 3.98, 4.28 | 0.50 | True |
| 3 | 15.26 | 1.47, 3.01, 4.00, 4.30 | 0.51 | True |

Median measured wall time **15.21 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.75 | 10,877.94 | 0.02 | 437,770.53 | zero cached tokens reported |
| 32768 | 2.81 | 11,646.03 | 0.02 | 1,620,173.05 | zero cached tokens reported |
| 65536 | 5.85 | 11,208.60 | 0.02 | 3,013,980.87 | zero cached tokens reported |
| 131072 | 12.42 | 10,556.93 | 0.02 | 5,378,195.40 | zero cached tokens reported |
| 262144 | 27.99 | 9,365.44 | 0.03 | 9,411,697.12 | zero cached tokens reported |
