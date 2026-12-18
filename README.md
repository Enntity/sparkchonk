<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<p align="center">
  <img src="docs/assets/banner.png" alt="SparkChonk 0.1.0. Mistral NemoChonk Nano 95B-A7B text and vision on one Spark with Atlas, TP=1. A round orange cat flies through a purple arcade tunnel." width="100%">
</p>

# SparkChonk

**SparkChonk 0.2.0-rc.1** · [Versioning](docs/VERSIONING.md) · [Strict and Spark modes](docs/MODES.md) · [SparkModelBench](results/0.1.1-rc.1/README.md) · [Leaderboard](https://enntity.github.io/sparkmodelbench/?run=nemochonk-nano-95b-a7b-sparkchonk-011-rc1-rtx-spark-tp1)

Run [Mistral 5 Nano Preview](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview)
with **text and vision on one Spark**. One command starts a local
OpenAI-compatible chat endpoint. Send a photo, compare two images or stream
text from up to four independent requests. Everything runs on one GPU
through [Atlas](https://github.com/Atlas-Inf/atlas).

The default Spark server offers a **1,048,576-token window**, four
active decode lanes and eight resident prompts sharing one KV pool.
Use the same `session_id` on each coding turn to reuse the matching
prompt. [Coding sessions](docs/SESSIONS.md) covers memory sizing,
continuous batching and optional NVMe checkpoints.

On an **RTX Spark N1X laptop**, Nano found the right fact in **1,048,320
input tokens** while answering a second conversation. The cold read took
18 minutes 23 seconds. Replaying the same prompt took **333 ms** to the
first token and produced the same answer. The server reported a shared
budget of 1,818,624 tokens on that run.

In a [paired comparison with 0.1.1-rc.1](results/0.2.0-rc.1/README.md),
the new default measured **5,021 tok/s at 8K**, **4,972 at 32K** and
**77.52 tok/s for prose decode**. All three medians were within 0.6%
of the prior RC. Each prompt produced identical tokens across the two
builds.

## SparkModelBench · 0.1.1-rc.1

On the same laptop, the earlier 0.1.1-rc.1 build passed **11/12 quality tasks**,
**15/15 decode checks** and **24/24 two-hop retrieval queries** on
[SparkModelBench](results/0.1.1-rc.1/CARD.md). The seven-lane run used
Spark mode and four active lanes. The only failed task was statement
redaction, which changed unrelated text in two hidden fixtures.

| Workload | Median result |
|---|---:|
| Cold prefill, 8K / 32K | 4,858 / 4,900 tok/s |
| Cold prefill, 64K / 128K / 256K | 4,664 / 3,882 / 2,729 tok/s |
| Decode, code / prose / structured | 83.36 / 76.95 / 97.00 tok/s |
| Simultaneous code requests, 4 / 8 | 153.07 / 152.52 aggregate tok/s |
| Staggered four-stream field guide | 26.95 s wall time |
| Prompt NLL, short / long | 1.50898 / 0.68544 nats per token |

[The leaderboard entry](https://enntity.github.io/sparkmodelbench/?run=nemochonk-nano-95b-a7b-sparkchonk-011-rc1-rtx-spark-tp1)
scored **91.9 SparkIndex** at publication. This was the first Nano
entry. Relative speed has no other Nano run to compare against.
Both NLL tests ran, but the board marks the comparison incomplete
because Nano has no frozen reference. [Full results and replay timings](results/0.1.1-rc.1/README.md)
include actual retrieval lengths, all task receipts and reproduction steps.

## One model, two modes

| Command | What runs |
|---|---|
| `./start.sh` | Automatic KV sizing, up to 1M tokens per request in Spark mode |
| `./start.sh --model nano --mode strict` | Checkpoint precision, full vocabulary, no extra target weight quantization |
| `./start.sh --mode spark --profile 4x64k` | Four decode lanes, up to 65,536 tokens per lane |
| `./start.sh --mode spark --profile 1x128k` | One lane with 131,072 tokens |

Run one configuration at a time. Use `./start.sh stop` before switching.
Vision is available in both modes. The first image loads the vision encoder.
Text-only runs leave those weights on disk.

## Quick start

On a Linux Spark with the [requirements below](#requirements), run

```bash
git clone https://github.com/Enntity/sparkchonk.git
cd sparkchonk
./start.sh
./start.sh status
```

Ask about the mascot in this checkout. This example embeds the file in the
request and sends it only to the local server.

```bash
python3 - <<'PY'
import base64, json, pathlib, urllib.request
image = base64.b64encode(pathlib.Path("docs/assets/chonk.png").read_bytes()).decode()
parts = [
    {"type": "image_url", "image_url": {"url": "data:image/png;base64," + image}},
    {"type": "text", "text": "What color is the animal and what animal is it? Be concise."}
]
body = {"model": "sparkchonk-nano", "messages": [{"role": "user", "content": parts}],
        "max_tokens": 256}
url = "http://127.0.0.1:8893/v1/chat/completions"
request = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
with urllib.request.urlopen(request) as response:
    print(json.load(response)["choices"][0]["message"]["content"])
PY
```

On our test run Nano answered **“An orange-and-white cat.”**

## Requirements

- A 128 GB Spark with an idle SM121 GPU, TP=1. We tested an RTX Spark
  N1X laptop running Ubuntu 24.04 under WSL2. The build targets Atlas
  `gb10`. The same recipe sizes the KV pool from free CUDA memory on DGX
  Spark. We have not measured this release on DGX.
- Allow about 87 GiB of free CUDA memory for the default 1M server with
  vision. Use a smaller profile if another process holds GPU memory.
  Keep at least 80 GiB free on a Linux filesystem for the checkpoint and build.
- Git, curl, a C/C++ build toolchain, Python 3.12 with venv, Rust via rustup
  (workspace pin 1.93.1) and CUDA 13 with SM121 support. We used CUDA 13.4.
  Set `CUDA_HOME` if the toolkit is outside `/usr/local/cuda`.

## What `./start.sh` does

The default `up` action fetches and verifies a pinned public Atlas source
tree, builds the native example and installs Python dependencies in
`.work/.venv`. It downloads the original [Mistral checkpoint](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/734979ee6f2e51b194a223139ce58b00f7a6dde2)
under `~/models/sparkchonk`, verifies every file and runs a chat smoke test
before reporting ready. It binds to `127.0.0.1:8893`. The endpoint has no
authentication. Keep it on loopback.

Copy [.env.example](.env.example) to `.env` to set `MODEL_ROOT`, `MODE`,
`PROFILE`, `PORT` or `CUDA_HOME`. For an existing checkpoint, set
`SPARKCHONK_WEIGHTS` to its absolute directory. A file with a mismatched
checksum stops installation and is preserved.

| Command | Purpose |
|---|---|
| `./start.sh --version` | Print the product version, Atlas commit and Git tree |
| `./start.sh build` | Prepare the native runner and Python environment |
| `./start.sh download` / `verify` | Fetch and verify files, or check them offline |
| `./start.sh up` / `status` / `logs` / `stop` | Manage the local server |
| `./start.sh serve` | Run in the foreground after setup |
| `./start.sh ask "Describe it" --image photo.jpg` | Load a separate one-shot process after setup, with the server stopped |

## Use it

```bash
curl -sS -N http://127.0.0.1:8893/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"sparkchonk-nano","stream":true,"max_tokens":256,
       "messages":[{"role":"user","content":"Why does a cat purr?"}]}'
```

Use `GET /health`, `GET /v1/models` and `POST /tokenize` for diagnostics.
Chat accepts text in system, user and assistant messages. A user message
can contain ordered `text` and `image_url` parts. Send up to four inline
PNG, JPEG or WebP data URLs per request, up to 16 megapixels per image,
6 MiB total decoded file bytes and 16 MiB for the entire JSON request.
Remote URLs, local file URLs, animation, video and audio are unsupported. The CLI accepts repeated `--image` paths.

Greedy decoding is the default. Set `reasoning_effort` to `low`, `high`
or `max`. The token budget includes reasoning. Streaming separates
`reasoning` and `content` deltas. Increase `max_tokens` if the answer
gets cut off during reasoning.

## Completions and tools

The server supports raw token-ID completions, prompt logprobs and automatic
function calls. See the [API details](docs/API.md). It accepts integer
seeds for deterministic greedy requests. Tools run in the calling client.

## Strict and Spark modes

[Strict](docs/MODES.md) uses checkpoint BF16 dense projections, native
MXFP4 experts and the full vocabulary. **Spark is the default.** It packs
eligible dense weights into NVFP4 in GPU memory, uses low-precision
prompt operations, screens the vocabulary and verifies native MTP drafts.
Those choices can change the answer. Both modes keep checkpoint files
unchanged and use the same BF16 vision path.

## Memory profiles

| `PROFILE` | Lanes | Context per lane | Use |
|---|---:|---:|---|
| `auto` | 4 | 1,048,576 | Default Spark server, shared token pool |
| `1x32k` | 1 | 32,768 | Smaller allocation, default for Strict |
| `1x128k` | 1 | 131,072 | Long documents |
| `4x64k` | 4 | 65,536 | Concurrent requests in Spark mode |
| `1x1m` | 1 | 1,048,576 | Single long conversation |

Each limit includes the prompt, image tokens, reasoning and output.
The maximum applies per request. **Four 1M histories require 45 GiB
of KV alone.** The scheduler admits requests that fit the shared pool
and queues excess work. Check `./start.sh status` for `kv_pool_tokens`.
In strict mode or with screening or MTP disabled, `auto` selects a
single 32K lane. Standalone probes keep their original 32K profile unless
they explicitly exercise the session server. Use `--context`, `--lanes`,
`--session-slots` and `--prefill` after `up` for custom limits.

## Reproduce our numbers

The [session checks](results/0.2.0-rc.1/README.md) include a paired
comparison with the preceding RC, a full-window test and HTTP checks
for concurrency, tool calls, memory pressure and restart recovery.

Follow the [seven-lane run instructions](results/0.1.1-rc.1/README.md#reproduce-the-run)
to reproduce the 0.1.1-rc.1 leaderboard entry over HTTP.
The commands below cover the earlier engine and vision comparison.

Stop the server before launching any standalone benchmark. From the
prepared checkout run

```bash
./start.sh stop
./start.sh test
./start.sh --mode strict vision
./start.sh --mode spark vision
./start.sh sweep
RIGMARK_PROMPTS=/path/to/prompts.json ./start.sh prose
RIGMARK_PROMPTS=/path/to/prompts.json RESIDENT=1 ./start.sh regression
```

[0.1.0 measurements, commands and hashes](results/0.1.0/README.md) cover
uncached retrieval, full prose and visual checks. The throughput numbers
are single-request engine rates. They include generated reasoning tokens.

## The engine

[Atlas source](https://github.com/Enntity/atlas/tree/ac010411897916d62594626b4c176527347cdd52/crates/spark-runtime/examples/nemochonk)
· [Architecture and container](docs/ENGINE.md) · [Pinned source](install/atlas-source.json)

The Python front end runs Mistral Common and the loopback API. Rust and CUDA
run the text model, the 30-layer Pixtral encoder and image projection.
The source is a standalone Atlas example with its own launcher.

## Credits

Mistral AI and NVIDIA for Nano. [Atlas-Inf](https://github.com/Atlas-Inf/atlas)
for the engine. [SparkQwen](https://github.com/Enntity/sparkqwen),
[SparkGLM](https://github.com/Enntity/sparkglm) and the wider Spark kernel
work for vocabulary screening, prompt processing, vision operations and
memory reuse.

## License

SparkChonk is [AGPL-3.0-only](LICENSE). The checkpoint and tokenizer are
distributed separately under the [Mistral 5 Ecosystem Open-Weight License](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/blob/734979ee6f2e51b194a223139ce58b00f7a6dde2/LICENSE.md).
See [NOTICE](NOTICE).
