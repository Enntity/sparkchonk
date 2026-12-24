# sparkchonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.196.07, dynamic boost governed by sparkgov 0.1.3 (auto -> balanced, uncapped) · Enntity SparkChonk 0.7.0 (Spark), Atlas f25a2a1026a87ec48f43b652318fcee592838b5a

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `fec85e331650`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.30 | 1235 |
| node-idempotency | True | True | 16.00 | 1930 |
| go-worker-pool | True | True | 187.20 | 13946 |
| go-transfer-ledger | True | True | 78.30 | 5250 |
| statement-redact | True | True | 92.20 | 7421 |
| stock-transfer | True | True | 2.30 | 189 |
| payment-recovery | True | True | 6.90 | 648 |
| ticket-routing | True | True | 3.10 | 262 |
| evidence-revisions | True | True | 2.70 | 245 |
| multilingual-evidence | True | True | 2.50 | 243 |
| long-context-retrieval | True | True | 2.50 | 85 |
| security-boundary | True | True | 4.50 | 415 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45973 | 4.30 | 0 | 11.86 |
| Long 32K doc | 29,673 | 0.65813 | 1.93 | 0 | 4.05 |
| Overall | 52,384 | 1.00566 | 2.73 | 0 | 15.91 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 101.54 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 8.58 |
| 32768 | 19,100 | 6/6 | 15.15 |
| 65536 | 38,140 | 6/6 | 27.54 |
| 131072 | 72,310 | 6/6 | 50.27 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 112.37 | 42.58 | 4852 | 5/5 |
| prose | 113.10 | 18.46 | 2069 | 5/5 |
| structured | 252.54 | 3.90 | 941 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 88.35 | 94.18 | 0.19 |
| 2 | 135.91 | 74.73 | 0.24 |
| 4 | 219.89 | 58.77 | 0.26 |
| 8 | 330.43 | 43.91 | 0.27 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 15.98 | 1.65, 3.43, 4.60, 5.00 | 0.55 | True |
| 1 | 16.02 | 1.65, 3.43, 4.60, 5.00 | 0.55 | True |
| 2 | 16.04 | 1.65, 3.42, 4.59, 4.99 | 0.55 | True |
| 3 | 15.88 | 1.65, 3.43, 4.59, 4.99 | 0.55 | True |

Median measured wall time **16.02 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.88 | 9,350.27 | 0.02 | 428,474.29 | zero cached tokens reported |
| 32768 | 3.33 | 9,838.60 | 0.02 | 1,696,066.25 | zero cached tokens reported |
| 65536 | 6.84 | 9,580.61 | 0.02 | 2,947,690.37 | zero cached tokens reported |
| 131072 | 14.23 | 9,209.83 | 0.02 | 5,594,434.25 | zero cached tokens reported |
| 262144 | 31.44 | 8,337.80 | 0.03 | 8,642,489.78 | zero cached tokens reported |
