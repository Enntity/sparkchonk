# SparkChonk 0.7.0 on one DGX Spark (sparkgov 0.1.3 dynamic boost)

These receipts verify **SparkChonk 0.7.0** (measured package revision
[`1550cd192`](https://github.com/Enntity/sparkchonk/tree/1550cd19238d61f0c3568390cd49198fe2eae7ad),
pinning Atlas commit
[`f25a2a102`](https://github.com/Enntity/atlas/tree/f25a2a1026a87ec48f43b652318fcee592838b5a),
tree `23374e58db44eff67e709fbc309fed5cf7678f95`) rebuilt cleanly from the public
[engine pin](../../install/atlas-source.json) on a single NVIDIA DGX Spark
(GB10 SM121, 128 GB unified memory, driver `580.196.07`, CUDA 13.0) governed by
[`sparkgov 0.1.3`](https://github.com/Enntity/sparkgov) (`--profile auto` →
`balanced`, uncapped dynamic boost, `0` HW thermal trips).

Both modes ran from the same public binary
(`b8837889bc67fb629270e638ae5276c24ef60dcdf031b60a8cc457710d63577f`) with the
verified 5-layer DFlash2 drafter
([`tlwu/NemoChonk-Nano-95B-A7B-DFlash2`](https://huggingface.co/tlwu/NemoChonk-Nano-95B-A7B-DFlash2)
pinned at `9ab9d4aa5aa89e631f4f2e8b640e96e03943abd6`) loaded automatically beside
the checkpoint and zero extra environment flags. Each mode completed all seven
SparkModelBench Protocol 4 (`fec85e331650`) lanes, all six
`NemoChonk-Nano-95B-A7B-Preview` capability probes (including the `1,048,575 + 1`
native 1M context probe and inline vision checks), a reasoning supplement
(`reasoning_effort="max"` and `enable_thinking=false`), and live HTTP sampled
decoding (`temperature=1.0`, `min_p=0.005`) in one continuous server session
with zero restarts and zero harness errors.

## Headline comparison (1× DGX Spark, TP=1)

SparkIndex scores below are computed on the current SparkModelBench board
(`fec85e3` + `0.7.0`), where `0.6.0` sits at `93.2` (Spark) and `76.0` (Strict
Native) after protocol 4 regrading.

| Benchmark | 0.6.0 (Strict, Native) | **0.7.0 (Strict, Native)** | 0.6.0 (Spark) | **0.7.0 (Spark)** |
|---|---:|---:|---:|---:|
| SparkIndex (current board) | `76.0` | **`79.0` (Best unchanged)** | `93.2` | **`100.0` (#1 overall)** |
| Prompt NLL, short (46 passages) | `1.44872` | **`1.44846` (`-0.0002` vs ref)** | `1.46139` | **`1.45973` (`+0.0110`, green)** |
| Prompt NLL, long 32K (29,673 tok) | `0.64561` | **`0.64598` (`+0.0004` vs ref)** | `0.65705` | **`0.65813` (`+0.0125`, green)** |
| RigMark Quality (12 Docker tasks) | `12/12`* (`11/12` fin) | **`12/12` (`12/12` fin, `761.3 s`)** | `12/12`* (`12/12` fin) | **`12/12` (`12/12` fin, `410.5 s`)** |
| 2-hop needles (16K–131K, 24 queries) | `24/24` (`224.0 s`) | **`24/24` (`219.2 s`)** | `24/24` (`119.5 s`) | **`24/24` (`101.5 s`, `-15.0%`)** |
| RigMark Decode, code (5 runs) | `52.81` (`4/5`) | **`57.37` (`+8.6%`, `5/5`)** | `87.42` (`5/5`) | **`112.37` (`+28.5%`, `5/5`)** |
| RigMark Decode, prose (5 runs) | `47.71` (`5/5`) | **`57.77` (`+21.1%`, `5/5`)** | `73.22` (`5/5`) | **`113.10` (`+54.5%`, `5/5`)** |
| RigMark Decode, structured (5 runs) | `79.07` (`5/5`) | **`146.87` (`+85.7%`, `5/5`)** | `141.18` (`5/5`) | **`252.54` (`+78.9%`, `5/5`)** |
| Staggered C4 median wall / max gap (3 rounds) | `32.59 s` / `0.95 s` | **`31.70 s` / `0.94 s`** | `16.91 s` / `1.08 s` | **`16.02 s` / `0.55 s` (`-49%` gap)** |
| RigMark concurrency, C=4 / C=8 (3 rounds) | `120.5` / `204.7` tok/s | **`130.9` / `205.5` tok/s (`211.5` peak)** | `199.3` / `300.2` tok/s | **`219.9` / `330.4` tok/s (`335.3` peak)** |
| Cold prefill, 8K / 32K / 64K (3 pairs) | `4,383` / `4,511` / `4,323` | **`4,362` / `4,515` / `4,375`** | `8,160` / `8,620` / `8,414` | **`9,350` / `9,839` / `9,581` tok/s** |
| Cold prefill, 131K / 262K (3 pairs) | `4,096` / `3,380` tok/s | **`4,075` / `3,353` tok/s** | `7,956` / `7,124` tok/s | **`9,210` / `8,338` tok/s (`+17.0%`)** |
| Warm prefix replay TTFT (8K–262K) | `0.04–0.10 s` (`2.65M`) | **`0.039–0.048 s` (`5.42M` tok/s)** | `0.02–0.07 s` (`3.64M`) | **`0.019–0.030 s` (`8.64M` tok/s)** |
| Capability probes (text/chat/tools/reasoning/1M/vision) | unprobed | **`6/6` passed + supplement** | unprobed | **`6/6` passed + supplement** |
| KV pool (`auto`, 16 lanes, 32 slots) | `3,670,016` BF16 tok | **`3,883,008` BF16 tok (`41.07 GiB` free)** | `6,029,312` FP8 tok | **`6,275,072` FP8 tok (`38.57 GiB` free)** |

\* `0.6.0` scored `11/12` under Protocol 3 and regraded to `12/12` under Protocol 4.

### Live HTTP sampled decode (`temperature=1.0`, `min_p=0.005`, 0.000000 KL exact lossless)

Single-request HTTP measurements (`n=1` per prompt, `max_tokens=512`,
`sampled_http.json` in each receipt directory).

| Mode & setting | `py_lru` | `sql` | `prose` | Mean |
|---|---:|---:|---:|---:|
| **0.7.0 Spark**, thinking on | `75.32` tok/s | `94.32` tok/s | `75.23` tok/s | **`81.62` tok/s (`+25.1%` vs 0.6.0)** |
| **0.7.0 Spark**, `enable_thinking: false` | `69.74` tok/s | `138.71` tok/s | `67.41` tok/s | **`91.95` tok/s (`+17.3%` vs 0.6.0)** |
| **0.7.0 Strict (Native)**, thinking on | `42.47` tok/s | `47.22` tok/s | `42.11` tok/s | **`43.93` tok/s (`+11.4%` vs 0.6.0)** |
| **0.7.0 Strict (Native)**, `enable_thinking: false` | `60.89` tok/s | `50.88` tok/s | `39.30` tok/s | **`50.36` tok/s (`+11.2%` vs 0.6.0)** |

### Tradeoffs and notes in 0.7.0

- **Steady-state thermals during full-suite runs:** Under `sparkgov 0.1.3`
  (`balanced`, uncapped), Spark 0.7.0 completed the entire 7-lane + 1M context
  suite with `0` thermal clamps and `0` HW thermal trips; cold prefill ran right
  after the 24-needle lane at steady-state `~80 °C` GPU (`9,839 tok/s` at 32K,
  versus `~10,117 tok/s` from a cold-start idle GPU). Strict Native 0.7.0
  triggered `20` `sparkgov` software thermal clamps (floor `2,205 MHz`) and `0`
  HW thermal trips during its 1,048,575-token pure-BF16 context probe.
- **FP8 KV + NVFP4 GDP drift in Spark mode:** Spark mode shifts Prompt NLL to
  `1.45973` short (`+0.0110` vs reference `1.4487`) and `0.65813` 32K (`+0.0125`
  vs reference `0.6456`), inside the `+0.015` green band with `0` non-finite
  tokens, `12/12` RigMark Quality, and `24/24` needles. Strict Native keeps
  unmodified checkpoint weights and pure BF16 KV (`1.44846` short / `0.64598`
  32K; the ~`0.0003` shift vs `0.6.0` comes from FIR-split BF16x2 conv
  reassociation in the chunked GDP kernel).
- **Single-sample variance in sampled HTTP (`n=1`):** Sampled throughput depends
  on per-draw token entropy and draft acceptance; `py_lru` without thinking
  landed at `69.74 tok/s` on this `n=1` draw while `sql` hit `138.71 tok/s`.

## What changed in 0.7.0

1. **560M DFlash2 drafter (`tlwu/NemoChonk-Nano-95B-A7B-DFlash2`) with adaptive `S=5/8/16` greedy + lossless tree sampled verification** ([Atlas #60](https://github.com/Enntity/atlas/pull/60)):
   Pins [`tlwu/NemoChonk-Nano-95B-A7B-DFlash2`](https://huggingface.co/tlwu/NemoChonk-Nano-95B-A7B-DFlash2/tree/9ab9d4aa5aa89e631f4f2e8b640e96e03943abd6)
   for both Spark and Strict modes, verifying adaptive `S=5/8/16` linear drafts at
   greedy C=1 and 0.000000-KL tree rejection sampling at `temperature > 0`
   against the active target recipe's 0-ULP certified LM head. Spark decode
   jumps to `112.4 / 113.1 / 252.5 tok/s`, and Strict Native lifts to
   `57.4 / 57.8 / 146.9 tok/s` (`15/15` gates).
2. **FIR-split 16-warp WY chunked GDP prefill, W4A4 `up_ares16` + `down_col_bk128` MoE, and bit-exact `combine_mxfp8`** ([Atlas #60](https://github.com/Enntity/atlas/pull/60)):
   Splits the conv FIR across 16 warps in BF16x2, hoists beta into `Rh`, writes
   direct BF16x2 `Th`, overlaps post-P2 async KQV prefetch, pads `w_bd` 96→128
   into dual NVFP4, upgrades routed MoE prefill to SM121 W4A4 `up_ares16` +
   `down_col_bk128` with bit-exact `combine_mxfp8`, and drops dead `t(2)` writes.
   Spark cold prefill reaches `9,350 / 9,839 / 9,581 / 9,210 / 8,338 tok/s`
   across 8K–262K and 2-hop needles drop to `101.5 s`.
3. **Register-only E2M1 MoE decode, 128B 4x-ILP sparse FC2 v3, zero-idle-warp GDP decode, and streaming recurrent state** ([Atlas #60](https://github.com/Enntity/atlas/pull/60)):
   Eliminates `s_pair` SMEM bank conflicts in `w1/w2` decode via hardware
   `cvt.rn.f16x2.e2m1x2` register dequant, adds 128-channel `uint4` heavy TC MoE
   and 128B full-cache-line 4x-ILP `nano_moe_sparse_w2_v3` for batched `rows > 2`,
   removes idle warps in `tc16/tc32_tiled_w4` (`K=1536`) and `_w6` (`K=768`),
   and streams GDP recurrent state with `ld.cs`/`st.cs` + CTA-hoisted `s_g`.
   Spark C=8 rises to `330.4 tok/s` (`335.3` peak), Staggered C4 drops to
   `16.02 s` (`0.55 s` max visible gap), and Strict C=4 reaches `130.9 tok/s`.
4. **Startup CUDA graph pre-capture and cached raw-completion IPC wire encoding** ([Atlas #60](https://github.com/Enntity/atlas/pull/60), `install/`):
   Pre-captures `m=1` and `m=8` lane graphs at startup, enables sparse NVFP4 `w2`
   at `m=1`, and caches base64 wire lines on repeated raw completions. Warm
   replay TTFT drops to `0.019–0.030 s` (`8.64M tok/s`) in Spark and
   `0.039–0.048 s` (`5.42M tok/s`) in Strict.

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
| Public rebuild via `install/engine.py` (`f25a2a102`, package `1550cd192`) | `b8837889bc67fb629270e638ae5276c24ef60dcdf031b60a8cc457710d63577f` |

Verify all receipt files from this directory with:

```bash
sha256sum --check SHA256SUMS
```
