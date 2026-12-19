# SparkChonk 0.3.0 on one DGX Spark (2,200 MHz house ceiling)

These receipts verify **SparkChonk 0.3.0** (Atlas commit
[`5623e168e`](https://github.com/Enntity/atlas/tree/5623e168eb51617178ca84729aca161b84bc0bb9),
tree `c0508eb592e8c40354c16aa4cbe29756c8c61937`, package commit
`292c520d8c5ccdf3a92344f8fa882dccd72149fb`) rebuilt cleanly from the public
[engine pin](../../install/atlas-source.json) on a single NVIDIA DGX Spark
(GB10 SM121, 128 GB unified memory, driver `580.178.04`, CUDA 13.0) under the
2,200 MHz house GPU clock ceiling.

Both modes were measured from the exact same public binary
(`f70349cd528b9b12fc8768a4e6354adaf7eece9bc818a51d5074c28b8475990b`) across all
seven SparkModelBench lanes:

- **Spark (`--mode spark`, default)**: `1,892` active 1 Hz clock samples
  (`min 2,184 MHz`, `median 2,190 MHz`, `peak 2,197 MHz`), **`94.0` SparkIndex**
  (**#1 overall** on NemoChonk-Nano).
- **Strict (`--mode strict`, Native)**: `2,851` active 1 Hz clock samples
  (`min 2,184 MHz`, `median 2,190 MHz`, `peak 2,190 MHz`), **`81.8` SparkIndex**
  (first and only **Native** run on NemoChonk-Nano, establishing the official
  prompt NLL reference anchor).

## Headline comparison (all 2,200 MHz, 1× DGX Spark, TP=1)

| Benchmark | 0.2.0 (Spark) | **0.3.0 (Strict, Native)** | **0.3.0 (Spark)** |
|---|---:|---:|---:|
| SparkIndex (public board) | `89.3` | **`81.8` (🟢 Native)** | **`94.0` (#1 overall)** |
| Prompt NLL, short (46 passages) | `1.45212` | **`1.44872` (reference)** | **`1.45868` (`+0.0100`, green)** |
| Prompt NLL, long 32K (29,673 tok) | `0.64620` | **`0.64561` (reference)** | **`0.65108` (`+0.0055`, green)** |
| RigMark Quality (12 Docker tasks) | `11/12` | **`11/12`** | **`11/12` (12/12 finished)** |
| 2-hop needles (16K–131K, 24 queries) | `24/24` (`173.8 s`) | **`24/24` (`239.4 s`)** | **`24/24` (`162.6 s`)** |
| RigMark Decode, code (5/5 gates) | `59.06` tok/s | **`43.78`** tok/s | **`70.96`** tok/s (`+20.1%`) |
| RigMark Decode, prose (5/5 gates) | `54.95` tok/s | **`40.38`** tok/s | **`66.64`** tok/s (`+21.3%`) |
| RigMark Decode, structured (5/5 gates) | `68.42` tok/s | **`69.68`** tok/s | **`104.11`** tok/s (`+52.2%`) |
| Staggered C4 median wall / max gap | `29.78 s` / `0.53 s` | **`34.61 s` / `1.70 s`** | **`23.40 s` / `1.46 s`** (`-21.4%`) |
| RigMark concurrency, C=4 / C=8 | `162.3` / `256.6` tok/s | **`113.0` / `192.1`** tok/s | **`166.3` / `240.6`** tok/s |
| Cold prefill, 8K / 32K / 64K | `5,643` / `5,869` / `5,476` | **`4,073` / `4,238` / `4,118`** | **`6,056` / `6,181` / `5,890`** |
| Cold prefill, 131K / 262K | `4,790` / `3,030` tok/s | **`3,839` / `3,195`** tok/s | **`5,333` / `4,208`** tok/s (`+38.9%`) |
| Warm prefix replay TTFT (8K–262K) | `0.03–0.08 s` | **`0.05–0.09 s`** | **`0.03–0.08 s`** (`3.33M` tok/s @ 262K) |
| KV pool (`auto`, 16 lanes, 32 slots) | `4,653,056` BF16 tok | **`4,243,456` BF16 tok** | **`4,587,520` BF16 tok** |

## What changed in 0.3.0

1. **Unchained Strict (Native) mode**: Zero target weight requantization and
   pure BF16 KV cache, now unlocked with 16 active lanes, 32 resident session
   slots, a 1M dynamic BF16 KV pool (`4.24M` mapped tokens), wide prefill
   (`tile=16384`, 13.7× faster than legacy Strict), a **0-ULP mathematically
   certified INT8-sidecar + Cauchy-Schwarz exact upper-bound LM head**
   (`lm_head_cert_int8` with in-graph exact BF16 overflow fallback), and
   target-verified lossless adaptive MTP (`K=1..5`). Strict `C=8` reaches
   `192.1 tok/s` with unmodified checkpoint weights.
2. **Adaptive MTP-5 (`K=1..5`) + split 196K/65K draft vocab**: Single-lane
   speculation adapts `K=1..5` (and `K=2` at `C=2`, `K=1` at `C=3..16`) using
   official MXFP8 `mtp_layers.0` and a split draft vocabulary (`196,608` on step
   0 for 99.2% Tekken coverage, `65,536` on steps 1..4), lifting Spark decode by
   +20% to +52% over `0.2.0`.
3. **Dedicated `M <= 8` (`NT=1`) persistent MoE & coalesced SMEM router**:
   `nano_moe_tc_w1_nt1` / `nano_moe_tc_w2_nt1`, SMEM-staged `lm_head_q2_screen_8/16`,
   coalesced `uint4` SMEM `nano_router_tc`, and bit-exact `uint2` `nano_read` /
   `nano_transition`.
4. **2-pass bit-exact top-2048 radix selector (`nano_fast_topk2048`) +
   selective W4A4 GDP prefill + SRPF chunk packing**: Cuts long-context radix
   selection from 7 passes (3 uncoalesced) to 2 coalesced passes (bit-identical
   indices, boosting 262K cold prefill by +38.9% in Spark and +24.9% in Strict),
   runs native SM121 W4A4 on the 32 NVFP4 GDP layers in Spark wide prefill, and
   uses shortest-remaining-prefill-first chunking (`quantum=8192` Spark / `6144`
   Strict) to drop Spark Staggered C4 to `23.40 s`.

## Included receipts

- Spark (`--mode spark --profile auto`): [`CARD.md`](CARD.md), [`result.json`](result.json),
  [`concurrency.json`](concurrency.json), [`fidelity.json`](fidelity.json),
  [`needles.json`](needles.json), [`health-auto.json`](health-auto.json),
  [`sessions.jsonl`](sessions.jsonl), [`tools.jsonl`](tools.jsonl).
- Strict Native (`--mode strict --profile auto`): [`strict/CARD.md`](strict/CARD.md),
  [`strict/result.json`](strict/result.json), [`strict/concurrency.json`](strict/concurrency.json),
  [`strict/fidelity.json`](strict/fidelity.json), [`strict/needles.json`](strict/needles.json),
  [`strict/health-auto.json`](strict/health-auto.json), [`strict/tools.jsonl`](strict/tools.jsonl).

## Build provenance and checksum verification

| Build | Binary SHA-256 (`target/release/examples/nemochonk`) |
|---|---|
| Public rebuild via `install/engine.py` (`5623e168e`) | `f70349cd528b9b12fc8768a4e6354adaf7eece9bc818a51d5074c28b8475990b` |

Verify all receipt files from this directory with:

```bash
sha256sum --check SHA256SUMS
```
