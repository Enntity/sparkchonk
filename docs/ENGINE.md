# Native Atlas engine

The [source pin](../install/atlas-source.json) selects the CUDA
`spark-runtime` example named `nemochonk`. The launcher builds only the
`gb10 / nemochonk-nano / mxfp4` target. Python handles the loopback API,
Mistral Common, input validation and scheduling. Atlas owns weights, states,
graphs and model execution. The native runner uses JSON lines over local
pipes. Keep this interface private.

## Text

The target alternates gated delta layers and sparse multi-query attention.
In Spark mode, sparse attention, dense FFNs, shared experts, routed up/down
bottlenecks and the MTP draft layer keep official MXFP8 precision (cuBLASLt
W8A8 on wide prompts, tiled W8A16 tensor cores on decode), the 32 gated-delta
layers use per-group MSE-optimal NVFP4 with on-the-fly MXFP8 upcast on wide
prompts, and routed experts run native SM121 W4A8 (`e4m3 × e2m1`) on prefill
and persistent BF16 tensor cores on decode directly over the checkpoint's
unmodified MXFP4 weights. Wide prompts also use chunked WY tensor-core GDP,
double-buffered `cp.async` online MQA, and a 64×64 SMEM sparse indexer.
Multiple lanes (up to 32 active, 64 resident session slots) have separate
state and KV with zero-copy parity rollback on draft misses. The session
dispatcher admits text requests between verification steps and packs waiting
prompts into batched prefill passes (up to 2,048 tokens per tick while decode
is active, or the configured wide tile when idle). Sampled (`temperature > 0`)
and mixed greedy+sampled batches run across all active lanes via a batched
full-vocabulary BF16 head and an FP64-exact GPU sampler (`nano_sample_batch`).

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
docker build --no-cache -t sparkchonk-native:0.2.0 -f install/Dockerfile \
  "${ATLAS_SOURCE:-$PWD/.work/atlas}/target/release/examples"
echo '{"ids":[1],"max_tokens":1,"eos":2,"cache":false,"serial":false,"screen":false}' |
  docker run --rm -i --gpus all -v "$SPARKCHONK_WEIGHTS:/weights:ro" \
  sparkchonk-native:0.2.0 /weights 32768 fidelity full
```

Set `SPARKCHONK_WEIGHTS` to an absolute checkpoint directory first. This
container exposes the native pipe. The default launcher runs directly on
the host and includes the Python HTTP front end.
