# SparkChonk 0.2.0 on one DGX Spark (2,200 MHz house ceiling)

These receipts verify **SparkChonk 0.2.0** (Atlas commit
[`fe5a81782`](https://github.com/Enntity/atlas/tree/fe5a81782566ab71680012e521a7d602cdc6bd86),
tree `9e17b147b236664a3ebbcb81ceb49f7afebae3d7`, package commit
`ec4da50864ffb66d936431c6ef20b4ae003bf154`) rebuilt cleanly from the public
[engine pin](../../install/atlas-source.json) on a single NVIDIA DGX Spark
(GB10 SM121, 128 GB unified memory, driver `580.178.04`, CUDA 13.0) under the
2,200 MHz house GPU clock ceiling (`2,237` active 1 Hz samples: min `2,184 MHz`,
median `2,190 MHz`, max `2,190 MHz`).

## Headline comparison vs SparkChonk 0.2.0-rc.1 (both 2,200 MHz, 1× DGX Spark)

| Benchmark | 0.2.0-rc.1 (Spark) | **0.2.0 (Spark)** | Change |
|---|---:|---:|---:|
| Short prompt NLL (46 passages, 22,711 tok) | `1.50727` (`+0.0585` vs Strict) | **`1.45212` (`+0.0033` vs Strict)** | **-94.3% gap vs Strict** |
| Long 32K prompt NLL (29,673 tok) | `0.68513` | **`0.64620`** | **`-0.0389` nats** |
| RigMark concurrency, C=1 / C=2 | `61.51` / `90.55` tok/s | `56.93` / **`97.02`** tok/s | `-7.4%` / **`+7.1%`** |
| RigMark concurrency, C=4 / C=8 | `122.97` / `120.70` tok/s | **`162.26` / `256.62` tok/s** | **`+32.0%` / `2.13×`** |
| RigMark C=8 median stream TTFT | `4.73 s` | **`0.40 s`** | **`-91.5%`** |
| Staggered C4 wall / max visible gap | `44.26 s` / `1.43 s` | **`29.78 s` / `0.53 s`** | **`-32.7%` / `-62.9%`** |
| Cold prefill, 8K / 32K / 64K | `4,667` / `4,765` / `4,409` tok/s | **`5,643` / `5,869` / `5,476` tok/s** | **`+21%` to `+24%`** |
| Cold prefill, 131K / 262K | `3,454` / `2,127` tok/s | **`4,790` / `3,030` tok/s** | **`+38.7%` / `+42.5%`** |
| 2-hop needles (16K–131K, 24 queries) | `24/24` in `207.42 s` | **`24/24` in `173.76 s`** | **`-16.2%` wall** |
| RigMark Quality (12 Docker tasks) | `11/12` | **`11/12`** | parity |
| RigMark Decode (15/15 gates, code/prose/struct) | `67.56` / `62.90` / `78.90` | `59.06` / `54.95` / `68.42` | MXFP8 fidelity cost |
| Startup cold weight load | `~210 s` | **`81.5 s`** | **`2.6×` faster** |

## Extended 32-lane swarm and multi-lane sampling (`lanes=32, session_slots=48, ctx=262K`)

- **Greedy swarm (`greedy-c16-c32.json`, 3 rounds, 256 out)**: `C=16` **`321.26 tok/s`** (`0.48s` TTFT), `C=32` **`412.16 tok/s`** (`0.82s` TTFT, 0/32 errors).
- **Sampled swarm (`sampled-swarm.json`, `temperature=0.8, min_p=0.05`, no restart)**: `C=1` `33.96 tok/s`, `C=4` **`97.45 tok/s`**, `C=8` **`152.71 tok/s`**, `C=16` **`228.45 tok/s`**, `C=32` **`338.47 tok/s`** (`0.21s` median TTFT, `peak_lanes=32` — **8.4×** faster than single-lane sampled `0.2.0-rc.1`).
- **Mixed batch (`sampled-swarm.json`)**: 4 greedy + 4 sampled requests ran concurrently (`peak_lanes=8`) with exact greedy match against solo execution.
- **Empty assistant turn repair (`sampled-swarm.json`)**: multi-turn request containing `{"role": "assistant", "content": ""}` succeeded without HTTP 400.

## Session, NVMe spill, tool calls, and KV pressure receipts

- [`sessions.jsonl`](sessions.jsonl): `SPILL=1 tests/http_sessions.py` on the default 16-lane / 32-slot `auto` server (`4,653,056` pooled KV tokens) — verified device reuse (`27 ms` TTFT), 5 concurrent late-joining lanes, and 32-slot eviction to NVMe with bit-identical restore (`218 ms` TTFT).
- [`tools.jsonl`](tools.jsonl): `tests/http_tools.py` — streamed `list_files` call, tool result continuation, and 73 reused prompt tokens.
- [`pressure.jsonl`](pressure.jsonl): `tests/http_pressure.py` on a 4-lane 32K constrained pool — verified admission under pressure and tail reclamation.
- [`CARD.md`](CARD.md): full seven-lane SparkModelBench card rendered from [`result.json`](result.json).

## Build provenance and checksum verification

| Build | Binary SHA-256 (`target/release/examples/nemochonk`) |
|---|---|
| `0.2.0` (`fe5a81782`) | `cc43292a188e7d505caaae2fda894b2dea9b323e67a24d2b901018b5f10954eb` |

```bash
(cd results/0.2.0 && sha256sum --check SHA256SUMS)
```
