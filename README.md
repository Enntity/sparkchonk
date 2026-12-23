<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<p align="center">
  <img src="docs/assets/banner.png" alt="SparkChonk 0.6.0. Mistral NemoChonk Nano 95B-A7B text and vision on one Spark with Atlas, TP=1. A round orange cat flies through a purple arcade tunnel." width="100%">
</p>

# SparkChonk

**SparkChonk 0.6.0** · [Versioning](docs/VERSIONING.md) · [Strict and Spark modes](docs/MODES.md) · [SparkModelBench (0.6.0)](results/0.6.0/README.md) · [Leaderboard (Spark · Native Strict)](https://enntity.github.io/sparkmodelbench/?run=nemochonk-nano-95b-a7b-sparkchonk-060-dgx-spark-tp1)

Run [Mistral 5 Nano Preview](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview)
with **text and vision on one Spark**. One command starts a local
OpenAI-compatible chat endpoint. Send a photo, compare two images, or run
greedy and lossless sampled (`temperature > 0`) agents across up to 32
concurrent lanes in either **Spark** mode (`95.6` SparkIndex, #1 overall on
NemoChonk-Nano-95B-A7B, with 0-ULP certified LM head and FP8 E4M3 KV) or
**Strict (Native)** mode (`77.0` SparkIndex, unmodified checkpoint precision,
pure BF16 KV, and in-graph Dynamic Beam Tree-MTP). Everything runs on one GPU
through [Atlas](https://github.com/Atlas-Inf/atlas).

Both the default **Spark** (`6.03M` FP8 KV pool tokens) and **Strict (Native)**
(`3.67M` BF16 KV pool tokens) `auto` servers offer a **1,048,576-token window**,
**16 active decode lanes** (configurable up to 32), **32 resident session slots**
(up to 64) sharing one dynamic KV pool, and automatic **Tree-DFlash2**
0.000000-KL lossless speculative decoding for sampled requests
(`temperature > 0`). Use the same `session_id` on each coding turn to
reuse the matching prompt. [Coding sessions](docs/SESSIONS.md) covers memory
sizing, continuous batching and optional NVMe checkpoints.

## SparkModelBench · 0.6.0

Measured on one **NVIDIA DGX Spark** (GB10, driver `580.196.07`, CUDA 13.0)
governed by [`sparkgov 0.1.3`](https://github.com/Enntity/sparkgov) (`--profile auto`
→ `balanced`, uncapped dynamic boost, `0` panics, `0` HW thermal trips). Both
modes ran from the same public binary across all seven SparkModelBench Protocol 3
lanes ([full receipts](results/0.6.0/README.md); `0.5.0` SparkIndex values are
on the current board, where `0.5.0` ran under Protocol 2):

| Workload (1× DGX Spark, TP=1) | 0.5.0 (Strict, Native) | **0.6.0 (Strict, Native)** | 0.5.0 (Spark) | **0.6.0 (Spark)** |
|---|---:|---:|---:|---:|
| SparkIndex (current board) | `75.5` | **`77.0` (🟢 Native)** | `86.9` | **`95.6` (#1 overall)** |
| Prompt NLL, short (46 passages) / 32K | `1.4487` / `0.6456` | **`1.4487` / `0.6456` (exact ref)** | `1.4607` / `0.6511` | **`1.4614` / `0.6571` (green)** |
| RigMark Quality (12 Docker tasks) | `10/12` (`11/12` fin) | **`11/12` (`11/12` fin)** | `10/12` (`12/12` fin) | **`11/12` (`12/12` fin)** |
| Decode, code / prose / structured | `48.3` / `46.0` / `80.2` (`15/15`) | **`52.8` / `47.7` / `79.1` tok/s** (`14/15`) | `76.8` / `65.8` / `120.2` (`15/15`) | **`87.4` / `73.2` / `141.2` tok/s** (`15/15`) |
| Sampled HTTP (`T=1.0, min_p=0.005`, 0 KL, n=1) | `39.6` / `44.5` (`61.9` py_lru) | **`39.4` think / `45.3` no-think** (`56.2` py_lru) | `58.0` / `66.2` (`77.6` sql) | **`65.3` think / `78.4` no-think** (`98.6` py_lru) |
| Staggered four-stream field guide | `32.73 s` (`0.95 s` gap) | **`32.59 s` (`0.95 s` gap)** | `21.74 s` (`0.81 s` gap) | **`16.91 s` (`1.08 s` gap)** |
| Cold prefill, 8K / 32K / 64K | `4,318` / `4,469` / `4,301` | **`4,383` / `4,511` / `4,323`** | `6,365` / `6,560` / `6,173` | **`8,160` / `8,620` / `8,414` tok/s** |
| Cold prefill, 131K / 262K | `4,001` / `3,330` tok/s | **`4,096` / `3,380` tok/s** | `5,520` / `4,303` tok/s | **`7,956` / `7,124` tok/s** |
| RigMark concurrency, C=4 / C=8 | `119.8` / `188.8` tok/s | **`120.5` / `204.6` tok/s** | `187.2` / `276.5` tok/s | **`199.3` / `300.2` tok/s** (`303.9` peak) |
| 2-hop needles (16K–131K) | `24/24` in `223.6 s` | **`24/24` in `224.0 s`** | `24/24` in `156.0 s` | **`24/24` in `119.5 s`** |

**What changed in 0.6.0** ([Atlas #58](https://github.com/Enntity/atlas/pull/58)):
- **16-warp double-buffered `cp.async` WY tensor-core GDP + arbitrary-`m` fused prefill quantization**: fixes the `m % 128 == 0` guard that bypassed fusion on `len - 1` prompt rows (`8191`, `16383`, `32767`), adds zero-output `fuse_ffn_nv4` for all 36 `shared_experts.w1` layers, and raises Spark prefill to `32,768` (`8,192` SRPF quantum) with `NANO_PREFILL_MX=7`. Cold prefill climbs to `8,160 / 8,620 / 8,414 / 7,956 / 7,124 tok/s` (`+28%` to `+66%`), Staggered C4 drops from `21.74 s` to `16.91 s`, and 2-hop needles finish in `119.5 s`.
- **FP8 E4M3 KV cache, u8 rank indexer, and 16-head TC decode MQA (Spark mode)**: cuts Spark KV footprint in half (`768 B/tok`, lifting the `auto` pool to `6.03M` tokens) while keeping Prompt NLL inside the green band (`1.4614` short / `0.6571` 32K) and `24/24` needles. Strict (Native) keeps pure BF16 KV and bit-exact reference NLL.
- **Hardware FP16-MMA NVFP4 decode, 128B-aligned ReLU²-sparse `w2`, and G64 Q2 draft head**: uses SM121 hardware `cvt.rn.f16x2` MMA in tiled GDP decode, 128B full-cache-line 8-row sparse `w2`, zero-SMEM register-ALU G64 Q2 draft head over 196K/131K Tekken CDF vocab, MXFP8 `mtp_layers.0`, ratio-EMA adaptive `K`, and per-lane 3-round hysteresis into `Tree-DFlash2 S=8` on predictable greedy streams. Spark decode jumps to `87.4 / 73.2 / 141.2 tok/s`, C=8 hits `300.2 tok/s`, lossless sampled HTTP reaches `65.3` think / `78.4` no-think (`98.6` py_lru), and Strict (Native) lifts to `52.8` code (`+9.3%`) and `204.6` C=8 (`+8.4%`).

[Full 0.6.0 Spark & Strict receipts](results/0.6.0/README.md) ·
[0.5.0 receipts](results/0.5.0/README.md) ·
[0.4.0 receipts](results/0.4.0/README.md) ·
[0.3.0 receipts](results/0.3.0/README.md) ·
[0.2.0 receipts](results/0.2.0/README.md) ·
[0.2.0-rc.1 RTX Spark notes](results/0.2.0-rc.1/README.md) ·
[0.1.1-rc.1 laptop baseline](results/0.1.1-rc.1/README.md)

## One model, two modes

| Command | What runs |
|---|---|
| `./start.sh` | Default **Spark** mode: `auto` 1M shared FP8 E4M3 KV pool (`6.03M` tok), 16 active lanes, 32 slots |
| `./start.sh --model nano --mode strict` | **Strict (Native)** mode: unmodified checkpoint BF16 + MXFP4 + pure BF16 KV, dual 0-ULP certified exact head, in-graph Dynamic Beam Tree-MTP + lossless Tree-DFlash2 sampled decode, 16 active lanes, 1M window |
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
  NVIDIA DGX Spark (GB10, Ubuntu 24.04, driver 580.196.07, CUDA 13.0) under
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
and the [DFlash2 speculative drafter](https://huggingface.co/TensorFold/NemoChonk-Nano-95B-A7B-DFlash2/tree/58774b4a72a121a0ed1dfdb33de1504649b11a3f)
under `~/models/sparkchonk`, verifies every file by SHA-256 and runs a chat smoke test
before reporting ready. Pass `--no-drafter` (or set `NO_DRAFTER=1`) to skip
downloading or loading the drafter. It binds to `127.0.0.1:8893`. The endpoint has no
authentication. Keep it on loopback.

Copy [.env.example](.env.example) to `.env` to set `MODEL_ROOT`, `MODE`,
`PROFILE`, `PORT`, `SPARKCHONK_DRAFTER`, `NO_DRAFTER` or `CUDA_HOME`. For an existing checkpoint, set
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
a pure BF16 KV cache, dual 0-ULP mathematically certified exact head evaluation
(`433 MiB` AffQ4 for greedy linear MTP + `805 MiB` INT8 for Tree-MTP and sampled
verification), in-graph Dynamic Beam Tree-MTP on built-in `mtp_layers.0` for
greedy C=1, CUDA-graph Tree-DFlash2 (0.000000-KL exact rejection sampling) for
sampled C=1, wide prefill, and 16-lane continuous batching. **Spark is the default.**
It keeps sparse attention, dense FFNs, shared experts, bottlenecks, and
draft-only `mtp_layers.0` in official MXFP8, packs the 32 GDP layers to
MSE-optimal NVFP4 (with 2-term W4A4 on early GDP layers `< 7`, 1-term W4A4 on
deep GDP layers `>= 7`, and hardware FP16-MMA chunk-tiled W4A16 decode), runs
routed experts with hybrid SM121 W4A8 up + W4A4 `down_col` prefill and
128B-aligned ReLU²-sparse `w2_col` decode, stores the shared KV pool in FP8 E4M3
(`768 B/tok`, `6.03M` tokens on `auto`), and uses the same dual 0-ULP certified
LM head and Tree-DFlash2 lossless sampled speculation as Strict mode (set
`NANO_CERT_HEAD=0` for the legacy 2-bit target screen). Both modes leave
checkpoint files unchanged and share the same BF16 vision tower.

## Memory profiles

| `PROFILE` | Lanes | Context per lane | Use |
|---|---:|---:|---|
| `auto` | 16 | 1,048,576 | Default server (`spark` FP8 KV / `strict` BF16 KV, 32 resident slots) |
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

[Atlas source](https://github.com/Enntity/atlas/tree/06545bcb34bc974e5fad4f2ee7f09d5ff81c9e99/crates/spark-runtime/examples/nemochonk)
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
