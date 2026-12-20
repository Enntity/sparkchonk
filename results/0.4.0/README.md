# SparkChonk 0.4.0 on one DGX Spark (sparkgov 0.1.3 dynamic boost)

These receipts verify **SparkChonk 0.4.0** (Atlas commit
[`2e6ff136e`](https://github.com/Enntity/atlas/tree/2e6ff136e58e721b69990ee359589161c744e5e0),
tree `f4b94b189570f4002304f39ddc2b3195e26b7ddc`) rebuilt cleanly from the public
[engine pin](../../install/atlas-source.json) on a single NVIDIA DGX Spark
(GB10 SM121, 128 GB unified memory, driver `580.178.04`, CUDA 13.0) running
under [`sparkgov 0.1.3`](https://github.com/Enntity/sparkgov) (`--profile auto`
→ `balanced`, uncapped dynamic boost).

Both modes ran from the exact same public binary
(`1cdd0fabffefda0977ac6862919faf5620fde1d87e6026c1668eb27b1967f7dd`) with zero
extra environment flags across all seven SparkModelBench lanes:

- **Spark (`--mode spark`, default)**: `1,573` active 1 Hz telemetry samples
  (`min 2,372 MHz`, `median 2,548 MHz`, `peak 2,574 MHz`, `88.03 W` peak,
  `84.0 °C` GPU / `90.6 °C` TSOC peak, `2` smooth clamp events down to
  `2,400 MHz`, `0` panics, `0` HW thermal trips), **`91.1` SparkIndex**
  (**#1 pure-BF16-KV**, **#1 Quality `23.3`** at `11/12`, **20.0/20.0 GREEN
  Fidelity**).
- **Strict (`--mode strict`, Native)**: `2,366` active 1 Hz telemetry samples
  (`min 2,255 MHz`, `median 2,535 MHz`, `peak 2,554 MHz`, `92.80 W` peak,
  `85.0 °C` GPU / `91.1 °C` TSOC peak, `11` smooth clamp events down to
  `2,280 MHz`, `0` panics, `0` HW thermal trips), **`75.2` SparkIndex**
  (**🟢 Native**, bit-identical prompt NLL to `0.3.0` Strict across all 47
  chunks: `0.000000000` max chunk diff).

## Headline comparison (1× DGX Spark, TP=1)

| Benchmark | 0.3.0 (Spark, 2,200 MHz) | **0.4.0 (Strict, Native)** | **0.4.0 (Spark)** |
|---|---:|---:|---:|
| SparkIndex (current board) | `88.0` | **`75.2` (🟢 Native)** | **`91.1` (#1 BF16-KV)** |
| Prompt NLL, short (46 passages) | `1.45868` | **`1.44872` (exact ref)** | **`1.46138` (`+0.0127`, green)** |
| Prompt NLL, long 32K (29,673 tok) | `0.65108` | **`0.64561` (exact ref)** | **`0.64889` (`+0.0033`, green)** |
| RigMark Quality (12 Docker tasks) | `11/12` | `9/12` (`11/12` finished) | **`11/12` (`12/12` finished)** |
| 2-hop needles (16K–131K, 24 queries) | `24/24` (`162.6 s`) | **`24/24` (`226.7 s`)** | **`24/24` (`156.5 s`)** |
| RigMark Decode, code (5/5 gates) | `70.96` tok/s | **`45.13`** tok/s | **`75.53`** tok/s (`+6.4%`) |
| RigMark Decode, prose (5/5 gates) | `66.64` tok/s | **`42.35`** tok/s | **`72.67`** tok/s (`+9.0%`) |
| RigMark Decode, structured (5/5 gates) | `104.11` tok/s | **`76.15`** tok/s | **`117.99`** tok/s (`+13.3%`) |
| Staggered C4 median wall / max gap | `23.40 s` / `1.46 s` | **`33.21 s` / `0.94 s`** | **`21.57 s` / `0.80 s`** (`-1.83 s`, `-45%` gap) |
| RigMark concurrency, C=4 / C=8 | `166.3` / `240.6` tok/s | **`114.3` / `185.4`** tok/s | **`188.0` / `285.5`** tok/s (`+13%` / `+19%`) |
| Cold prefill, 8K / 32K / 64K | `6,056` / `6,181` / `5,890` | **`4,372` / `4,522` / `4,358`** | **`6,287` / `6,513` / `6,143`** |
| Cold prefill, 131K / 262K | `5,333` / `4,208` tok/s | **`4,017` / `3,020`** tok/s | **`5,485` / `4,252`** tok/s |
| Warm prefix replay TTFT (8K–262K) | `0.03–0.08 s` | **`0.04–0.10 s`** | **`0.03–0.06 s`** (`4.09M` tok/s @ 262K) |
| KV pool (`auto`, 16 lanes, 32 slots) | `4,587,520` BF16 tok | **`4,194,304` BF16 tok** | **`4,472,832` BF16 tok** |

Note on `0.4.0 (Strict)` Quality: `0.4.0 (Strict)` is bit-identical to `0.3.0 (Strict)` on prompt NLL (`0.000000000` max chunk diff across all 47 chunks) and improves every speed pillar (`decode`, `prefill`, `c4`, `needles`), while the scalar FP32 accumulation order in the new `w2_col` sparse FC2 decode kernel shifts two long greedy trajectories (`payment-recovery` passed `exact_ledger`, `proper_intents`, `resolved_timeouts`, and `no_retry_after_commit` but formatted `5,000` with a comma, failing the literal substring check; `go-worker-pool` hit the 8,192 output token cap).

## What changed in 0.4.0

1. **Zero-VRAM in-place `w2_col` routed MoE transpose + ReLU²-sparse FC2 decode**:
   Transposes routed expert `w2` weights and scales in place at load time with
   zero additional VRAM, skipping zero ReLU² activations in `nano_moe_sparse_w2_c1`
   / `nano_moe_sparse_w2_multi` (and `nano_grouped_down_col` for Strict prefill).
2. **Hybrid SM121 `W4A8` up + 365-TFLOPs `W4A4` `down_col` routed-expert prefill**:
   Keeps full 8-bit activations into `w1` before `sq_relu` (`nano_w4a8_tile`
   `op=3`) and feeds contiguous sorted NVFP4 into `nano_w4a4_down_col` reading
   unmodified checkpoint UE8M0 scales inline with zero extra VRAM — improving
   both 32K NLL (`0.64889` vs `0.65108`) and prefill throughput (`6,513 tok/s`
   at 32K).
3. **2-term residual W4A4 on early GDP + load-time cuBLASLt pinning**:
   Protects early GDP layers (`layers < 10`) with 2-term residual W4A4
   (`X = X_hi + X_lo`, `beta = 1.0`), runs deep GDP layers (`layers >= 10`) in
   direct-Lt 1-term W4A4, and pins the fastest in-order cuBLASLt NVFP4 and MXFP8
   kernels at startup.
4. **8-warp 0-spill chunk-tiled NVFP4 decode + Frobenius norm comp + NVFP4 MTP**:
   Reorganizes NVFP4 weights into coalesced chunk tiles (`nano_w4a16_gemv_tc8/16/32_tiled`,
   4-part fused GDP QKV+`wo_gate`, 63 regs / 0 spill), applies Frobenius norm
   compensation (`0.5`), and packs draft-only `mtp_layers.0` in MSE-NVFP4.
5. **O(1) exact top-64 draft LM head + adaptive MTP-7 + Q2 prefetch**:
   Replaces atomic threshold filtering on draft steps with an atomic-free O(1)
   top-64 selector (`lm_head_q2_top64_draft` + 16-CTA `nano_refine`) over a
   131K/65K split draft vocabulary, adds 1-step-ahead prefetch to
   `lm_head_q2_screen_tc`, and extends single-lane adaptive MTP to `K=1..7`
   (`C2_K=2`, `C4_K=1`, `C8_K=1` Spark / `C8_K=2` Strict).
6. **Strict Native (`--mode strict`) batching & prefill upgrades**:
   Adds BF16 tensor-core decode for `m > 8` (`nano_bf16_tc16/32` + `_parts4`)
   while keeping `dense_gemv_bf16`/`batchm` for `m <= 8`, lifting Strict decode
   by +3% to +9%, 8K–131K cold prefill by +5% to +7%, and cutting C4 tail gap
   from `1.70 s` to `0.94 s`.

## Included receipts

- Spark (`--mode spark --profile auto`): [`CARD.md`](CARD.md), [`result.json`](result.json),
  [`concurrency.json`](concurrency.json), [`fidelity.json`](fidelity.json),
  [`needles.json`](needles.json), [`health-auto.json`](health-auto.json).
- Strict Native (`--mode strict --profile auto`): [`strict/CARD.md`](strict/CARD.md),
  [`strict/result.json`](strict/result.json), [`strict/concurrency.json`](strict/concurrency.json),
  [`strict/fidelity.json`](strict/fidelity.json), [`strict/needles.json`](strict/needles.json),
  [`strict/health-auto.json`](strict/health-auto.json), [`strict/tools.jsonl`](strict/tools.jsonl).

## Build provenance and checksum verification

| Build | Binary SHA-256 (`target/release/examples/nemochonk`) |
|---|---|
| Public rebuild via `install/engine.py` (`2e6ff136e`) | `1cdd0fabffefda0977ac6862919faf5620fde1d87e6026c1668eb27b1967f7dd` |

Verify all receipt files from this directory with:

```bash
sha256sum --check SHA256SUMS
```
