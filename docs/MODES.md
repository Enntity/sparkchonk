# Strict and Spark modes

Select a mode at startup. Both use the same four consolidated shards,
Mistral Common tokenizer and native BF16 vision encoder. Neither writes
to the checkpoint. Changing modes restarts the process and frees the old
device allocations.

| | `--mode strict` (Native) | `--mode spark` (default) |
|---|---|---|
| Dense projections | Unmodified checkpoint BF16 (dense, GDP, attention, shared experts, bottlenecks, head) | Official MXFP8 on sparse attention, dense FFNs, shared experts, and routed bottlenecks; MSE-optimal NVFP4 (Frobenius norm comp + 8-warp chunk-tiled W4A16 decode) on 32 GDP layers and draft-only MTP |
| Experts | Unmodified checkpoint MXFP4 (zero-VRAM in-place `w2_col` ReLU²-sparse FC2 decode, grouped `down_col` BF16 prefill) | Unmodified checkpoint MXFP4 (hybrid SM121 W4A8 up + 365-TFLOPs W4A4 `down_col` prefill, zero-VRAM `w2_col` ReLU²-sparse FC2 decode) |
| Prompt | Up to 32,768 rows (`16,384` on `auto`), chunked TC GDP, `cp.async` online MQA, 2-pass bit-exact top-2048 selector, SRPF packed prefill (`quantum=6144`) | Up to 32,768 rows (`16,384` on `auto`), load-time pinned W8A8/W4A4 + 2-term early GDP (`<10`) / 1-term deep GDP (`>=10`) W4A4 prefill, chunked TC GDP, `cp.async` online MQA, 2-pass bit-exact selector, SRPF packed prefill (`quantum=8192`) |
| Vocabulary | 0-ULP mathematically certified INT8-sidecar + Cauchy-Schwarz bound + BF16-refined LM head (with in-graph exact BF16 overflow fallback) for greedy; full BF16 head for sampling and echo | 0-ULP mathematically certified INT8-sidecar + Cauchy-Schwarz bound + BF16-refined LM head (with in-graph exact BF16 overflow fallback) for greedy (set `NANO_CERT_HEAD=0` for legacy Q2 target screen); automatic batched full BF16 head + GPU sampler when `temperature > 0` |
| Speculation | Target-verified lossless adaptive MTP (`K=1..7` at C=1, `K=2` at C=2, `K=1` at C=3..4, `K=2` at C=5..8, `K=1` at C=9..16) with draft-only MXFP8 `mtp_layers.0` + O(1) top-64 split 131K/65K Q2 draft head on greedy chat | Target-verified adaptive MTP (`K=1..7` at C=1, `K=2` at C=2, `K=1` at C=3..16) with MSE-NVFP4 `mtp_layers.0` + O(1) top-64 split 131K/65K Q2 draft head on greedy chat |
| KV cache | Pure BF16 dynamic shared pool (`1M` context, up to 32 resident slots) | Pure BF16 dynamic shared pool (`1M` context, up to 32 resident slots) |
| Active lanes | 1–32 (default `auto`: 16 active lanes, 32 resident slots) | 1–32 (default `auto`: 16 active lanes, 32 resident slots) |
| Native recipe | `fidelity draft` | `flash draft` |

**Strict** performs zero extra target weight quantization and keeps the KV
cache in pure BF16, earning the **Native** badge on SparkModelBench while
delivering full continuous batching, wide prefill, 0-ULP exact greedy head
evaluation, and lossless target-verified MTP. Pass `--no-screen --no-mtp --prefill 8`
with `--mode strict` to force the unaccelerated single-lane reference path.

**Spark** constructs device-only MXFP8 and MSE-optimal NVFP4 copies of dense
projections, frees the replaced buffers, and uses 2-term W4A4 on early GDP
layers (`< 10`), 1-term W4A4 on deep GDP layers (`>= 10`), and hybrid W4A8 up +
W4A4 `down_col` on routed experts during wide prefill. Prompt NLL remains inside
the green fidelity band (`+0.0127` short / `+0.0033` 32K vs Strict Native), while
all target verification checks against the active target recipe.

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
