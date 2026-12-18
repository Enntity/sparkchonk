# SparkChonk 0.2.0-rc.1 on one RTX Spark

These tests cover the default Spark chat service and the change from the
[preceding release candidate](../0.1.1-rc.1/README.md). The previous
seven-lane SparkModelBench score belongs to that earlier build. The new
tests use a fixed prompt comparison and a separate full-window exercise.

## A full conversation and a second client

We placed one fact in a generated inventory, kept the tail question and
filled a 1,048,576-token window with 1,048,320 prompt tokens plus a
256-token output allowance. The [full run](1m.jsonl) used the same job
queue and native tick protocol as chat. It excludes HTTP parsing and
tokenization. While the first client was reading, a second asked for
21 times two. Both inputs used the low reasoning setting.

Nano answered **Marmot** on both passes. The cold pass took **1,103.11 s**
to the first token, or **950 tok/s** across the whole prompt. The replay
reused **1,048,319 tokens** and took **333 ms** to the first token. The
second client got **42** at 8.75 s from the start of the long job. We
replayed its 27-token input after the inventory, reused 26 tokens and
saw a 16.6 ms time to first token. Each conversation reproduced its
original output token for token.

The server reported a shared limit of **1,818,624 tokens** and
**1,261,568 mapped** during the test, including idle pages. This leaves
room in the pool for one full window plus up to 770,048 more tokens
after reclaiming idle mappings. The exact pool varies by launch.

The first answer measures reading speed across the entire context.
Attention has more keys to examine near the end. The warm timing
measures time to the next token after restoring recurrent state and
reusing the matching KV pages. It cannot be used as cold prefill speed.
This is one retrieval example. It does not establish accuracy across
arbitrary repositories or long prompts. A [32K control](32k.jsonl)
exercised the same two conversations at shorter length.

## Did uncached text slow down?

Both binaries used the same four-lane configuration, 16,384-row prefill
tiles, native speculative decoding, screening and the same checkpoint.
The previous RC used its measured 270,336-token configuration. The new
engine used the default 1M window with eight resident session slots.
Each process started from scratch and received a warmup request. We
then sent three copies of each workload serially through its dispatcher.
New scopes forced cold prompts. We compared all input and generated
token hashes. All 36 requests reported zero cached tokens. Each workload
produced the same tokens on both builds.

| Workload | Previous RC | Session RC | Change |
|---|---:|---:|---:|
| 8,229-token prompt | 4,991.08 | 5,020.75 | +0.59% |
| 32,502-token prompt | 4,945.14 | 4,972.10 | +0.55% |
| Full memo decode | 77.75 | 77.52 | -0.30% |

The table gives median tok/s across six trials per binary. The order
was [previous A](baseline-a.jsonl), [session A](candidate-a.jsonl),
[session B](candidate-b.jsonl), [previous B](baseline-b.jsonl), with
validation work between pairs. These small samples include run-to-run
variation. Initial experiments with lazy graph setup reached just
3,735 tok/s at 8K. Preparing per-slot graphs and a small reclaimable
set of KV pages during startup removed the large first-use cost.

Prefill divides the prompt length by native time to the first output.
Prose measures tokens after the first over the remaining generation
time through EOS, including reasoning. The memo uses the unchanged
[RigMark prompts](https://github.com/alexellis/rigmark/tree/946394fa53db83a6865f6e3ae56594e1c299fb2a)
with 99 input and 1,263 generated tokens. The JSON files also report
dispatcher wall time to the first streamed event. The speed trials
exclude model loading, network transfer and disk spill.

## Coding clients and memory pressure

In the [HTTP run](sessions.jsonl), five short requests arrived after a
512-token stream had begun. They finished by **3.66 s** from its first
streamed piece. The original stream finished at **8.98 s**. The scheduler
used up to four simultaneous decode lanes. We also checked session
isolation, an appended turn against a cold control, a changed prompt
and eviction from an eight-slot cache. The [restart](restore.jsonl)
recovered 2,346 of 2,347 tokens from a local checkpoint.

- [Two-page pressure test](pressure.jsonl) used a 32,768-token pool.
  A job that needed both pages waited for the ongoing stream to retire,
  released its unused output space at EOS and allowed the next prompt in.
- [Tool stream](tools.jsonl) returned a complete indexed function call.
  The next turn used the tool result and reused the prior input prefix.
- [Strict image checks](strict.jsonl) covered red, blue, red, an ordered
  pair and a count. The same text prompt returned identical tokens before
  and after vision. [Spark HTTP checks](mixed.jsonl) covered concurrent
  images and a subsequent text request.
- [Container smoke test](docker.jsonl) fed BOS to the strict native runner.

## Reproduce

We used TP1 on an RTX Spark N1X laptop, Ubuntu 24.04 under WSL2,
SM121, CUDA 13.4, Rust 1.93.1 and Python 3.12. The
[engine pin](../../install/atlas-source.json) identifies the native
source. The [weight manifest](../../install/fetch.py) identifies all
eight checkpoint files. [Session configuration](../../docs/SESSIONS.md)
describes the memory policy. No DGX throughput is inferred from these runs.

| Native binary | SHA-256 |
|---|---|
| 0.1.1-rc.1 | `c9e50e8b64c14de6decac93cb9c9b14a7712f7020624739627222df1fd18fcf2` |
| 0.2.0-rc.1 | `0da17312b3a4d7a43684adf9dccb9d40ad1ae753129c00bb24de26750b233e32` |

The timed binaries above came from the development checkout. We also
fetched the public Atlas commit into a clean tree and verified the 43
changed files against the tested source. Rebuilding with the default
launcher produced a different executable SHA-256,
`d4ad7e38b9805efbe6fb50ba72169f969ed480285efe29c7d8647a5cf79da026`.
Of 207 CUDA modules, 204 matched byte for byte and the other three
produced identical `cuobjdump -sass` output. The public rebuild passed
31 native and 23 Python tests. The default service started with the
1M profile and completed a streamed tool round trip. We did not repeat
the speed trials on that second binary.

From the tag with the launcher built and checkpoint verified, use an
idle device. Point `RIGMARK_PROMPTS` at the pinned RigMark prompts file.

```bash
./start.sh stop
./start.sh full_session
./start.sh full_session --context 32768
./start.sh session_speed
./start.sh --mode strict vision
./start.sh test
```

For the control, build the [previous Atlas commit](https://github.com/Enntity/atlas/tree/0e143154bbef734174f620f4f27ad1e9fd406294)
in a separate directory using the previous launcher. From this checkout,
supply its executable as `OLD_BINARY` and the verified weights as
`SPARKCHONK_WEIGHTS`. The control switches off the new session protocol.

```bash
BASELINE=1 PYTHONPATH=install .work/.venv/bin/python bench/session_speed.py \
  --binary "$OLD_BINARY" --weights "$SPARKCHONK_WEIGHTS" --mode spark \
  --context 270336 --lanes 4 --prefill 16384
```

Use a fresh cache directory for the HTTP checks. These commands use the
default local port. The fixture requests contain only generated test data.

```bash
export PYTHONPATH=install
py=.work/.venv/bin/python
disk=$(mktemp -d)
./start.sh --prefix-cache-dir "$disk" --prefix-cache-gb 2 up
SPILL=1 "$py" tests/http_sessions.py
./start.sh stop
./start.sh --prefix-cache-dir "$disk" --prefix-cache-gb 2 up
RESTORE=nvme "$py" tests/http_sessions.py
"$py" tests/http_tools.py
"$py" tests/http_vision.py
./start.sh stop
./start.sh up --context 32768 --kv-pool-tokens 32768
"$py" tests/http_pressure.py
./start.sh stop
(cd results/0.2.0-rc.1 && sha256sum --check SHA256SUMS)
```
