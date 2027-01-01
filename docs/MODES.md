# Strict and Spark modes

Select a mode at startup. Both use the same four consolidated shards,
Mistral Common tokenizer and native BF16 vision encoder. Neither writes
to the checkpoint. Changing modes restarts the process and frees the old
device allocations.

| | `--mode strict` (Native) | `--mode spark` (default) |
|---|---|---|
| Dense projections | Unmodified checkpoint BF16 (dense, GDP, attention, shared experts, bottlenecks, head) | Official MXFP8 on sparse attention (fused `[4608, 3072]` QKV), dense FFNs, shared experts, routed bottlenecks, wide-prefill MoE router (`gate.weight`), and draft-only `mtp_layers.0`; MSE-optimal NVFP4 (Frobenius norm comp, fused `[18560, 3072]` QKV+gate+`w_bd` prefill GEMM, zero-idle-warp hardware FP16-MMA chunk-tiled W4A16 decode) on 32 GDP layers |
| Experts | Unmodified checkpoint MXFP4 (zero-VRAM in-place `w2_col`, register-only E2M1 W1/W2, 128-ch `uint4` TC heavy, 128B 4x-ILP ReLU²-sparse FC2 v3 decode, grouped `down_col` BF16 prefill) | Unmodified checkpoint MXFP4 (16-warp `BN=256` dynamic-SMEM SM121 W4A4 `up_bm128_bn256` + `down_col_bn256_red` with 128-bit `v4.bf16x2` atomic reduction + `nano_rmsnorm_mxfp8_bf16` prefill, register-only E2M1 W1/W2 + 128-ch `uint4` TC heavy + 128B 4x-ILP ReLU²-sparse `w2_col` v3 decode) |
| Prompt | Up to 32,768 rows (`16,384` on `auto`), 1-pass `nano_ln`, FIR-split 16-warp `cp.async` WY TC GDP, `cp.async` online MQA, 2-pass bit-exact top-2048 selector, SRPF packed prefill (`quantum=4096`) | Up to 32,768 rows (`32,768` on `auto`), block-32 INT8 compact wide residual (`m >= 1024`), fused transition+quantize (`o2` MXFP8 + `fuse_ffn_nv4`), adaptive L2-resident M-chunking (`4K` / `8K`), 2-term early GDP (`<7`) / 1-term deep GDP (`>=7`) W4A4 prefill, strided FIR-split 16-warp WY TC GDP, L2-pinned `nano_online_mqa_fp8_mxfp8_strided`, 1-pass `nano_ln_mxfp8`, u8 rank indexer + 8-warp histogram top-2048 selector, completion-aligned SRPF packed prefill (`quantum=18432`) |
| Vocabulary | Dual 0-ULP mathematically certified LM head (`433 MiB` MSE-optimal block-64 AffQ4 sidecar with 8-segment Cauchy-Schwarz bounds for greedy + `805 MiB` INT8 sidecar for sampled and DFlash2 verification, both BF16-refined with exact BF16 overflow fallback); full BF16 head for echo | Dual 0-ULP mathematically certified LM head (`433 MiB` MSE-optimal block-64 AffQ4 sidecar with 8-segment Cauchy-Schwarz bounds and batched filter for greedy + `805 MiB` INT8 sidecar for sampled and DFlash2 verification, both BF16-refined with exact BF16 overflow fallback; set `NANO_Q2_GREEDY=1` or `NANO_CERT_HEAD=0` to opt into legacy approximate Q2 screening); full BF16 head for echo |
| Speculation | Greedy C=1: 5-layer DFlash2 (`tlwu/NemoChonk-Nano-95B-A7B-DFlash2 @ 9ab9d4aa5aa8`, adaptive `S=5/8/16`, startup-precaptured CUDA graphs) verified against unmodified native target logits; falls back to in-graph Dynamic Beam Tree-MTP with `--no-drafter`. Concurrency: batched built-in MTP (`K=2` at C=2, `K=1` at C=3..4, `K=2` at C=5..8, `K=1` at C=9..16). Sampled C=1 (`temperature > 0`): CUDA-graph Tree-DFlash2 (0.000000-KL exact rejection sampling) | Greedy C=1: 5-layer DFlash2 (`tlwu/NemoChonk-Nano-95B-A7B-DFlash2 @ 9ab9d4aa5aa8`, adaptive `S=5/8/16`, startup-precaptured CUDA graphs) verified against Spark target logits; falls back to adaptive built-in MXFP8 MTP with `--no-drafter`. Concurrency: batched built-in MXFP8 MTP (`K=2` at C=2, `K=1` at C=3..16). Sampled C=1 (`temperature > 0`): CUDA-graph Tree-DFlash2 (0.000000-KL exact rejection sampling) |
| KV cache | Pure BF16 dynamic shared pool (`1M` context, `3.88M` pool tokens on `auto`, up to 32 resident slots) | FP8 E4M3 dynamic shared pool (`768 B/tok`, `1M` context, `6.08M` pool tokens on `auto`, u8 rank indexer + 16-head TC decode MQA, up to 32 resident slots) |
| Active lanes | 1–32 (default `auto`: 16 active lanes, 32 resident slots) | 1–32 (default `auto`: 16 active lanes, 32 resident slots) |
| Native recipe | `fidelity draft` | `flash draft` |

**Strict** performs zero extra target weight quantization and keeps the KV
cache in pure BF16, earning the **Native** badge on SparkModelBench while
delivering full continuous batching, wide prefill, 0-ULP exact greedy head
evaluation, and lossless target-verified MTP. Pass `--no-screen --no-mtp --prefill 8`
with `--mode strict` to force the unaccelerated single-lane reference path.

**Spark** constructs device-only MXFP8 and MSE-optimal NVFP4 copies of dense
projections, frees the replaced buffers, stores the dynamic KV pool in FP8 E4M3
(`768 B/tok`), packs the wide residual into block-32 INT8 and routes in MXFP8
during wide prefill (`m >= 1024`), and uses 2-term W4A4 on early GDP layers
(`< 7`), 1-term W4A4 on deep GDP layers (`>= 7`), and 16-warp `BN=256` W4A4
`up_bm128_bn256` + `down_col_bn256_red` (`128-bit` `v4.bf16x2` atomics) on
routed experts during wide prefill. Prompt NLL remains inside the green fidelity
band (`+0.0127` short / `+0.0118` 32K vs Strict Native), while all target
verification checks against the active target recipe.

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
