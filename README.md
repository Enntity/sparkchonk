<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<p align="center">
  <img src="docs/assets/banner.png" alt="SparkChonk 0.8.0. Mistral NemoChonk Nano 95B-A7B text and vision on one Spark with Atlas, TP=1. A round orange cat flies through a purple arcade tunnel." width="100%">
</p>

# SparkChonk

**SparkChonk 0.9.1** · [Versioning](docs/VERSIONING.md) · [Strict and Spark modes](docs/MODES.md) · [SparkModelBench (0.8.0)](results/0.8.0/README.md) · [Leaderboard (Spark · Native Strict)](https://enntity.github.io/sparkmodelbench/?run=nemochonk-nano-95b-a7b-sparkchonk-080-dgx-spark-tp1)

Run [Mistral 5 Nano Preview](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview)
with **text and vision on one Spark**. One command starts a local
OpenAI-compatible chat endpoint. Send a photo, compare two images, or run
greedy and lossless sampled (`temperature > 0`) agents across up to 32
concurrent lanes in either **Spark** mode (`100.0` SparkIndex, #1 overall on
NemoChonk-Nano-95B-A7B, **11,646 tok/s** cold 32K prefill, **15.21 s** staggered
C4, with 0-ULP certified LM head and FP8 E4M3 KV) or **Strict (Native)** mode
(unmodified checkpoint precision, pure BF16 KV, and lossless DFlash2 + MTP
speculation; `0.7.0` Strict sits at `78.1` as Best unchanged on the current
board). Everything runs on one GPU through [Atlas](https://github.com/Atlas-Inf/atlas).

Both the default **Spark** (`6.08M` FP8 KV pool tokens) and **Strict (Native)**
(`3.88M` BF16 KV pool tokens) `auto` servers offer a **1,048,576-token window**,
**16 active decode lanes** (configurable up to 32), **32 resident session slots**
(up to 64) sharing one dynamic KV pool, and automatic **DFlash2**
(`tlwu/NemoChonk-Nano-95B-A7B-DFlash2`) target-verified speculative decoding
for greedy and 0.000000-KL lossless sampled (`temperature > 0`) requests. Use
the same `session_id` on each coding turn to reuse the matching prompt.
[Coding sessions](docs/SESSIONS.md) covers memory sizing, continuous batching
and optional NVMe checkpoints.

## SparkModelBench · 0.8.0

Measured on one **NVIDIA DGX Spark** (GB10, driver `580.196.07`, CUDA 13.0)
governed by [`sparkgov 0.1.3`](https://github.com/Enntity/sparkgov) (`--profile auto`
→ `balanced`, uncapped dynamic boost, `0` panics, `0` HW thermal trips). Both
modes ran from the same public binary (`d501f0e69`) across all seven
SparkModelBench Protocol 4 lanes plus all six `NemoChonk-Nano-95B-A7B-Preview`
capability probes ([full receipts](results/0.8.0/README.md); scores below
reflect the current board with `0.8.0` included):

| Workload (1× DGX Spark, TP=1) | 0.7.0 (Strict, Native) | **0.8.0 (Strict, Native)** | 0.7.0 (Spark) | **0.8.0 (Spark)** |
|---|---:|---:|---:|---:|
| SparkIndex (current board) | **`78.1` (Best unchanged)** | `75.0` (`10/12` quality) | `98.0` | **`100.0` (#1 overall)** |
| Prompt NLL, short (46 passages) / 32K | `1.4485` / `0.6460` | **`1.4485` / `0.6461` (exact ref)** | `1.4597` / `0.6581` | **`1.4614` / `0.6574` (green)** |
| RigMark Quality (12 Docker tasks) | **`12/12` (`12/12` fin, `761.3 s`)** | `10/12` (`11/12` fin, `639.1 s`) | `12/12` (`12/12` fin, `410.5 s`) | **`12/12` (`12/12` fin, `483.0 s`)** |
| Decode, code / prose / structured (5 runs) | `57.4` / `57.8` / `146.9` (`15/15`) | **`59.3` / `60.4` / `145.6` tok/s** (`15/15`) | `112.4` / `113.1` / `252.5` (`15/15`) | **`110.3` / `114.4` / `252.7` tok/s** (`15/15`) |
| Sampled HTTP (`T=1.0, min_p=0.005`, 0 KL, `n=1`) | `43.9` / `50.4` (`60.9` py_lru) | **`41.2` think / `56.1` no-think** (`72.7` py_lru) | `81.6` / `92.0` (`138.7` sql) | **`72.6` think / `83.5` no-think** (`106.1` sql) |
| Staggered four-stream field guide (3 rounds) | `31.70 s` (`0.94 s` gap) | **`31.72 s` (`0.92 s` gap)** | `16.02 s` (`0.55 s` gap) | **`15.21 s` (`0.51 s` gap)** |
| Cold prefill, 8K / 32K / 64K (3 pairs) | `4,362` / `4,515` / `4,375` | **`4,415` / `4,527` / `4,356`** | `9,350` / `9,839` / `9,581` | **`10,878` / `11,646` / `11,209` tok/s** |
| Cold prefill, 131K / 262K (3 pairs) | `4,075` / `3,353` tok/s | **`4,083` / `3,358` tok/s** | `9,210` / `8,338` tok/s | **`10,557` / `9,365` tok/s** |
| Warm prefix replay TTFT (8K–262K) | `0.039–0.048 s` (`5.42M`) | **`0.040–0.050 s` (`5.22M` tok/s)** | `0.019–0.030 s` (`8.64M`) | **`0.019–0.028 s` (`9.41M` tok/s)** |
| RigMark concurrency, C=4 / C=8 (3 rounds) | `130.9` / `205.5` tok/s | **`132.3` / `206.9` tok/s (`207.8` peak)** | `219.9` / `330.4` tok/s | **`219.7` / `330.9` tok/s (`340.8` peak)** |
| 2-hop needles (16K–131K) | `24/24` in `219.2 s` | **`24/24` in `219.8 s`** | `24/24` in `101.5 s` | **`24/24` in `89.65 s`** |

**What changed in 0.9.1** (same Atlas `a73f5c614` engine as 0.9.0):
- **Chat API compatibility**: accepts `max_completion_tokens` (alias for `max_tokens`), boolean `parallel_tool_calls` and `store`, `tool_choice: "none"` (omitting tools from the prompt after validating supplied definitions), explicit rejection of `tool_choice: "required"`, and non-string `model` validation while preserving strict HTTP 400 validation for unknown fields and loopback-only binding.

**What changed in 0.9.0** ([Atlas #68](https://github.com/Enntity/atlas/pull/68), [#7](https://github.com/Enntity/sparkchonk/pull/7)):
- **True 0-ULP certified LM head by default in Spark mode**: disables approximate `NANO_Q2_GREEDY` by default (opt-in via `NANO_Q2_GREEDY=1`) and upgrades the certified AffQ4 LM head to warp-cooperative MSE-optimal block-64 fit, 8-segment round-UP FP16 Cauchy-Schwarz bounds (`0.0%` greedy overflow), single-pass batched filtering (`lm_head_cert_q4_filter_seg8_batch`), and `__stcs` streaming stores.
- **Deterministic NVFP4 quantization**: replaces non-deterministic `atomicAdd` norm reductions in `nano_quant_nvfp4_mse` with per-row `[N, 2]` outputs reduced in fixed host `f64` order.
- **Staggered C4 scheduler & prefill quantum**: raises the Spark prefill quantum to `18432` (Strict `4096`) and aligns `prefill_packed` with snapshot-to-end tail completion and stream flushing (`14.57 s` median Staggered C4 wall on Protocol 6 vs `15.52 s` on `0.8.3`, stream 2–4 TTFTs cut by `1.1–1.5 s`, and faster cold prefill across `8K–256K`: `10.7K / 11.4K / 11.1K / 10.5K / 9.3K tok/s`).
- **Prometheus `/metrics` endpoint**: adds `GET /metrics` with vLLM-named series for dashboards such as `sparkDash`, updating counters before handing rows to HTTP handlers so non-streaming requests never lose token counts.

**What changed in 0.8.3** ([#8](https://github.com/Enntity/sparkchonk/pull/8), same engine as 0.8.2):
- **Only the matching engine starts**: `./start.sh`, `serve`, `ask` and the benchmarks no longer start an engine that was built for another release. When upgrading, run `./start.sh build` once before `serve`, `ask` or a benchmark.

**What changed in 0.8.2** ([Atlas #66](https://github.com/Enntity/atlas/pull/66)):
- **Hang-ups free their lane**: when the client of a streamed chat disconnects, its answer stops at the next engine tick instead of running to its end. After six clients hung up on 1,500-token answers, the GPU was idle in `0.6 s` instead of `34.7 s` (Spark mode). Speed without hang-ups is unchanged.

**What changed in 0.8.1** ([Atlas #62](https://github.com/Enntity/atlas/pull/62)):
- **64-image conversations & higher budgets**: lifts the inline image ceiling from 4 to **64 images per conversation** (up to 12 MiB per image, 64 MiB combined decoded image bytes, 96 MiB HTTP request body) with dynamic per-request device feature buffers freed right after prefill (also saving 78.3 MiB of static GPU allocation in the vision tower).
- **Content-addressed vision prefix caching & continuous scheduling**: image turns now stay inside the continuous multi-lane scheduler alongside text lanes, accept `session_id` / `cache_salt` / `prompt_cache_key` / `X-Session-Id`, reuse matching device and NVMe KV checkpoints via SHA-256 content-addressed placeholder keys (zero cross-image collisions), and skip ViT encoding on KV-cached historical images (measured on a 107.6K-token, 5-screenshot agent turn: `24.8 s` cold → `0.051 s` warm TTFT with `0` ViT runs).
- **Three-tier image caching**: caches validated/packed image patches in Python, elides repeat patch payloads over the runner pipe using synced hash deltas, and caches post-adapter BF16 features in a bounded host LRU (`NANO_VISION_CACHE_MB`, default 1024 MiB; `0.002 s` H2D restore for 5× 720p screenshots on KV miss).

**What changed in 0.8.0** ([Atlas #61](https://github.com/Enntity/atlas/pull/61)):
- **16-warp `BN=256` dynamic-SMEM W4A4 routed MoE + 128-bit Blackwell BF16 atomic reduction**: upgrades routed expert prefill to `nano_w4a4_up_bm128_bn256` and `nano_w4a4_down_col_bn256_red` (`red.relaxed.gpu.global.add.noftz.v4.bf16x2` + `nano_rmsnorm_mxfp8_bf16`), eliminating `18.1 GB` of scattered intermediate writes and `10×` combine reads across 36 MoE layers.
- **Block-32 INT8 compact wide residual + fused `o2` MXFP8 + wide-prefill MXFP8 router**: compresses the 3-stream wide residual during wide Spark prefill (`m >= 1024`, 0 extra VRAM, streaming `.cs` accesses), emits `o2` MXFP8 directly in transitions, and routes wide prefill in MXFP8 (`nano_route_bf16`), cutting `7.2 GB` of dead BF16 writes while keeping Prompt NLL green (`+0.0127` short / `+0.0118` 32K, `0` non-finite).
- **Fused GDP `[18560, 3072]` & Sparse `[4608, 3072]` QKV, L2-pinned MQA→MXFP8, 1-pass `nano_ln_mxfp8`, and adaptive L2-resident M-chunking**: pushes Spark cold prefill to `10,878 / 11,646 / 11,209 / 10,557 / 9,365 tok/s` (`+12%–18%` over `0.7.0`), cuts Staggered C4 to `15.21 s` (`0.51 s` max gap), and cuts 24/24 2-hop needles to `89.65 s`.

[Full 0.8.0 Spark & Strict receipts](results/0.8.0/README.md) ·
[0.7.0 receipts](results/0.7.0/README.md) ·
[0.6.0 receipts](results/0.6.0/README.md) ·
[0.5.0 receipts](results/0.5.0/README.md) ·
[0.4.0 receipts](results/0.4.0/README.md) ·
[0.3.0 receipts](results/0.3.0/README.md) ·
[0.2.0 receipts](results/0.2.0/README.md) ·
[0.2.0-rc.1 RTX Spark notes](results/0.2.0-rc.1/README.md) ·
[0.1.1-rc.1 laptop baseline](results/0.1.1-rc.1/README.md)

## One model, two modes

| Command | What runs |
|---|---|
| `./start.sh` | Default **Spark** mode: `auto` 1M shared FP8 E4M3 KV pool (`6.08M` tok), 16 active lanes, 32 slots |
| `./start.sh --model nano --mode strict` | **Strict (Native)** mode: unmodified checkpoint BF16 + MXFP4 + pure BF16 KV (`3.88M` tok), dual 0-ULP certified exact head, lossless DFlash2 + batched MTP, 16 active lanes, 1M window |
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
and the [DFlash2 speculative drafter](https://huggingface.co/tlwu/NemoChonk-Nano-95B-A7B-DFlash2/tree/9ab9d4aa5aa89e631f4f2e8b640e96e03943abd6)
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
`GET /metrics` returns Prometheus text under vLLM's series names. Generated
tokens of streamed requests count live; prompt and cached tokens count when a
request finishes. Counters start at zero with the server.
Chat accepts text in system, user and assistant messages. A user message
can contain ordered `text` and `image_url` parts. Send up to 64 inline
PNG, JPEG or WebP data URLs across a conversation, up to 16 megapixels and
12 MiB per image, 64 MiB total decoded image bytes and 96 MiB for the entire
JSON request. Repeated images in multi-turn sessions hit the Python pack
cache, content-addressed KV prefix cache (skipping ViT), and host feature
LRU (`NANO_VISION_CACHE_MB`, default 1024 MiB).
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
a pure BF16 KV cache (`3.88M` pool tokens on `auto`), dual 0-ULP mathematically
certified exact head evaluation (`433 MiB` AffQ4 for greedy + `805 MiB` INT8
for sampled and DFlash2 verification), adaptive `S=5/8/16` lossless DFlash2
speculation at C=1 (and 0.000000-KL exact tree rejection sampling for sampled
requests), batched built-in MTP under concurrency, wide prefill, and 16-lane
continuous batching. **Spark is the default.** It keeps sparse attention (fused `[4608, 3072]` QKV),
dense FFNs, shared experts, bottlenecks, wide-prefill MoE routers, and
draft-only `mtp_layers.0` in official MXFP8, packs the 32 GDP layers to
MSE-optimal NVFP4 (with fused `[18560, 3072]` QKV + gate + `w_bd` NVFP4 GEMM,
2-term W4A4 on early GDP layers `< 7`, 1-term W4A4 on deep GDP layers `>= 7`,
strided FIR-split 16-warp WY chunked prefill, adaptive L2-resident M-chunking,
and zero-idle-warp hardware FP16-MMA chunk-tiled W4A16 decode), runs routed
experts with 16-warp `BN=256` SM121 W4A4 `up_bm128_bn256` +
`down_col_bn256_red` (`128-bit` `v4.bf16x2` atomic reduction +
`nano_rmsnorm_mxfp8_bf16`) prefill and register-only E2M1 / 128B 4x-ILP
ReLU²-sparse `w2_col` v3 decode, packs the wide residual into block-32 INT8 for
wide prefill (`m >= 1024`), stores the shared KV pool in FP8 E4M3 (`768 B/tok`,
`6.08M` tokens on `auto`), and uses the same dual 0-ULP certified LM head and
`tlwu` DFlash2 lossless speculation as Strict mode (set `NANO_CERT_HEAD=0` for
the legacy 2-bit target screen).
Both modes leave checkpoint files unchanged and share the same BF16 vision tower.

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

[Atlas source](https://github.com/Enntity/atlas/tree/a73f5c6140c8a839c9ac2a04b4801818c8b08da6/crates/spark-runtime/examples/nemochonk)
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
