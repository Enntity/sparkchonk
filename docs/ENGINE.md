# Native Atlas engine

The [source pin](../install/atlas-source.json) selects the CUDA
`spark-runtime` example named `nemochonk`. The launcher builds only the
`gb10 / nemochonk-nano / mxfp4` target. Python handles the loopback API,
Mistral Common, input validation and scheduling. Atlas owns weights, states,
graphs and model execution. The native runner uses JSON lines over local
pipes. Keep this interface private.

## Text

The target alternates gated delta layers and sparse multi-query attention.
The native implementation reuses the Atlas GLM tensor-core GEMV path, Qwen
prompt kernels, QSA selection, NVFP4 packing and the SparkQwen vocabulary
screen. It keeps recurrent state and KV on device, reuses temporary buffers
and records separate CUDA graphs for short and indexed decode. Multiple
lanes have separate state and KV. The session dispatcher admits text
requests between verification steps. When decoding is active, new prompts
advance in chunks of up to 512 tokens per slot per tick. With no active
decode, the engine uses the configured wide prompt tiles.

CUDA virtual mappings keep a fixed address per KV plane through graph
replays. Startup records the per-slot prompt graphs before accepting
requests. The allocator synchronizes the stream before releasing pages.
Spilled checkpoints reuse the Atlas tier’s filesystem checks and positional
I/O. As in SparkQwen, the disk tier is optional and separated by recipe.
Nano couples all nine KV planes with one recurrent snapshot to prevent
mismatched restoration. See [session sizing and storage](SESSIONS.md).

## Images

Mistral Common normalizes and tiles the image. The wrapper serializes
14 × 14 RGB patches as BF16. The runner checks every image placeholder and
row separator against its grid. On first use it loads 276 BF16 tensors
from the third checkpoint shard. Text-only sessions skip this allocation.

The 30-layer Pixtral tower uses Atlas matrix products and normalization
plus Qwen ViT softmax, scatter, residual and GELU kernels. It applies
Nano's two-dimensional rotary positions and merges 2 × 2 patches in
channel-first order. The adapter projects to 3,072 dimensions. Each
image feature replaces its placeholder across all three residual streams
during prefill. Images attend independently. Scratch holds one attention
head at a time and is released after each image. The tower stays resident
until process exit.

The `vision_s` field includes the first-use load and native encoder work.
Native `ttft_s` includes that time. HTTP parsing, CPU image processing,
queueing and transfer through the pipe are additional costs. Client
stopwatch measurements will differ.

## Optional native container

After `./start.sh build`, on Linux ARM64 with NVIDIA Container Toolkit,
package the compiled native runner with CUDA runtime libraries.

```bash
docker build --no-cache -t sparkchonk-native:0.2.0-rc.1 -f install/Dockerfile \
  "${ATLAS_SOURCE:-$PWD/.work/atlas}/target/release/examples"
echo '{"ids":[1],"max_tokens":1,"eos":2,"cache":false,"serial":false,"screen":false}' |
  docker run --rm -i --gpus all -v "$SPARKCHONK_WEIGHTS:/weights:ro" \
  sparkchonk-native:0.2.0-rc.1 /weights 32768 fidelity full
```

Set `SPARKCHONK_WEIGHTS` to an absolute checkpoint directory first. This
container exposes the native pipe. The default launcher runs directly on
the host and includes the Python HTTP front end.
