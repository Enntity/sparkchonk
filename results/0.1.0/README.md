# SparkChonk 0.1.0 measurements

Single RTX Spark N1X laptop, SM121, TP=1, Ubuntu 24.04 under WSL2,
CUDA 13.4, Rust 1.93.1, Python 3.12.3. Mistral checkpoint
[`734979ee`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/734979ee6f2e51b194a223139ce58b00f7a6dde2).
All throughput rows used greedy Spark settings, MTP, vocabulary screening,
one lane, a 32,768-token context and a 32,768-row prefill limit. Every
timed prompt was uncached. No claim of equivalence to strict mode is
implied by matching a previous accelerated build.

## Does vision slow text down?

The text-only development build and the candidate ran sequentially on
the same machine. Each cell is the median in tokens per second. The first
two rows used three repetitions per workload. The remaining rows used four
per retrieval prompt and two full memos per process, in the order shown.

| Run | 8,229 prompt tokens | 32,502 prompt tokens | 1,263-token memo |
|---|---:|---:|---:|
| Original [sweep](before-sweep.jsonl), [prose](before-prose.jsonl) | 5,088 | 5,151 | 76.52 |
| First candidate [sweep](after-sweep.jsonl), [prose](after-prose.jsonl) | 5,069 | 4,796 | 76.37 |
| [Candidate after describing the mascot](pair-resident.jsonl) | 5,046 | 5,069 | 76.49 |
| [Original, repeated](pair-old.jsonl) | 5,018 | 5,017 | 76.51 |
| [Candidate with no image](pair-text.jsonl) | 5,031 | 5,037 | 76.20 |
| [Fresh public build after describing the mascot](release-regression.jsonl) | 5,166 | 5,084 | 76.66 |

The final row ran from a fresh source checkout of Atlas
[`a4087680b`](https://github.com/Enntity/atlas/commit/a4087680b99d8fe1ac724e660e4244b4f05e0387).
The clean build passed all 25 native tests and 14 Python tests. The first
image used 4.11 seconds of native vision time including loading the tower.
The process then ran all the text workloads without unloading those weights.

The initial 32K reduction was 6.9%. It did not recur in the interleaved
comparison. On the first resident run the differences from the
repeated original were +0.56%, +1.05% and −0.03%. The candidate and
original produced identical generated ID hashes for each text workload
across all repetitions. This sample is small and does not exclude
smaller regressions.

Prefill divides prompt length by native time to first token. It includes
the first output decision. Decode divides generated tokens after the first
by native elapsed time after the first token, including reasoning and
ending at EOS. Neither includes initial text-model loading, Python
tokenization, network or queue latency. The memo uses the unmodified
RigMark 1.0 prose and system prompts without a nonce. We omit the text
excerpts and process IDs from the receipts. The prompt hash and generated
ID hash remain available.

## Vision and isolation

[Strict](strict.jsonl) and [Spark](after-vision.jsonl) both identified
red, blue, then red using the same prompt and geometry, identified blue
and red in order in one request and counted three circles. The same
text question before and after the images produced matching token IDs
within each mode. These checks cover functional behavior only.

The [four-lane check](batch-images.jsonl) compared raw token sequences
for three tiny swatches and a text question against sequential execution.
All four matched. The model called a blue swatch “Navy” in both runs.
The [four concurrent HTTP streams](http-vision.jsonl) matched their
non-streaming answers when asked to choose red, green or blue. The server
rejected an HTTP image URL with status 400, then answered a text request
correctly.

## Reproduce

Run each command on an otherwise idle GPU with the managed server stopped.
Use a local RigMark 1.0 `prompts.json` containing `system` and
`workloads.prose`. The older internal baseline is retained as result
data. The release commands exercise the public engine.

```bash
export RIGMARK_PROMPTS=/path/to/prompts.json
./start.sh test
./start.sh --mode strict vision
./start.sh --mode spark vision
./start.sh --profile 4x64k batch-images
./start.sh sweep
./start.sh prose
RESIDENT=1 ./start.sh regression
./start.sh regression
(cd results/0.1.0 && sha256sum -c SHA256SUMS)
```

For the streaming test run `./start.sh --profile 4x64k up`, then
`PYTHONPATH=install .work/.venv/bin/python tests/http_vision.py`
with the default paths and port. Finish with `./start.sh stop`.
