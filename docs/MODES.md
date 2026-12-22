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
| Vocabulary | Dual 0-ULP mathematically certified LM head (`433 MiB` block-64 AffQ4 sidecar for greedy linear MTP + `805 MiB` INT8 sidecar for Tree-MTP and sampled verification, both BF16-refined with exact BF16 overflow fallback); full BF16 head for echo | Dual 0-ULP mathematically certified LM head (`433 MiB` block-64 AffQ4 sidecar for greedy + `805 MiB` INT8 sidecar for sampled verification, both BF16-refined with exact BF16 overflow fallback; set `NANO_CERT_HEAD=0` for legacy Q2 target screen); full BF16 head for echo |
| Speculation | Greedy C=1: in-graph adaptive Dynamic Beam Tree-MTP (`(B=2, D=3, S=8)` ↔ `(B=1, D=7, S=8)`) on built-in `mtp_layers.0` (zero external weights). Concurrency: batched built-in MTP (`K=2` at C=2, `K=1` at C=3..4, `K=2` at C=5..8, `K=1` at C=9..16). Sampled C=1 (`temperature > 0`): CUDA-graph Tree-DFlash2 (`S=6, tau=1.55`, 0.000000-KL exact rejection sampling) when drafter is present | Greedy C=1: adaptive built-in MTP (`K=1..7`) with MSE-NVFP4 `mtp_layers.0` + O(1) top-64 split 131K/65K Q2 draft head. Concurrency: batched built-in MTP (`K=2` at C=2, `K=1` at C=3..16). Sampled C=1 (`temperature > 0`): CUDA-graph Tree-DFlash2 (`S=6, tau=1.55`, 0.000000-KL exact rejection sampling) when drafter is present |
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
W4A4 `down_col` on routed experts during wide prefill. Prompt NLL remains inside the green fidelity band (`+0.0119` short / `+0.0055` 32K vs Strict Native), while all target verification checks against the active target recipe.

Use `./start.sh --mode spark up --no-screen --no-mtp` for the accelerated
trunk with a full vocabulary. Default Spark and Strict chat both cache exact
input prefixes with MTP and [continuous batching](SESSIONS.md). The legacy
single-lane `--cache` option disables drafting and enables target-only replay
instead. Images bypass text reuse. The prompt token IDs encode image geometry,
so matching IDs alone cannot establish that two images have the same pixels.

Sampled requests (`temperature > 0`) run directly on the default `auto` server
in both modes without restarting. Single-lane sampled requests with the DFlash2
drafter loaded run CUDA-graph Tree-DFlash2 (`S=6, tau=1.55`) verified by the
zero-overflow 0-ULP certified INT8 LM head and exact FP64 stochastic tree
rejection sampling (0.000000 KL against the target model's `min_p` distribution)
with in-graph `mtp_layers.0` priming so concurrent arrivals switch back to
batched MTP without stalling. Multi-lane ticks with a sampled request use the
certified INT8 head and exact FP64 GPU sampler across all active lanes, returning
to greedy MTP as soon as the batch is greedy-only. Pass `--no-drafter` to disable
DFlash2. Greedy decoding is the default. Supply `--no-vision` to reject image
parts before loading the tower.
