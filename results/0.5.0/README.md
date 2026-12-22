# SparkChonk 0.5.0 on one DGX Spark (sparkgov 0.1.3 dynamic boost)

These receipts verify **SparkChonk 0.5.0** (Atlas commit
[`97a02c302`](https://github.com/Enntity/atlas/tree/97a02c302c6ef1cea2610451278aa152488b9710),
tree `8212e42ba190ba21fe693af6463b778a071e29b4`) rebuilt cleanly from the public
[engine pin](../../install/atlas-source.json) on a single NVIDIA DGX Spark
(GB10 SM121, 128 GB unified memory, driver `580.196.07`, CUDA 13.0) running
under [`sparkgov 0.1.3`](https://github.com/Enntity/sparkgov) (`--profile auto`
→ `balanced`, uncapped dynamic boost: `2,600 MHz` peak, `93.24 W` peak, `85.0 °C`
GPU peak, `0` panic events, `0` HW thermal trips).

Both modes ran from the same public binary
(`99665abc469903385084e2d13a6934abfb33fd54f5139758ab5a3cdac8c9ad3c`) with the
verified DFlash2 drafter
([`TensorFold/NemoChonk-Nano-95B-A7B-DFlash2`](https://huggingface.co/TensorFold/NemoChonk-Nano-95B-A7B-DFlash2)
pinned at `58774b4a72a121a0ed1dfdb33de1504649b11a3f`) loaded automatically beside
the checkpoint and zero extra environment flags across all seven SparkModelBench
lanes plus live HTTP sampled decoding (`temperature=1.0`, `min_p=0.005`).

## Headline comparison (1× DGX Spark, TP=1)

| Benchmark | 0.4.0 (Strict, Native) | **0.5.0 (Strict, Native)** | 0.4.0 (Spark) | **0.5.0 (Spark)** |
|---|---:|---:|---:|---:|
| SparkIndex (current board) | `74.4` | **`76.9` (🟢 Native)** | `90.3` | **`88.2` (0-ULP head, BF16 KV)** |
| Prompt NLL, short (46 passages) | `1.44872` | **`1.44872` (exact ref)** | `1.46138` | **`1.46065` (`+0.0119`, green)** |
| Prompt NLL, long 32K (29,673 tok) | `0.64561` | **`0.64561` (exact ref)** | `0.64889` | **`0.65114` (`+0.0055`, green)** |
| RigMark Quality (12 Docker tasks) | `9/12` (`11/12` fin) | **`10/12` (`11/12` fin)** | `11/12` (`12/12` fin) | **`10/12` (`12/12` fin)** |
| 2-hop needles (16K–131K, 24 queries) | `24/24` (`226.7 s`) | **`24/24` (`223.6 s`)** | `24/24` (`156.5 s`) | **`24/24` (`156.0 s`)** |
| RigMark Decode, code (5/5 gates) | `45.13` tok/s | **`48.30` tok/s (`+7.0%`)** | `75.53` tok/s | **`76.84` tok/s (`+1.7%`)** |
| RigMark Decode, prose (5/5 gates) | `42.35` tok/s | **`46.03` tok/s (`+8.7%`)** | `72.67` tok/s | **`65.80` tok/s** |
| RigMark Decode, structured (5/5 gates) | `76.15` tok/s | **`80.22` tok/s (`+5.3%`)** | `117.99` tok/s | **`120.16` tok/s (`+1.8%`)** |
| Staggered C4 median wall / max gap | `33.21 s` / `0.94 s` | **`32.73 s` / `0.95 s`** | `21.57 s` / `0.80 s` | **`21.74 s` / `0.81 s`** |
| RigMark concurrency, C=4 / C=8 | `114.3` / `185.4` tok/s | **`119.8` / `188.8` tok/s** | `188.0` / `285.5` tok/s | **`187.2` / `276.5` tok/s** (`300.3` peak) |
| Cold prefill, 8K / 32K / 64K | `4,372` / `4,522` / `4,358` | **`4,318` / `4,469` / `4,301`** | `6,287` / `6,513` / `6,143` | **`6,365` / `6,560` / `6,173` tok/s** |
| Cold prefill, 131K / 262K | `4,017` / `3,020` tok/s | **`4,001` / `3,330` tok/s (`+10.3%`)** | `5,485` / `4,252` tok/s | **`5,520` / `4,303` tok/s** |
| Warm prefix replay TTFT (8K–262K) | `0.04–0.10 s` | **`0.04–0.10 s`** (`2.70M` tok/s) | `0.03–0.06 s` | **`0.03–0.08 s`** (`3.47M` tok/s) |
| KV pool (`auto`, 16 lanes, 32 slots) | `4,194,304` BF16 tok | **`3,670,016` BF16 tok** (`41.7 GiB` free) | `4,472,832` BF16 tok | **`3,883,008` BF16 tok** (`44.1 GiB` free) |

### Live HTTP sampled decode (`temperature=1.0`, `min_p=0.005`, 0.000000 KL exact lossless)

Single-request HTTP measurements (n=1 per prompt, `max_tokens=512`, `sampled_http.json` in each receipt directory). Without Tree-DFlash2 speculation, sampled decode on one DGX Spark runs at ~`38 tok/s` in Spark mode and ~`21 tok/s` in Strict mode.

| Mode & setting | `py_lru` | `sql` | `prose` | Mean |
|---|---:|---:|---:|---:|
| **0.5.0 Spark**, thinking on | `65.8` tok/s | `57.5` tok/s | `50.7` tok/s | **`58.0` tok/s** |
| **0.5.0 Spark**, `enable_thinking: false` | `71.2` tok/s | `77.6` tok/s | `49.8` tok/s | **`66.2` tok/s** |
| **0.5.0 Strict (Native)**, thinking on | `43.3` tok/s | `40.6` tok/s | `34.9` tok/s | **`39.6` tok/s** |
| **0.5.0 Strict (Native)**, `enable_thinking: false` | `61.9` tok/s | `38.4` tok/s | `33.1` tok/s | **`44.5` tok/s** |

### Honest tradeoffs in 0.5.0

- **Spark SparkIndex (`88.2` vs `90.3` in 0.4.0):** `0.5.0` enables the 0-ULP certified LM head by default in Spark mode (carrying forward `0.4.1`), whereas `0.4.0` used the 2-bit Q2 target screen. That exact head path shifts `payment-recovery` from pass to fail on the single-run RigMark Quality suite (`10/12` vs `11/12`, `-1.6` SparkIndex points; all `12/12` tasks still finished cleanly) and accounts for the prose median delta (`65.8` vs `72.7` tok/s; range `65.1–75.8`), while `code` (`76.84`), `structured` (`120.16`), cold prefill at every depth (`8K–262K`), and needles (`156.0 s`) are all faster than `0.4.0`.
- **DFlash2 greedy routing:** Testing `DFlash2` on greedy C=1 regressed RigMark code/prose decode (`52.8 / 51.5` tok/s) because fixed `S=6` verification reads ~108 routed experts per round even when acceptance drops. `0.5.0` therefore routes greedy requests to native built-in MTP (adaptive linear MTP-7 in Spark, Dynamic Beam Tree-MTP in Strict) and routes sampled (`temperature > 0`) requests to Tree-DFlash2 (`S=6, tau=1.55`), where built-in MTP cannot speculate.
- **KV pool headroom:** Holding the dual certified LM head (`433 MiB` AffQ4 + `805 MiB` INT8) and the 5-layer MSE-NVFP4 DFlash2 drafter reduces the `auto` BF16 KV pool by ~`0.5–0.6M` tokens (`3.88M` Spark / `3.67M` Strict, still >`3.6×` a full 1M context window). Pass `--no-drafter` or `NO_DRAFTER=1` to reclaim the drafter memory.

## What changed in 0.5.0

1. **CUDA-graph Tree-DFlash2 speculative drafter for sampled chat** ([Atlas #56](https://github.com/Enntity/atlas/pull/56)):
   Integrates `TensorFold/NemoChonk-Nano-95B-A7B-DFlash2` with a 5-layer MSE-NVFP4 body, 12-warp SMEM-tiled Flash-GQA (`df2_block_attn_dev`), a 128K full-ASCII Tekken AffQ4 shortlist head, multi-branch tree verification kernels (`nano_conv_tree`, `nano_gdp_tree`, `nano_mqa_tree`), and exact 0.000000-KL FP64 stochastic tree rejection sampling (`lm_head_cert_q4_tree_sample`) with in-graph `mtp_layers.0` priming for zero-stall concurrency handoff.
2. **In-graph Dynamic Beam Tree-MTP for Strict (Native) greedy decode** ([Atlas #57](https://github.com/Enntity/atlas/pull/57)):
   Extracts top-4 calibrated probabilities from existing Q2-refined MTP draft scores (`nano_best_draft_topk`), dynamically expands top-2 beams inside `mtp_layers.0` using scratch `tree_kv[8]`, builds the highest-probability prefix-closed DFS verification tree on device (`nano_mtp_tree_build_final`), and switches adaptively between `(B=2, D=3, S=8)` and `(B=1, D=7, S=8)` inside captured CUDA graphs. This lifts Strict (Native) decode by `+7.0%` code (`48.30`), `+8.7%` prose (`46.03`), and `+5.3%` structured (`80.22`) using zero external drafter weights.
3. **Dual 0-ULP certified LM head sidecar (`cert_q4` + `cert_int8`)** ([Atlas #57](https://github.com/Enntity/atlas/pull/57)):
   Keeps the fast `433 MiB` block-64 AffQ4 sidecar (`-1.36 ms/round`) for greedy linear MTP (C1/C2/C4/C8) while routing `tree_mode` and `temperature > 0` sampling to the companion `805 MiB` INT8 sidecar so multi-branch tree verification runs with `0.0%` BF16 overflow fallback.
4. **Automatic SHA-256-verified drafter fetch and CLI controls**:
   `./start.sh download`, `./start.sh verify`, and `./start.sh up` fetch and verify all 11 checkpoint + drafter files; pass `--drafter PATH` or `--no-drafter` (`NO_DRAFTER=1`) to override.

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
| Public rebuild via `install/engine.py` (`97a02c302`) | `99665abc469903385084e2d13a6934abfb33fd54f5139758ab5a3cdac8c9ad3c` |

Verify all receipt files from this directory with:

```bash
sha256sum --check SHA256SUMS
```
