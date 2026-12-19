# Strict and Spark modes

Select a mode at startup. Both use the same four consolidated shards,
Mistral Common tokenizer and native BF16 vision encoder. Neither writes
to the checkpoint. Changing modes restarts the process and frees the old
device allocations.

| | `--mode strict` (Native) | `--mode spark` (default) |
|---|---|---|
| Dense projections | Unmodified checkpoint BF16 (dense, GDP, attention, shared experts, bottlenecks, head) | Official MXFP8 on sparse attention, dense FFNs, shared experts, routed bottlenecks & MTP; MSE-optimal NVFP4 on 32 GDP layers |
| Experts | Unmodified checkpoint MXFP4 (dedicated `NT=1` / persistent BF16 TC decode, grouped BF16 prefill) | Unmodified checkpoint MXFP4 (native SM121 W4A8 prefill, dedicated `NT=1` / persistent BF16 TC decode) |
| Prompt | Up to 32,768 rows (`16,384` on `auto`), chunked TC GDP, `cp.async` online MQA, 2-pass bit-exact top-2048 selector, SRPF packed prefill (`quantum=6144`) | Up to 32,768 rows (`16,384` on `auto`), W8A8/W4A8 + selective GDP W4A4 prefill, chunked TC GDP, `cp.async` online MQA, 2-pass bit-exact selector, SRPF packed prefill (`quantum=8192`) |
| Vocabulary | 0-ULP mathematically certified INT8-sidecar + Cauchy-Schwarz bound + BF16-refined LM head (with in-graph exact BF16 overflow fallback) for greedy; full BF16 head for sampling and echo | SMEM-staged 2-bit candidate screen + BF16 rescore for greedy; automatic batched full BF16 head + GPU sampler when `temperature > 0` |
| Speculation | Target-verified lossless adaptive MTP (`K=1..5` at C=1, `K=2` at C=2, `K=1` at C=3..16) with draft-only MXFP8 `mtp_layers.0` + split 196K/65K Q2 draft head on greedy chat | Target-verified adaptive MTP (`K=1..5` at C=1, `K=2` at C=2, `K=1` at C=3..16) with official MXFP8 `mtp_layers.0` + split 196K/65K Q2 draft head on greedy chat |
| KV cache | Pure BF16 dynamic shared pool (`1M` context, up to 32 resident slots) | Pure BF16 dynamic shared pool (`1M` context, up to 32 resident slots) |
| Active lanes | 1–32 (default `auto`: 16 active lanes, 32 resident slots) | 1–32 (default `auto`: 16 active lanes, 32 resident slots) |
| Native recipe | `fidelity draft` | `flash draft` |

**Strict** performs zero extra target weight quantization and keeps the KV
cache in pure BF16, earning the **Native** badge on SparkModelBench while
delivering full continuous batching, wide prefill, 0-ULP exact greedy head
evaluation, and lossless target-verified MTP. Pass `--no-screen --no-mtp --prefill 8`
with `--mode strict` to force the unaccelerated single-lane reference path.

**Spark** constructs device-only MXFP8 and MSE-optimal NVFP4 copies of dense
projections, frees the replaced buffers, and uses SM121 W4A4 on the 32 GDP
layers during wide prefill. Prompt NLL remains well inside the green fidelity
band (`+0.010` short / `+0.0055` 32K vs Strict Native), while all target
verification checks against the active target recipe.

Use `./start.sh --mode spark up --no-screen --no-mtp` for the accelerated
trunk with a full vocabulary. Default Spark and Strict chat both cache exact
input prefixes with MTP and [continuous batching](SESSIONS.md). The legacy
single-lane `--cache` option disables drafting and enables target-only replay
instead. Images bypass text reuse. The prompt token IDs encode image geometry,
so matching IDs alone cannot establish that two images have the same pixels.

Sampled requests (`temperature > 0`) run directly on the default `auto` server
in both modes without restarting: any tick with a sampled lane automatically
uses the batched full BF16 vocabulary head and FP64-exact GPU sampler (`min_p`,
`top_p=1`) across all active lanes, and returns immediately to screened MTP
once greedy-only. Greedy decoding is the default. Supply `--no-vision` to
reject image parts before loading the tower.
