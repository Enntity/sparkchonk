<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<p align="center">
  <img src="docs/assets/banner.png" alt="SparkChonk 0.4.0. Mistral NemoChonk Nano 95B-A7B text and vision on one Spark with Atlas, TP=1. A round orange cat flies through a purple arcade tunnel." width="100%">
</p>

# SparkChonk

**SparkChonk 0.4.1** · [Versioning](docs/VERSIONING.md) · [Strict and Spark modes](docs/MODES.md) · [SparkModelBench (0.4.0)](results/0.4.0/README.md) · [Leaderboard (#1 BF16-KV Spark · Native Strict)](https://enntity.github.io/sparkmodelbench/?run=nemochonk-nano-95b-a7b-sparkchonk-040-dgx-spark-tp1)

Run [Mistral 5 Nano Preview](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview)
with **text and vision on one Spark**. One command starts a local
OpenAI-compatible chat endpoint. Send a photo, compare two images, run
greedy or sampled (`temperature > 0`) multi-agent swarms across up to 32
concurrent lanes — in either **Spark** mode (`91.1` SparkIndex, `#1` pure-BF16-KV
and `#1` Quality `11/12` on SparkModelBench) or **Strict (Native)** mode
(unmodified checkpoint precision + pure BF16 KV).
Everything runs on one GPU through [Atlas](https://github.com/Atlas-Inf/atlas).

Both the default **Spark** and **Strict (Native)** `auto` servers offer a
**1,048,576-token window**, **16 active decode lanes** (configurable up to 32)
and **32 resident session slots** (up to 64) sharing one dynamic BF16 KV pool.
Use the same `session_id` on each coding turn to reuse the matching prompt.
[Coding sessions](docs/SESSIONS.md) covers memory sizing, continuous batching
and optional NVMe checkpoints.

## SparkModelBench · 0.4.0

On one **NVIDIA DGX Spark** governed by [`sparkgov 0.1.3`](https://github.com/Enntity/sparkgov)
(`--profile auto` → `balanced`, uncapped dynamic boost: `2,548 MHz` median /
`2,574 MHz` peak Spark, `2,535 MHz` median / `2,554 MHz` peak Strict, `0` panics,
`0` HW thermal trips), SparkChonk `0.4.0` scores **`91.1` SparkIndex** in Spark
mode (**#1 pure-BF16-KV**, **#1 Quality `23.3`** at `11/12`, **20.0/20.0 GREEN
Fidelity**) while raising Strict (Native) decode, prefill, needles, and C4 speeds
from the exact same public binary ([full receipts](results/0.4.0/README.md)):

| Workload (1× DGX Spark, TP=1) | 0.3.0 (Spark, 2,200 MHz) | **0.4.0 (Strict, Native)** | **0.4.0 (Spark)** |
|---|---:|---:|---:|
| SparkIndex (current board) | `88.0` | **`75.2` (🟢 Native)** | **`91.1` (#1 BF16-KV)** |
| Prompt NLL, short (46 passages) / 32K | `1.4587` / `0.6511` | **`1.4487` / `0.6456` (exact ref)** | **`1.4614` / `0.6489` (green)** |
| RigMark Quality (12 Docker tasks) | `11/12` | `9/12` (`11/12` finished) | **`11/12` (`12/12` finished)** |
| Decode, code / prose / structured (15/15 gates) | `71.0` / `66.6` / `104.1` | **`45.1` / `42.4` / `76.2`** | **`75.5` / `72.7` / `118.0` tok/s** |
| Staggered four-stream field guide | `23.40 s` (`1.46 s` gap) | **`33.21 s` (`0.94 s` gap)** | **`21.57 s` (`0.80 s` gap)** |
| Cold prefill, 8K / 32K / 64K | `6,056` / `6,181` / `5,890` | **`4,372` / `4,522` / `4,358`** | **`6,287` / `6,513` / `6,143` tok/s** |
| Cold prefill, 131K / 262K | `5,333` / `4,208` tok/s | **`4,017` / `3,020` tok/s** | **`5,485` / `4,252` tok/s** |
| RigMark concurrency, C=4 / C=8 | `166.3` / `240.6` tok/s | **`114.3` / `185.4` tok/s** | **`188.0` / `285.5` tok/s** |
| 2-hop needles (16K–131K) | `24/24` in `162.6 s` | **`24/24` in `226.7 s`** | **`24/24` in `156.5 s`** |

**What changed in 0.4.1** (patch release over the 0.4.0 baseline above):
- **0-ULP certified INT8 LM head enabled by default in Spark mode** ([Atlas #55](https://github.com/Enntity/atlas/pull/55)): greedy target verification now uses the same mathematically certified INT8-sidecar + Cauchy-Schwarz + BF16-refined LM head as Strict mode (with in-graph exact BF16 overflow fallback), keeping the O(1) top-64 Q2 head for MTP drafting. This eliminates 2-bit Q2 argmax drops that could trigger greedy repetition loops (~0.87 GiB extra VRAM and ~6% decode delta on SparkProbe; set `NANO_CERT_HEAD=0` for legacy Q2 A/B diagnostics).
- **Delimiter-streamed tool calls and truncation safety** ([SparkChonk #3](https://github.com/Enntity/sparkchonk/pull/3)): multi-tool SSE turns stream each validated call as soon as the next `[TOOL_CALLS]` delimiter arrives, and `max_tokens` truncation preserves prior delimited valid calls while dropping incomplete trailing calls without leaking raw Tekken tool JSON into visible `content` (both streaming and non-streaming).

[Full 0.4.0 Spark & Strict receipts](results/0.4.0/README.md) ·
[0.3.0 receipts](results/0.3.0/README.md) ·
[0.2.0 receipts](results/0.2.0/README.md) ·
[0.2.0-rc.1 RTX Spark notes](results/0.2.0-rc.1/README.md) ·
[0.1.1-rc.1 laptop baseline](results/0.1.1-rc.1/README.md)

## One model, two modes

| Command | What runs |
|---|---|
| `./start.sh` | Default **Spark** mode: `auto` 1M shared BF16 KV pool, 16 active lanes, 32 slots |
| `./start.sh --model nano --mode strict` | **Strict (Native)** mode: unmodified checkpoint BF16 + MXFP4 + pure BF16 KV, 0-ULP certified exact head, lossless adaptive MTP-7, 16 active lanes, 1M window |
| `./start.sh --mode spark --profile 16x64k` | 16 decode lanes, up to 65,536 tokens per lane (works in `strict` too) |
| `./start.sh --mode spark --profile 32x32k` | 32 decode lanes, up to 32,768 tokens per lane (works in `strict` too) |
| `./start.sh --mode spark --profile 4x64k` | Four decode lanes, up to 65,536 tokens per lane |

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

- A 128 GB Spark with an idle SM121 GPU, TP=1. We measured this release on
  NVIDIA DGX Spark (GB10, Ubuntu 24.04, driver 580.178.04, CUDA 13.0) under
  [`sparkgov 0.1.3`](https://github.com/Enntity/sparkgov) (`auto` → `balanced`);
  the same recipe automatically sizes the shared BF16 KV pool from free CUDA
  memory on RTX Spark (WSL2) as well.
- Allow about 87 GiB of free CUDA memory for the default 1M server with
  vision. Use a smaller profile if another process holds GPU memory.
  Keep at least 80 GiB free on a Linux filesystem for the checkpoint and build.
- Git, curl, a C/C++ build toolchain, Python 3.12 with venv, Rust via rustup
  (workspace pin 1.93.1) and CUDA 13 with SM121 support.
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

[Strict](docs/MODES.md) keeps every target weight unmodified from the checkpoint
(BF16 dense/GDP/attention/shared/bottlenecks/head + MXFP4 routed experts) with
a pure BF16 KV cache, 0-ULP mathematically certified exact head evaluation,
target-verified lossless adaptive MTP-7, wide prefill, and 16-lane continuous
batching. **Spark is the default.** It keeps sparse attention, dense FFNs,
shared experts, and bottlenecks in official MXFP8, packs the 32 GDP layers and
draft-only MTP layer to MSE-optimal NVFP4 (with 2-term W4A4 on early GDP layers
`< 10`, 1-term W4A4 on deep GDP layers, and 8-warp chunk-tiled W4A16 decode),
runs routed experts with hybrid SM121 W4A8 up + W4A4 `down_col` prefill and
zero-VRAM `w2_col` ReLU²-sparse FC2 decode, and uses the same 0-ULP certified
INT8-sidecar + BF16-refined LM head as Strict mode for greedy target
verification (keeping an O(1) top-64 Q2 head for MTP drafting; set
`NANO_CERT_HEAD=0` for the legacy 2-bit target screen). Both modes leave
checkpoint files unchanged and share the same BF16 vision tower.

## Memory profiles

| `PROFILE` | Lanes | Context per lane | Use |
|---|---:|---:|---|
| `auto` | 16 | 1,048,576 | Default server (`spark` and `strict`), shared BF16 KV pool (32 resident slots) |
| `16x64k` | 16 | 65,536 | High-concurrency 64K coding/agent swarms |
| `32x32k` | 32 | 32,768 | Maximum 32-lane agent swarms |
| `4x64k` | 4 | 65,536 | Compact four-lane server |
| `1x32k` | 1 | 32,768 | Smaller single-lane allocation |
| `1x128k` | 1 | 131,072 | Long documents |
| `1x1m` | 1 | 1,048,576 | Single long conversation |

Each limit includes the prompt, image tokens, reasoning and output.
The maximum applies per request. **Four 1M histories require 45 GiB
of KV alone.** The scheduler admits requests that fit the shared pool
and queues excess work. Check `./start.sh status` for `kv_pool_tokens`.
With `--no-screen` or `--no-mtp`, `auto` falls back to a single 32K lane.
Standalone probes keep their original 32K profile unless they explicitly
exercise the session server. Use `--context`, `--lanes`, `--session-slots` and
`--prefill` after `up` for custom limits.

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

[Atlas source](https://github.com/Enntity/atlas/tree/588aabb2aa91a4683a8a572b8c44c65f61aa4309/crates/spark-runtime/examples/nemochonk)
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
