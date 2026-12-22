<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<p align="center">
  <img src="docs/assets/banner.png" alt="SparkChonk 0.5.0. Mistral NemoChonk Nano 95B-A7B text and vision on one Spark with Atlas, TP=1. A round orange cat flies through a purple arcade tunnel." width="100%">
</p>

# SparkChonk

**SparkChonk 0.5.0** · [Versioning](docs/VERSIONING.md) · [Strict and Spark modes](docs/MODES.md) · [SparkModelBench (0.5.0)](results/0.5.0/README.md) · [Leaderboard (Spark · Native Strict)](https://enntity.github.io/sparkmodelbench/?run=nemochonk-nano-95b-a7b-sparkchonk-050-dgx-spark-tp1)

Run [Mistral 5 Nano Preview](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview)
with **text and vision on one Spark**. One command starts a local
OpenAI-compatible chat endpoint. Send a photo, compare two images, or run
greedy and lossless sampled (`temperature > 0`) agents across up to 32
concurrent lanes in either **Spark** mode (`88.2` SparkIndex with 0-ULP
certified LM head and pure BF16 KV) or **Strict (Native)** mode (`76.9`
SparkIndex, unmodified checkpoint precision, pure BF16 KV, and in-graph
Dynamic Beam Tree-MTP). Everything runs on one GPU through
[Atlas](https://github.com/Atlas-Inf/atlas).

Both the default **Spark** and **Strict (Native)** `auto` servers offer a
**1,048,576-token window**, **16 active decode lanes** (configurable up to 32),
**32 resident session slots** (up to 64) sharing one dynamic BF16 KV pool, and
automatic **Tree-DFlash2** 0.000000-KL lossless speculative decoding for sampled
requests (`temperature > 0`). Use the same `session_id` on each coding turn to
reuse the matching prompt. [Coding sessions](docs/SESSIONS.md) covers memory
sizing, continuous batching and optional NVMe checkpoints.

## SparkModelBench · 0.5.0

Measured on one **NVIDIA DGX Spark** (GB10, driver `580.196.07`, CUDA 13.0)
governed by [`sparkgov 0.1.3`](https://github.com/Enntity/sparkgov) (`--profile auto`
→ `balanced`, uncapped dynamic boost, `0` panics, `0` HW thermal trips). Both
modes ran from the same public binary across all seven SparkModelBench lanes
([full receipts](results/0.5.0/README.md)):

| Workload (1× DGX Spark, TP=1) | 0.4.0 (Strict, Native) | **0.5.0 (Strict, Native)** | 0.4.0 (Spark) | **0.5.0 (Spark)** |
|---|---:|---:|---:|---:|
| SparkIndex (current board) | `74.4` | **`76.9` (🟢 Native)** | `90.3` | **`88.2` (0-ULP head, BF16 KV)** |
| Prompt NLL, short (46 passages) / 32K | `1.4487` / `0.6456` | **`1.4487` / `0.6456` (exact ref)** | `1.4614` / `0.6489` | **`1.4607` / `0.6511` (green)** |
| RigMark Quality (12 Docker tasks) | `9/12` (`11/12` fin) | **`10/12` (`11/12` fin)** | `11/12` (`12/12` fin) | **`10/12` (`12/12` fin)** |
| Decode, code / prose / structured (15/15 gates) | `45.1` / `42.4` / `76.2` | **`48.3` / `46.0` / `80.2` tok/s** | `75.5` / `72.7` / `118.0` | **`76.8` / `65.8` / `120.2` tok/s** |
| Sampled HTTP (`T=1.0, min_p=0.005`, 0 KL, n=1) | ~`21` tok/s (unspec.) | **`39.6` think / `44.5` no-think** (`61.9` py_lru) | ~`38` tok/s (unspec.) | **`58.0` think / `66.2` no-think** (`77.6` sql) |
| Staggered four-stream field guide | `33.21 s` (`0.94 s` gap) | **`32.73 s` (`0.95 s` gap)** | `21.57 s` (`0.80 s` gap) | **`21.74 s` (`0.81 s` gap)** |
| Cold prefill, 8K / 32K / 64K | `4,372` / `4,522` / `4,358` | **`4,318` / `4,469` / `4,301`** | `6,287` / `6,513` / `6,143` | **`6,365` / `6,560` / `6,173` tok/s** |
| Cold prefill, 131K / 262K | `4,017` / `3,020` tok/s | **`4,001` / `3,330` tok/s** | `5,485` / `4,252` tok/s | **`5,520` / `4,303` tok/s** |
| RigMark concurrency, C=4 / C=8 | `114.3` / `185.4` tok/s | **`119.8` / `188.8` tok/s** | `188.0` / `285.5` tok/s | **`187.2` / `276.5` tok/s** (`300.3` peak) |
| 2-hop needles (16K–131K) | `24/24` in `226.7 s` | **`24/24` in `223.6 s`** | `24/24` in `156.5 s` | **`24/24` in `156.0 s`** |

**What changed in 0.5.0**:
- **0.000000-KL lossless Tree-DFlash2 speculative decoding for sampled chat** ([Atlas #56](https://github.com/Enntity/atlas/pull/56)): automatically fetches and verifies [`TensorFold/NemoChonk-Nano-95B-A7B-DFlash2`](https://huggingface.co/TensorFold/NemoChonk-Nano-95B-A7B-DFlash2) (`58774b4a72a1`), running a CUDA-graph 5-layer MSE-NVFP4 drafter with 12-warp SMEM-tiled Flash-GQA, 128K full-ASCII AffQ4 shortlist head, and exact FP64 stochastic tree rejection sampling (`S=6, tau=1.55`). Single-request sampled decode (`T=1.0, min_p=0.005`) jumps from ~`38` to `58–78 tok/s` in Spark mode and from ~`21` to `40–62 tok/s` in Strict Native mode. Pass `--no-drafter` or `NO_DRAFTER=1` to run without it.
- **In-graph Dynamic Beam Tree-MTP for Strict (Native) greedy decode** ([Atlas #57](https://github.com/Enntity/atlas/pull/57)): extracts top-4 calibrated probabilities from `mtp_layers.0`, dynamically expands top-2 beams on device, and switches adaptively between `(B=2, D=3, S=8)` and `(B=1, D=7, S=8)` inside captured CUDA graphs. Strict (Native) decode improves by `+7.0%` code (`48.30`), `+8.7%` prose (`46.03`), and `+5.3%` structured (`80.22`) with zero external weights.
- **Dual 0-ULP certified LM head (`cert_q4` + `cert_int8`)** ([Atlas #57](https://github.com/Enntity/atlas/pull/57)): greedy linear MTP (C1/C2/C4/C8) uses the `433 MiB` block-64 AffQ4 sidecar (`-1.36 ms/round`), while `tree_mode` and sampled verification use the companion `805 MiB` INT8 sidecar (`0.0%` overflow fallback). Spark mode keeps the 0-ULP certified head enabled by default (carrying forward `0.4.1`; `0.5.0` Spark scores `88.2` vs `0.4.0`'s `90.3` mainly from `payment-recovery` moving `10/12` vs `11/12` on the exact head path, while beating `0.4.0` on code, structured, prefill, and needles).

[Full 0.5.0 Spark & Strict receipts](results/0.5.0/README.md) ·
[0.4.0 receipts](results/0.4.0/README.md) ·
[0.3.0 receipts](results/0.3.0/README.md) ·
[0.2.0 receipts](results/0.2.0/README.md) ·
[0.2.0-rc.1 RTX Spark notes](results/0.2.0-rc.1/README.md) ·
[0.1.1-rc.1 laptop baseline](results/0.1.1-rc.1/README.md)

## One model, two modes

| Command | What runs |
|---|---|
| `./start.sh` | Default **Spark** mode: `auto` 1M shared BF16 KV pool, 16 active lanes, 32 slots |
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
It keeps sparse attention, dense FFNs, shared experts, and bottlenecks in official
MXFP8, packs the 32 GDP layers and draft-only MTP layer to MSE-optimal NVFP4 (with
2-term W4A4 on early GDP layers `< 10`, 1-term W4A4 on deep GDP layers, and 8-warp
chunk-tiled W4A16 decode), runs routed experts with hybrid SM121 W4A8 up + W4A4
`down_col` prefill and zero-VRAM `w2_col` ReLU²-sparse FC2 decode, and uses the
same dual 0-ULP certified LM head and Tree-DFlash2 lossless sampled speculation
as Strict mode (set `NANO_CERT_HEAD=0` for the legacy 2-bit target screen). Both
modes leave checkpoint files unchanged and share the same BF16 vision tower.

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

[Atlas source](https://github.com/Enntity/atlas/tree/97a02c302c6ef1cea2610451278aa152488b9710/crates/spark-runtime/examples/nemochonk)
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
