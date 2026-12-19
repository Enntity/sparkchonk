# Strict and Spark modes

Select a mode at startup. Both use the same four consolidated shards,
Mistral Common tokenizer and native BF16 vision encoder. Neither writes
to the checkpoint. Changing modes restarts the process and frees the old
device allocations.

| | `--mode strict` | `--mode spark` (default) |
|---|---|---|
| Dense projections | Checkpoint BF16 | Sparse attn, dense FFNs, shared experts, routed bottlenecks & MTP in official MXFP8; 32 GDP layers in MSE-optimal NVFP4 |
| Experts | Checkpoint MXFP4 | Unmodified checkpoint MXFP4 weights: native W4A8 (`e4m3 × e2m1`) on prefill, persistent BF16 TC on decode |
| Prompt | Up to eight rows per tile | Up to 32,768 rows, W8A8/W4A8 activations (no 4-bit activations), chunked TC GDP and packed multi-request prefill |
| Vocabulary | Full BF16 head | Two-bit candidate screen + BF16 rescore for greedy; automatic batched full BF16 head + GPU sampler when `temperature > 0` |
| Speculation | Off | One native MTP proposal for greedy batches (automatically bypassed on sampled ticks) |
| Active lanes | 1 | 1–32 (default `auto`: 16 active lanes, 32 resident slots) |
| Native recipe | `fidelity full` | `flash draft` |

Strict means zero extra target weight quantization. Floating-point
reduction order can still affect outputs. Spark constructs device-only
copies, frees the replaced dense buffers and computes activation scales
as needed. Its precision and candidate selection can change answers.
MTP verification checks against the active target recipe.

Use `./start.sh --mode spark up --no-screen --no-mtp` for the accelerated
trunk with a full vocabulary. Default Spark chat caches exact input
prefixes with MTP and
[continuous batching](SESSIONS.md). The legacy single-lane `--cache`
option disables drafting and enables target-only replay instead. Images
bypass text reuse. The prompt token IDs encode image geometry, so matching IDs
alone cannot establish that two images have the same pixels.

Sampled requests (`temperature > 0`) run directly on the default `auto` server
without restarting: any tick with a sampled lane automatically uses the batched
full BF16 vocabulary head and FP64-exact GPU sampler (`min_p`, `top_p=1`) across
all active lanes, and returns immediately to screened MTP once greedy-only.
Greedy decoding is the default. Supply `--no-vision` to reject image parts
before loading the tower.
