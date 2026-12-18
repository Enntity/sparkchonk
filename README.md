<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<p align="center">
  <img src="docs/assets/banner.png" alt="SparkChonk 0.1.0. Mistral NemoChonk Nano 95B-A7B text and vision on one Spark with Atlas, TP=1. A round orange cat flies through a purple arcade tunnel." width="100%">
</p>

# SparkChonk

**SparkChonk 0.1.1-rc.1** · [Versioning](docs/VERSIONING.md) · [Strict and Spark modes](docs/MODES.md) · [Benchmarks](results/0.1.0/README.md)

Run [Mistral 5 Nano Preview](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview)
with **text and vision on one Spark**. One command starts a local
OpenAI-compatible chat endpoint. Send a photo, compare two images or stream
text from up to four independent requests. Everything runs on one GPU
through [Atlas](https://github.com/Atlas-Inf/atlas).

On an **RTX Spark N1X laptop**, a clean build described our orange cat,
then handled **5,166 tok/s at 8K**, **5,084 tok/s at 32K** and
**76.66 tok/s on a full prose memo** in the same process. These are uncached engine measurements
in Spark mode. The [before and after runs](results/0.1.0/README.md)
include a slower first 32K run, repeated trials and output hashes.

## One model, two modes

| Command | What runs |
|---|---|
| `./start.sh` | Nano in Spark mode, 32K context, one lane |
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
  `gb10`. DGX Spark remains unverified for this release.
- Budget about 80 GiB of available GPU memory for the default accelerated
  configuration and vision. Longer contexts and extra lanes consume more.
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
6 MiB total decoded file bytes and 8 MiB for the entire JSON request.
Remote URLs, local file URLs, animation, video and audio are unsupported. The CLI accepts repeated `--image` paths.

Greedy decoding is the default. Set `reasoning_effort` to `low`, `high`
or `max`. The token budget includes reasoning. Streaming separates
`reasoning` and `content` deltas. Increase `max_tokens` if the answer
gets cut off during reasoning.

## Completions and tools

The RC adds raw token-ID completions, prompt logprobs and automatic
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
| `1x32k` | 1 | 32,768 | Default, text or images |
| `1x128k` | 1 | 131,072 | Long documents |
| `4x64k` | 4 | 65,536 | Concurrent requests in Spark mode |
| `1x1m` | 1 | 1,048,576 | Experimental capacity, requires extra headroom |

Each limit includes the prompt, image tokens, reasoning and output.
The 1M setting describes allocation capacity. This release has no
million-token quality result. Use `--context`, `--lanes` and `--prefill`
for narrower experiments. Lowering `--prefill` reduces scratch space.

## Reproduce our numbers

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

[Measurements, commands and hashes](results/0.1.0/README.md) cover
uncached retrieval, full prose and visual checks. The throughput numbers
are single-request engine rates. They include generated reasoning tokens.

## The engine

[Atlas source](https://github.com/Enntity/atlas/tree/0e143154bbef734174f620f4f27ad1e9fd406294/crates/spark-runtime/examples/nemochonk)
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
