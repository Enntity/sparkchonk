# SparkChonk 0.8.0 on one DGX Spark (sparkgov 0.1.3 dynamic boost)

These receipts verify **SparkChonk 0.8.0** (measured package revision
[`d501f0e69`](https://github.com/Enntity/sparkchonk/tree/d501f0e69eff915affee90b8ce74466933385f15),
pinning Atlas commit
[`25c512e41`](https://github.com/Enntity/atlas/tree/25c512e415994fe68c5dfaae94a5889d1e5fd799),
tree `32e4ce2f25282460ba37016b0089def247db877f`) rebuilt cleanly from the public
[engine pin](../../install/atlas-source.json) on a single NVIDIA DGX Spark
(GB10 SM121, 128 GB unified memory, driver `580.196.07`, CUDA 13.0) governed by
[`sparkgov 0.1.3`](https://github.com/Enntity/sparkgov) (`--profile auto` →
`balanced`, uncapped dynamic boost, `0` panic events, `0` HW thermal trips).

Both modes ran from the same public binary
(`6b79401009f627b15fd8d0b1273cfc1141d067f9baad0d1cfdb9baefaaf0c202`) with the
verified 5-layer DFlash2 drafter
([`tlwu/NemoChonk-Nano-95B-A7B-DFlash2`](https://huggingface.co/tlwu/NemoChonk-Nano-95B-A7B-DFlash2)
pinned at `9ab9d4aa5aa89e631f4f2e8b640e96e03943abd6`) loaded automatically beside
the checkpoint and zero extra environment flags. Each mode completed all seven
SparkModelBench Protocol 4 (`57ad99037730`) lanes, all six
`NemoChonk-Nano-95B-A7B-Preview` capability probes (including the `1,048,575 + 1`
native 1M context probe and inline vision checks), and the reasoning supplement
(`reasoning_effort="max"` and `enable_thinking=false`) in one continuous server
session with zero restarts and zero harness errors.

## Headline comparison (1× DGX Spark, TP=1)

SparkIndex scores below reflect the current SparkModelBench board (`57ad990` +
`0.8.0`), where `0.8.0` (Spark) sets a new `100.0` ceiling (moving `0.7.0` Spark
to `98.0` and Sparkles v3.23.0 to `94.6`), while `0.7.0` (Strict Native) remains
the highest-scoring unchanged entry at `78.1` because this single `0.8.0`
(Strict Native) run scored `10/12` on RigMark Quality despite faster decode,
prefill, and concurrency.

| Benchmark | 0.7.0 (Strict, Native) | **0.8.0 (Strict, Native)** | 0.7.0 (Spark) | **0.8.0 (Spark)** |
|---|---:|---:|---:|---:|
| SparkIndex (current board) | **`78.1` (Best unchanged)** | `75.0` (`10/12` quality) | `98.0` | **`100.0` (#1 overall)** |
| Prompt NLL, short (46 passages) | `1.44846` | **`1.44846` (`-0.0002` vs ref)** | `1.45973` | **`1.46137` (`+0.0127`, green)** |
| Prompt NLL, long 32K (29,673 tok) | `0.64598` | **`0.64609` (`+0.0005` vs ref)** | `0.65813` | **`0.65739` (`+0.0118`, green)** |
| RigMark Quality (12 Docker tasks) | **`12/12` (`12/12` fin, `761.3 s`)** | `10/12` (`11/12` fin, `639.1 s`) | `12/12` (`12/12` fin, `410.5 s`) | **`12/12` (`12/12` fin, `483.0 s`)** |
| 2-hop needles (16K–131K, 24 queries) | `24/24` (`219.2 s`) | **`24/24` (`219.8 s`)** | `24/24` (`101.5 s`) | **`24/24` (`89.65 s`, `-11.7%`)** |
| RigMark Decode, code (5 runs) | `57.37` (`5/5`) | **`59.26` (`+3.3%`, `5/5`)** | `112.37` (`5/5`) | **`110.33` (`5/5`)** |
| RigMark Decode, prose (5 runs) | `57.77` (`5/5`) | **`60.41` (`+4.6%`, `5/5`)** | `113.10` (`5/5`) | **`114.44` (`+1.2%`, `5/5`)** |
| RigMark Decode, structured (5 runs) | `146.87` (`5/5`) | **`145.62` (`5/5`)** | `252.54` (`5/5`) | **`252.66` (`5/5`)** |
| Staggered C4 median wall / max gap (3 rounds) | `31.70 s` / `0.94 s` | **`31.72 s` / `0.92 s`** | `16.02 s` / `0.55 s` | **`15.21 s` / `0.51 s` (`-5.1%`)** |
| RigMark concurrency, C=4 / C=8 (3 rounds) | `130.9` / `205.5` tok/s | **`132.3` / `206.9` tok/s (`207.8` peak)** | `219.9` / `330.4` tok/s | **`219.7` / `330.9` tok/s (`340.8` peak)** |
| Cold prefill, 8K / 32K / 64K (3 pairs) | `4,362` / `4,515` / `4,375` | **`4,415` / `4,527` / `4,356`** | `9,350` / `9,839` / `9,581` | **`10,878` / `11,646` / `11,209` tok/s** |
| Cold prefill, 131K / 262K (3 pairs) | `4,075` / `3,353` tok/s | **`4,083` / `3,358` tok/s** | `9,210` / `8,338` tok/s | **`10,557` / `9,365` tok/s (`+12.3%–14.6%`)** |
| Warm prefix replay TTFT (8K–262K) | `0.039–0.048 s` (`5.42M`) | **`0.040–0.050 s` (`5.22M` tok/s)** | `0.019–0.030 s` (`8.64M`) | **`0.019–0.028 s` (`9.41M` tok/s, `10.07M` peak)** |
| Capability probes (text/chat/tools/reasoning/1M/vision) | `6/6` + supplement | **`6/6` passed + supplement** | `6/6` + supplement | **`6/6` passed + supplement** |
| KV pool (`auto`, 16 lanes, 32 slots) | `3,883,008` BF16 tok | **`3,883,008` BF16 tok (`41.08 GiB` free)** | `6,275,072` FP8 tok | **`6,078,464` FP8 tok (`37.35 GiB` free)** |

### Live HTTP sampled decode (`temperature=1.0`, `min_p=0.005`, 0.000000 KL exact lossless)

Single-request HTTP measurements (`n=1` per prompt, `max_tokens=512`,
`sampled_http.json` in each receipt directory; Spark sampled HTTP was recorded on
the same public `0.8.0` binary in a separate live server session after fixing an
omitted `stream_options.include_usage` flag in the first capture script).

| Mode & setting | `py_lru` | `sql` | `prose` | Mean |
|---|---:|---:|---:|---:|
| **0.8.0 Spark**, thinking on | `75.99` tok/s | `75.85` tok/s | `66.01` tok/s | **`72.62` tok/s** |
| **0.8.0 Spark**, `enable_thinking: false` | `70.68` tok/s | `106.09` tok/s | `73.66` tok/s | **`83.48` tok/s** |
| **0.8.0 Strict (Native)**, thinking on | `41.66` tok/s | `42.33` tok/s | `39.56` tok/s | **`41.18` tok/s** |
| **0.8.0 Strict (Native)**, `enable_thinking: false` | `72.68` tok/s | `54.85` tok/s | `40.65` tok/s | **`56.06` tok/s** |

### Tradeoffs and notes in 0.8.0

- **Prefill gains and thermal headroom:** Cold prefill in Spark `0.8.0` jumps
  `+16.3%` at 8K (`9,350 → 10,878 tok/s`), `+18.4%` at 32K (`9,839 → 11,646 tok/s`,
  over `10,550 tok/s` all the way through 131K), and `+12.3%` at 262K
  (`8,338 → 9,365 tok/s`). That prefills the 16K prompts in Staggered C4 fast
  enough to cut median C4 wall time from `16.02 s` to `15.21 s` (`0.50–0.51 s`
  max visible gap) and drops 24/24 two-hop needles from `101.54 s` to `89.65 s`.
  Under `sparkgov 0.1.3` (`balanced`, uncapped), Spark `0.8.0` recorded `8`
  software thermal clamps (`0` panics, `0` HW trips) and Strict `0.8.0` recorded
  `11` software thermal clamps (`0` panics, `0` HW trips).
- **Prompt NLL tradeoff in Spark mode:** The compact block-32 INT8 wide residual
  stream (`m >= 1024`) and wide-prefill MXFP8 router keep Prompt NLL green on both
  buckets (`1.46137`, `+0.0127` short; `0.65739`, `+0.0118` 32K — `0.00074` nats
  better on 32K than `0.7.0`, `0` non-finite) and run identically on serving
  prefill and prompt scoring.
- **Strict Native quality run variance (`10/12`):** Strict Native `0.8.0` matches
  `0.7.0` reference NLL (`1.44846` short / `0.64609` 32K) and improved decode
  (`59.3 / 60.4`), prefill (`4,415 / 4,527`), and concurrency (`132.3 / 206.9`),
  but on this single Protocol 4 run `go-worker-pool` hit the 300 s task timer
  (`324.6 s`, `acceptance` and `public_tests` passed before timeout) and
  `statement-redact` passed both hidden checks while missing `public`. Original
  receipts are preserved unmodified; `0.7.0` (Strict) remains the top-ranked
  unchanged entry on the board (`78.1`).
- **KV pool size in Spark mode:** Storing the fused `[18560, 3072]` GDP QKV,
  fused `[4608, 3072]` Sparse QKV, and 36 MXFP8 router copies reduces the auto
  FP8 KV pool slightly from `6,275,072` to `6,078,464` tokens (`37.35 GiB` free),
  still nearly 6× the 1M context window.

## What changed in 0.8.0

1. **16-warp `BN=256` dynamic-SMEM W4A4 routed MoE + 128-bit Blackwell BF16 atomic reduction** ([Atlas #61](https://github.com/Enntity/atlas/pull/61)):
   Replaces `up_ares16` and `down_col_bk128` with 16-warp `BN=256` kernels
   (`nano_w4a4_up_bm128_bn256` and `nano_w4a4_down_col_bn256_red` using `cp.async.cg`
   on activations and SM121 `red.relaxed.gpu.global.add.noftz.v4.bf16x2` fused
   weighted accumulation + `nano_rmsnorm_mxfp8_bf16`), eliminating `18.1 GB` of
   scattered `t(10)` writes and `10×` combine reads across 36 MoE layers.
2. **Block-32 INT8 wide residual stream + fused `o2` MXFP8 transition + MXFP8 wide-prefill router** ([Atlas #61](https://github.com/Enntity/atlas/pull/61)):
   Packs the 3-stream `[m, 3, 3072]` wide residual into block-32 INT8 + FP16
   scales inside existing `t(1)` storage (0 extra VRAM, streaming `.cs` accesses),
   emits `o2` MXFP8 directly from registers in attention transitions, and runs
   wide-prefill `gate.weight` routing in MXFP8 (`nano_route_bf16`), dropping
   `7.2 GB` of dead `o2` BF16 writes and `36` separate MXFP8 activation quant passes.
3. **Fused GDP `[18560, 3072]` NVFP4 QKV, fused Sparse `[4608, 3072]` MXFP8 QKV, L2-pinned MQA→MXFP8, and 1-pass `nano_ln_mxfp8`** ([Atlas #61](https://github.com/Enntity/atlas/pull/61)):
   Fuses GDP `wq/wk/wv/wo_gate/w_bd_nv4` into one `[18560, 3072]` NVFP4 GEMM
   consumed directly by `nano_gdp_chunk_tc_dv32_w16_strided` and
   `nano_gate_bf16_quant_strided`, fuses Sparse `wq/wk/wv` into `[4608, 3072]`
   MXFP8 consumed by `nano_cache_fp8_strided` and bit-exact
   `nano_online_mqa_fp8_mxfp8_strided`, and replaces 3-pass `nano_ln` with 1-pass
   register-cached `nano_ln` and bit-exact `nano_ln_mxfp8`.
4. **Adaptive L2-resident M-chunking on NVFP4 and MXFP8 GEMMs** ([Atlas #61](https://github.com/Enntity/atlas/pull/61)):
   Slices `m` on 128-row cuBLASLt scale-tile boundaries (`4096` for `n <= 4096`
   NVFP4 and MXFP8; `8192` for `n > 4096` NVFP4) so quantized activations stay
   inside GB10's 24 MB L2 across N-tiles at 32K–262K prompt lengths.

## Included receipts

- Spark (`--mode spark --profile auto`): [`CARD.md`](CARD.md), [`result.json`](result.json),
  [`concurrency.json`](concurrency.json), [`fidelity.json`](fidelity.json),
  [`needles.json`](needles.json), [`capabilities.json`](capabilities.json),
  [`capability_supplement.json`](capability_supplement.json),
  [`health-auto.json`](health-auto.json), [`sampled_http.json`](sampled_http.json).
- Strict Native (`--mode strict --profile auto`): [`strict/CARD.md`](strict/CARD.md),
  [`strict/result.json`](strict/result.json), [`strict/concurrency.json`](strict/concurrency.json),
  [`strict/fidelity.json`](strict/fidelity.json), [`strict/needles.json`](strict/needles.json),
  [`strict/capabilities.json`](strict/capabilities.json),
  [`strict/capability_supplement.json`](strict/capability_supplement.json),
  [`strict/health-auto.json`](strict/health-auto.json), [`strict/sampled_http.json`](strict/sampled_http.json).

## Build provenance and checksum verification

| Build | Binary SHA-256 (`target/release/examples/nemochonk`) |
|---|---|
| Public rebuild via `install/engine.py` (`25c512e41`, package `d501f0e69`) | `6b79401009f627b15fd8d0b1273cfc1141d067f9baad0d1cfdb9baefaaf0c202` |

Verify all receipt files from this directory with:

```bash
sha256sum --check SHA256SUMS
```
