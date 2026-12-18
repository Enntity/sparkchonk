# Strict and Spark modes

Select a mode at startup. Both use the same four consolidated shards,
Mistral Common tokenizer and native BF16 vision encoder. Neither writes
to the checkpoint. Changing modes restarts the process and frees the old
device allocations.

| | `--mode strict` | `--mode spark` (default) |
|---|---|---|
| Dense projections | Checkpoint BF16 | Eligible matrices repacked to NVFP4 on load |
| Experts | Checkpoint MXFP4 | Checkpoint MXFP4 codes, with tiled scales for wide prompt batches |
| Prompt | Up to eight rows per tile | Up to 32,768 rows, low-precision activations for accelerated products |
| Vocabulary | Full BF16 head | Two-bit candidate screen, then rescore with the original weights |
| Speculation | Off | One native MTP proposal, checked by the target |
| Active lanes | 1 | 1–4 |
| Native recipe | `fidelity full` | `flash draft` |

Strict means zero extra target weight quantization. Floating-point
reduction order can still affect outputs. Spark constructs device-only
copies, frees the replaced dense buffers and computes activation scales
as needed. Its precision and candidate selection can change answers.
MTP verification checks against the active target recipe.

Use `./start.sh --mode spark up --no-screen --no-mtp` for the accelerated
trunk with a full vocabulary. Default Spark chat caches exact input
prefixes with MTP and
[continuous batching](SESSIONS.md). The legacy single-lane `--cache`
option disables drafting and enables target-only replay instead. Images
bypass text reuse. The prompt token IDs encode image geometry, so matching IDs
alone cannot establish that two images have the same pixels.

Positive temperature requires the full head with MTP off. The sampler
accepts `min_p` and `top_p=1`. Greedy decoding is the default. Supply
`--no-vision` to reject image parts before loading the tower.
