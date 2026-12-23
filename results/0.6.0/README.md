# SparkChonk 0.6.0 on one DGX Spark (sparkgov 0.1.3 dynamic boost)

These receipts verify **SparkChonk 0.6.0** (Atlas commit
[`06545bcb3`](https://github.com/Enntity/atlas/tree/06545bcb34bc974e5fad4f2ee7f09d5ff81c9e99),
tree `60e221441f1ff97eabb92227aeabba604f643fe6`) rebuilt cleanly from the public
[engine pin](../../install/atlas-source.json) on a single NVIDIA DGX Spark
(GB10 SM121, 128 GB unified memory, driver `580.196.07`, CUDA 13.0) running
under [`sparkgov 0.1.3`](https://github.com/Enntity/sparkgov) (`--profile auto`
→ `balanced`, uncapped dynamic boost: `2,600 MHz` peak, `85.0 °C` GPU peak,
`0` panic events, `0` HW thermal trips).

Both modes ran from the same public binary
(`f097a9bc7374467745be907da1821762d638103239a7e87bbfad349ea4528622`) with the
verified DFlash2 drafter
([`TensorFold/NemoChonk-Nano-95B-A7B-DFlash2`](https://huggingface.co/TensorFold/NemoChonk-Nano-95B-A7B-DFlash2)
pinned at `58774b4a72a121a0ed1dfdb33de1504649b11a3f`) loaded automatically beside
the checkpoint and zero extra environment flags across all seven SparkModelBench
Protocol 3 (`f69e4fda7cc9`) lanes plus live HTTP sampled decoding
(`temperature=1.0`, `min_p=0.005`).

## Headline comparison (1× DGX Spark, TP=1)

SparkIndex values below use the current SparkModelBench board (`f69e4fd` +
`0.6.0`), where `0.5.0` scores `86.9` (Spark) and `75.5` (Strict Native). Note
that `0.5.0` ran under Protocol 2 (`8,192` quality token cap) while `0.6.0` ran
under Protocol 3 (`16,384` quality cap plus upstream `payment-recovery` and
`security-boundary` grader fixes).

| Benchmark | 0.5.0 (Strict, Native) | **0.6.0 (Strict, Native)** | 0.5.0 (Spark) | **0.6.0 (Spark)** |
|---|---:|---:|---:|---:|
| SparkIndex (current board) | `75.5` | **`77.0` (🟢 Native)** | `86.9` | **`95.6` (#1 overall)** |
| Prompt NLL, short (46 passages) | `1.44872` | **`1.44872` (exact ref)** | `1.46065` | **`1.46139` (`+0.0127`, green)** |
| Prompt NLL, long 32K (29,673 tok) | `0.64561` | **`0.64561` (exact ref)** | `0.65114` | **`0.65705` (`+0.0114`, green)** |
| RigMark Quality (12 Docker tasks) | `10/12` (`11/12` fin) | **`11/12` (`11/12` fin)** | `10/12` (`12/12` fin) | **`11/12` (`12/12` fin)** |
| 2-hop needles (16K–131K, 24 queries) | `24/24` (`223.6 s`) | **`24/24` (`224.0 s`)** | `24/24` (`156.0 s`) | **`24/24` (`119.5 s`, `-23.4%`)** |
| RigMark Decode, code | `48.30` (`5/5`) | **`52.81` (`+9.3%`, `4/5`)** | `76.84` (`5/5`) | **`87.42` (`+13.8%`, `5/5`)** |
| RigMark Decode, prose | `46.03` (`5/5`) | **`47.71` (`+3.7%`, `5/5`)** | `65.80` (`5/5`) | **`73.22` (`+11.3%`, `5/5`, `97.8` peak)** |
| RigMark Decode, structured | `80.22` (`5/5`) | **`79.07` (`5/5`)** | `120.16` (`5/5`) | **`141.18` (`+17.5%`, `5/5`)** |
| Staggered C4 median wall / max gap | `32.73 s` / `0.95 s` | **`32.59 s` / `0.95 s`** | `21.74 s` / `0.81 s` | **`16.91 s` / `1.08 s` (`-22.2%`)** |
| RigMark concurrency, C=4 / C=8 | `119.8` / `188.8` tok/s | **`120.5` / `204.6` tok/s (`+8.4%`)** | `187.2` / `276.5` tok/s | **`199.3` / `300.2` tok/s (`303.9` peak)** |
| Cold prefill, 8K / 32K / 64K | `4,318` / `4,469` / `4,301` | **`4,383` / `4,511` / `4,323`** | `6,365` / `6,560` / `6,173` | **`8,160` / `8,620` / `8,414` tok/s** |
| Cold prefill, 131K / 262K | `4,001` / `3,330` tok/s | **`4,096` / `3,380` tok/s** | `5,520` / `4,303` tok/s | **`7,956` / `7,124` tok/s (`+65.6%`)** |
| Warm prefix replay TTFT (8K–262K) | `0.04–0.10 s` | **`0.04–0.10 s`** (`2.65M` tok/s) | `0.03–0.08 s` | **`0.02–0.07 s`** (`3.64M` tok/s) |
| KV pool (`auto`, 16 lanes, 32 slots) | `3,670,016` BF16 tok | **`3,670,016` BF16 tok** (`38.65 GiB` free) | `3,883,008` BF16 tok | **`6,029,312` FP8 tok** (`36.96 GiB` free) |

### Live HTTP sampled decode (`temperature=1.0`, `min_p=0.005`, 0.000000 KL exact lossless)

Single-request HTTP measurements (n=1 per prompt, `max_tokens=512`,
`sampled_http.json` in each receipt directory).

| Mode & setting | `py_lru` | `sql` | `prose` | Mean |
|---|---:|---:|---:|---:|
| **0.6.0 Spark**, thinking on | `76.67` tok/s | `63.31` tok/s | `55.83` tok/s | **`65.27` tok/s (`+12.5%` vs 0.5.0)** |
| **0.6.0 Spark**, `enable_thinking: false` | `98.61` tok/s | `80.73` tok/s | `55.89` tok/s | **`78.41` tok/s (`+18.5%` vs 0.5.0)** |
| **0.6.0 Strict (Native)**, thinking on | `41.99` tok/s | `40.49` tok/s | `35.78` tok/s | **`39.42` tok/s** |
| **0.6.0 Strict (Native)**, `enable_thinking: false` | `56.18` tok/s | `46.85` tok/s | `32.86` tok/s | **`45.30` tok/s** |

### Tradeoffs and notes in 0.6.0

- **FP8 E4M3 KV cache in Spark mode:** Spark mode now stores the shared KV cache
  in FP8 E4M3 (`768 B/tok` vs `1,536 B/tok` in BF16), raising the `auto` KV pool
  from `3.88M` to `6.03M` tokens while cutting long-context decode and prefill
  bandwidth. Prompt NLL shifts from `1.46065 / 0.65114` (`0.5.0`) to
  `1.46139 / 0.65705` (`+0.0127` short / `+0.0114` 32K vs Strict Native), staying
  inside the `+0.015` green tolerance with `24/24` 2-hop needles in `119.52 s`
  and `11/12` RigMark Quality. **Strict (Native)** keeps pure BF16 KV and
  bit-exact reference NLL (`1.44872 / 0.64561`).
- **Strict decode gates (`14/15`):** On one of the five random RigMark `code`
  nonces (run 4), unmodified Strict generation hit the `8,192`-token decode cap
  (`4/5` gates on `code`, `5/5` on `prose` and `structured`). All five runs
  delivered `51.4–54.2 tok/s` (`52.81` median, `+9.3%` over `0.5.0` Strict),
  and Strict concurrency reached `204.65 tok/s` at C=8 (`+8.4%`).
- **Protocol 3 quality changes:** Both `0.6.0` modes scored `11/12` under
  SparkModelBench Protocol 3 (`16,384` response cap, comma-tolerant
  `payment-recovery`, fairer `security-boundary` refusal checks); `statement-redact`
  finished cleanly in both modes and failed hidden checks.

## What changed in 0.6.0

1. **16-warp double-buffered `cp.async` WY tensor-core GDP prefill** ([Atlas #58](https://github.com/Enntity/atlas/pull/58)):
   Replaces the scalar/8-warp chunked GDP kernel with `nano_gdp_chunk_tc_dv32_w16`
   using `ldmatrix.x4/.x2/.trans`, parallel warp-8 prefix scan with `__expf`,
   idle-warp V-conv overlap, fused `w_bd`, and BF16 `y_out`.
2. **Arbitrary-`m` fused transition+quantize kernels and 2-term/1-term split at layer 7** ([Atlas #58](https://github.com/Enntity/atlas/pull/58)):
   Removes the `m % 128 == 0` guard that silently bypassed fused prefill quantization
   on odd `len - 1` prompt lengths (`8191`, `16383`, `32767`), adds zero-output
   `fuse_ffn_nv4` for all 36 `shared_experts.w1` layers, and sets `NANO_PREFILL_MX=7`
   default with `32,768` prefill tile (`8,192` SRPF quantum). Cold prefill jumps
   `+28%` to `+66%` (`8,160 / 8,620 / 8,414 / 7,956 / 7,124 tok/s`) and Staggered
   C4 drops from `21.74 s` to `16.91 s`.
3. **FP8 E4M3 KV cache, u8 rank indexer, and 16-head TC decode MQA** ([Atlas #58](https://github.com/Enntity/atlas/pull/58)):
   Spark mode stores `768 B/tok` FP8 E4M3 KV with a 1-byte u8 rank indexer,
   8-warp histogram top-2048 selector, and fused 16-head FP8/FP16 tensor-core
   decode MQA (`nano_mqa_fp8_kv_tc`).
4. **Hardware FP16-MMA NVFP4 decode + 128B-aligned ReLU²-sparse `w2`** ([Atlas #58](https://github.com/Enntity/atlas/pull/58)):
   Uses SM121 hardware `cvt.rn.f16x2.e2m1x2`/`e4m3x2` FP16 MMA in tiled W4A16
   GDP decode (`nano_w4a16_gemv_tc8/16/32_tiled`) and 128B full-cache-line
   single-pass 8-row sparse `w2` (`NTILES=3`, hoisted scales) benefiting both
   Spark and Strict modes.
5. **Zero-SMEM G64 Q2 draft head, MXFP8 MTP, ratio-EMA adaptive `K`, and hysteresis Tree-DFlash2** ([Atlas #58](https://github.com/Enntity/atlas/pull/58)):
   Replaces the draft head with a register-ALU G64 Q2 kernel over a 196K/131K
   Tekken CDF vocab, runs built-in MTP in MXFP8 (`NANO_MTP_NV4=0`), adopts
   unbiased ratio-EMA adaptive `K` (`16.0 + 3.3*K`), gates DFlash2 prefill tap
   ingestion (`NANO_DF2_PREFILL_CTX=512`, `0` on `max_tokens == 1`), and adds
   per-lane 3-round hysteresis (`p_hat >= 0.80`, `streak >= 3`) switching into
   `Tree-DFlash2 S=8` on highly predictable greedy streams.
6. **Front-end latency trims (`install/`)**:
   Defaults Spark `--prefill` to `32768`, adds bounded LRU caches for chat and
   raw prompt tokenization, skips the 3 ms batch-coalesce sleep on `max_tokens <= 1`,
   and sends compact JSON over the runner pipe.

## Included receipts

- Spark (`--mode spark --profile auto`): [`CARD.md`](CARD.md), [`result.json`](result.json),
  [`concurrency.json`](concurrency.json), [`fidelity.json`](fidelity.json),
  [`needles.json`](needles.json), [`health-auto.json`](health-auto.json),
  [`sampled_http.json`](sampled_http.json).
- Strict Native (`--mode strict --profile auto`): [`strict/CARD.md`](strict/CARD.md),
  [`strict/result.json`](strict/result.json), [`strict/concurrency.json`](strict/concurrency.json),
  [`strict/fidelity.json`](strict/fidelity.json), [`strict/needles.json`](strict/needles.json),
  [`strict/health-auto.json`](strict/health-auto.json), [`strict/sampled_http.json`](strict/sampled_http.json).

## Build provenance and checksum verification

| Build | Binary SHA-256 (`target/release/examples/nemochonk`) |
|---|---|
| Public rebuild via `install/engine.py` (`06545bcb3`) | `f097a9bc7374467745be907da1821762d638103239a7e87bbfad349ea4528622` |

Verify all receipt files from this directory with:

```bash
sha256sum --check SHA256SUMS
```
