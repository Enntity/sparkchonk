# Native Atlas engine

The [source pin](../install/atlas-source.json) selects the CUDA
`spark-runtime` example named `nemochonk`. The launcher builds only the
`gb10 / nemochonk-nano / mxfp4` target. Python handles the loopback API,
Mistral Common, input validation and scheduling. Atlas owns weights, states,
graphs and model execution. The native runner uses JSON lines over local
pipes. Keep this interface private.

## Text

The target alternates 32 gated delta (GDP) layers and 8 sparse multi-query
attention layers. Both modes share the same continuous-batching scheduler,
dynamic BF16 KV page pool (1M context window, up to 32 active lanes and 64
resident session slots), zero-copy parity rollback (`K=1`) and multi-snapshot
rollback (`K=2..5`), coalesced SMEM-staged router (`nano_router_tc`), dedicated
`M <= 8` (`NT=1`) persistent MoE tensor-core decode (`nano_moe_tc_w1_nt1` /
`nano_moe_tc_w2_nt1`), chunked WY tensor-core GDP prefill, double-buffered
`cp.async` online MQA, a 64×64 SMEM sparse indexer, and a 2-pass coalesced
bit-exact top-2048 radix selector (`nano_fast_topk2048`).

- **Strict (Native)** keeps every target weight unmodified from the checkpoint
  (BF16 dense, GDP, attention, shared experts, bottlenecks and output head;
  unmodified MXFP4 routed experts) and stores KV in pure BF16. Greedy decoding
  uses a 0-ULP mathematically certified INT8-sidecar + Cauchy-Schwarz exact
  upper-bound LM head (`lm_head_cert_int8`) with an in-graph exact BF16
  overflow fallback (bit-exact vs `dense_gemv_bf16_fp32out`), paired with
  target-verified lossless adaptive MTP (`K=1..5` at C=1, `K=2` at C=2, `K=1`
  at C=3..16) using draft-only MXFP8 `mtp_layers.0` and a split 196K/65K Q2
  draft head.
- **Spark (default)** keeps sparse attention, dense FFNs, shared experts,
  routed bottlenecks and the MTP draft layer in official MXFP8 (cuBLASLt W8A8
  on wide prompts, tiled W8A16 tensor cores on decode), quantizes the 32 GDP
  layers to per-group MSE-optimal NVFP4 (native SM121 W4A4 on wide prompts,
  W4A16 tensor cores on decode), runs routed experts in native SM121 W4A8
  (`e4m3 × e2m1`) on prefill and persistent BF16 tensor cores on decode over
  unmodified checkpoint MXFP4 weights, and uses an SMEM-staged 2-bit
  vocabulary screen (`lm_head_q2_screen_8/16`) with BF16 rescoring for greedy
  steps.

The session dispatcher admits text requests between verification steps and
packs waiting prompts using shortest-remaining-prefill-first (SRPF) chunking
(8,192 tokens per chunk in Spark mode and 6,144 in Strict mode while decode is
active, or the configured wide tile when idle). Sampled (`temperature > 0`)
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
docker build --no-cache -t sparkchonk-native:0.3.0 -f install/Dockerfile \
  "${ATLAS_SOURCE:-$PWD/.work/atlas}/target/release/examples"
echo '{"ids":[1],"max_tokens":1,"eos":2,"cache":false,"serial":false,"screen":false}' |
  docker run --rm -i --gpus all -v "$SPARKCHONK_WEIGHTS:/weights:ro" \
  sparkchonk-native:0.3.0 /weights 32768 fidelity full
```

Set `SPARKCHONK_WEIGHTS` to an absolute checkpoint directory first. This
container exposes the native pipe. The default launcher runs directly on
the host and includes the Python HTTP front end.
