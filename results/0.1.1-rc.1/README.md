# SparkChonk 0.1.1-rc.1 on SparkModelBench

[Seven-lane card](CARD.md) · [Result JSON](result.json) · [Leaderboard](https://enntity.github.io/sparkmodelbench/?run=nemochonk-nano-95b-a7b-sparkchonk-011-rc1-rtx-spark-tp1)
· [RigMark ASCII card](rigmark.card.txt) · [RigMark JSON](rigmark.json)

One 128 GB RTX Spark N1X laptop, 96 GiB visible under WSL2, Ubuntu 24.04,
SM121, CUDA 13.4 and TP=1. The run started on December 17, 2026 in
Arizona (December 18 UTC). The runner used the [RC launcher](https://github.com/Enntity/sparkchonk/tree/2b687c802cd2c76ed1bf6311e2f5230d3f22350a),
[Atlas](https://github.com/Enntity/atlas/tree/0e143154bbef734174f620f4f27ad1e9fd406294) and the
[original Nano shards](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/734979ee6f2e51b194a223139ce58b00f7a6dde2).
The HTTP process ran in Spark mode with four lanes, a 270,336-token
context and 16,384-row prefill tiles. Vision was enabled. The suite
sends text only.

## What the speed numbers measure

All 15 generated responses passed RigMark’s basic completion checks.
The median decode rates were **83.36 tok/s for code**, **76.95 for prose**
and **97.00 for structured output**. Each median covers five requests.
The [RigMark card](rigmark.card.txt) describes the decode subprocess.
Its incomplete-suite warning refers to that subprocess alone.
[SparkModelBench](https://github.com/Enntity/sparkmodelbench/tree/6ad5e2af4c72ce3bbcf658da20eaf81f2c8de06a)
runs prefill and concurrency separately.

| Input tokens | Cold tok/s | Cold time to first token | Replay time to first token |
|---:|---:|---:|---:|
| [8,192](prefill-8192.json) | 4,858 | 1.686 s | 28 ms |
| [32,768](prefill-32768.json) | 4,900 | 6.687 s | 35 ms |
| [65,536](prefill-65536.json) | 4,664 | 14.052 s | 38 ms |
| [131,072](prefill-131072.json) | 3,882 | 33.761 s | 54 ms |
| [262,144](prefill-262144.json) | 2,729 | 96.070 s | 84 ms |

Each row shows the median of three cold reads and three immediate
replays. Every cold read reported zero reused tokens. Each replay
reused the prefix up to the last token. The raw token-ID endpoint uses
target-only generation. Chat uses one native MTP proposal with greedy
verification. The [earlier text and vision comparison](../0.1.0/README.md)
uses different inputs, one lane and native timings.

## Quality and concurrency

Nano passed **11 of 12** RigMark Quality tasks. All 12 conversations
finished, and every model ID matched the request. All four coding tasks
passed. On [statement redaction](quality/sparkchonk-nano-statement-redact.json)
the public fixture passed. Both hidden fixtures passed the sender-name
checks but failed to preserve other text. The result counts as a failure.
[All task receipts](quality/) include the model’s tool calls and grader
outcomes.

The staggered field guide sent four requests one second apart. Every
stream delivered 400 tokens in the warmup and three measured rounds.
Median wall time was **26.95 seconds** across the measured rounds.
The longest pause between visible outputs was **6.27 seconds**.

The [simultaneous code sweep](concurrency.json) uses 256 output tokens
per request. Aggregate throughput includes prompt and queue time.
The server has four active lanes. Eight simultaneous requests produced
similar total throughput and a longer wait for the first token.

| Requests | Aggregate tok/s | Per-stream decode tok/s | Median first token |
|---:|---:|---:|---:|
| 1 | 76.63 | 82.132 | 0.235 s |
| 2 | 107.39 | 62.182 | 0.654 s |
| 4 | 153.07 | 44.675 | 0.879 s |
| 8 | 152.52 | 44.455 | 4.200 s |

## Retrieval and prompt probabilities

[Two-hop retrieval](needles.json) scored **24/24**. Each nominal depth
uses a fixed table size. The actual median prompt lengths on Nano were
9,580, 19,100, 38,140 and 72,310 tokens. The largest table is called
128K in the protocol. Exact-length 128K and 256K prefill tests measure
speed separately.

[Prompt scoring](fidelity.json) used the frozen corpus and skipped the
first 32 tokens of each input. All 52,384 scored tokens had finite
log probabilities. The table reports mean negative log-likelihood in
nats per token. Lower values mean the server assigned higher probability
to the observed text.

| Corpus | Scored tokens | NLL |
|---|---:|---:|
| 46 short chunks | 22,711 | 1.508984 |
| Long document, 29,705 input tokens | 29,673 | 0.685436 |
| Combined | 52,384 | 1.042484 |

Spark mode repacks eligible BF16 weights into NVFP4 in memory and uses
the checkpoint’s MXFP4 experts and BF16 KV cache. Echo scores use the
active trunk and full BF16 head, so NLL cannot measure the effect of
two-bit candidate screening on generation. SparkModelBench has
[no frozen reference](https://github.com/Enntity/sparkmodelbench/blob/6ad5e2af4c72ce3bbcf658da20eaf81f2c8de06a/leaderboard/nll_references.json)
for either Nano bucket. The leaderboard marks the comparison incomplete
and assigns its standard 1.8 points per bucket. This first entry has
no other Nano run for a relative speed comparison.

## Reproduce the run

Use the [RC tag](https://github.com/Enntity/sparkchonk/tree/v0.1.1-rc.1)
on an idle Spark with Docker and the [build prerequisites](../../README.md#requirements).
The benchmark uses the loopback HTTP API. The native server and the Docker
quality grader share the host. From the SparkChonk checkout, run

```bash
./start.sh stop
./start.sh --mode spark --port 18893 up --context 270336 --lanes 4 --prefill 16384
./start.sh status
git clone https://github.com/Enntity/sparkmodelbench.git smb
git -C smb checkout --detach 6ad5e2af4c72ce3bbcf658da20eaf81f2c8de06a
git -C smb submodule update --init --recursive
docker build -t rigmark-quality-runtime:0.4 smb/upstream/rigmark-quality/quality_suite
smb/upstream/rigmark/rigmark check
cp results/0.1.1-rc.1/appliance.json appliance.json
```

Update the copy of [appliance.json](appliance.json) with your hardware,
build hash, revisions and traffic. Use a fresh output directory for each run.

```bash
env -u OPENAI_API_KEY python3 smb/run.py \
  --base-url http://127.0.0.1:18893 --model sparkchonk-nano \
  --metadata appliance.json --out scored --effort low \
  --lanes decode prefill c4 quality needles fidelity concurrency
(cd scored && sha256sum --check SHA256SUMS)
./start.sh stop
```

The suite runs [RigMark](https://github.com/alexellis/rigmark/tree/946394fa53db83a6865f6e3ae56594e1c299fb2a)
decode separately with five trials per workload, an 8,192-token cap,
`--skip-prefill --skip-concurrency` and `{"reasoning_effort":"low"}`.
The same suite runs prefill and concurrency in their own lanes. The
staggered field guide requests 400 tokens per stream with `ignore_eos`
and `enable_thinking=false`. Nano closes an empty thinking block for
this request. [RigMark Quality](https://github.com/Enntity/rigmark-quality/tree/452be9d2a9bb19c1085b8048991f6263df9f1b5f)
allows 300 seconds per task and 8,192 tokens per response.
Prompts include fresh salts, so output lengths and timings can vary.

## Verify this copy

Run `sha256sum -c SHA256SUMS` in this directory. The suite generated
[the manifest](SHA256SUMS) for all 28 raw files. The guide, appliance
input and license sit alongside those files. The launcher tag predates
the run. The receipts on `main` refer to the exact tagged build.

RigMark and RigMark Quality are by Alex Ellis, OpenFaaS Ltd
([MIT License](RigMark-LICENSE)). Enntity’s SparkModelBench combines
the upstream workloads with the staggered field guide, two-hop
retrieval and prompt scoring.
