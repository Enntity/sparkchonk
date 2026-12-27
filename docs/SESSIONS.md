# Coding sessions on one Spark

Both the default **Spark** and **Strict (Native)** `auto` servers take prompts
up to 1,048,576 tokens including requested output. Each decodes up to 16
requests at once (configurable up to 32 lanes) and keeps up to 32 histories
resident (configurable up to 64 slots) if they fit the shared BF16 KV pool.
Greedy batches use adaptive target-verified MTP (`K=1..7` at C=1, `K=2` at C=2,
`K=1` at C=3..16 in Spark; `K=2` at C=5..8 in Strict) with 0-ULP certified
exact head evaluation in both Strict and Spark modes; any tick with
`temperature > 0` switches automatically to the batched full-vocabulary BF16
head and FP64-exact GPU sampler.

## Keep a conversation warm

Send the full history, including tool results, on each turn. A session
identifier scopes reuse. It never causes the server to inject old messages.
Use a different ID for each independent agent or workspace. Keep the system
message, tools and stable repository context in the same order up front.
Append new work at the end.

```python
import json
import urllib.request

url = "http://127.0.0.1:8893/v1/chat/completions"
messages = []
for question in ("Write a Python LRU cache.", "Add a test for eviction."):
    messages.append({"role": "user", "content": question})
    body = {"model": "sparkchonk-nano", "messages": messages,
            "session_id": "editor-a", "max_tokens": 4096}
    request = urllib.request.Request(url, json.dumps(body).encode(),
                                    {"Content-Type": "application/json"})
    with urllib.request.urlopen(request) as response:
        result = json.load(response)
    messages.append(result["choices"][0]["message"])
    print(result["usage"]["prompt_tokens_details"]["cached_tokens"])
```

Use one of `session_id`, `cache_salt`, `prompt_cache_key` or the `X-Session-Id` header.
Unscoped local chat shares one namespace. Matching always requires an exact
token prefix. Changing an earlier message can force a cold read. The
checkpoint covers the previous **input** through its penultimate token.
The server processes the last token, the assistant's rendered response,
tool outputs and new input on the next turn. A closed empty thinking
block is excluded from the match because it can disappear from history.
The model's recurrent state and convolution history must agree with KV.
A matching key alone can never restore them.

Ordinary HTTP responses report `timings.cache_source` as `device`, `nvme`
or `cold`. For streaming, set `stream_options.include_usage` to see the
reused token count. Image requests run directly inside the continuous
scheduler alongside concurrent text lanes, key their placeholders by each
image's SHA-256 (`vision_cache_key`) so repeated histories reuse KV
checkpoints (both in-memory and NVMe) while distinct images of identical
dimensions never collide, skip ViT encoding for KV-cached leading images,
and cache post-adapter BF16 features in a bounded host LRU
(`NANO_VISION_CACHE_MB`, default 1024 MiB) for fast KV-miss recovery.
Raw completions and full-head prompt scoring still wait for active chat work
to drain. The older `--cache` option selects single-lane target-only replay.
Leave it off for continuous chat.

## Size the pool

```bash
./start.sh
./start.sh status
```

Check `kv_pool_tokens` for the actual budget and `kv_mapped_tokens` for
the most recent chat tick. The engine measures free CUDA memory after
weights, prompt scratch and per-session state. It leaves 5 GiB for other
allocations including the lazy vision tower. Each 16,384-token page across
the eight attention layers and one draft layer uses 180 MiB. A full 1M
history uses 11.25 GiB of KV. Startup maps up to two reclaimable pages
per history, capped at one quarter of the shared pool. Context includes reserved output, so set
`max_tokens` realistically. The pool reserves room for both prompt and
output at admission, then releases unused tail pages at retirement.
An arrival can join ongoing decode work. If a request cannot fit beside
active work, it waits in arrival order. No active history is evicted to make room.
Closing the connection of a streamed chat cancels it at the next engine tick
and frees its lane and reserved output. The session keeps its last checkpoint.
Other requests, including raw completions, run to their end.

RTX Spark under WSL2 and DGX Spark use the same automatic sizing.
More available CUDA memory increases the budget up to the configured
capacity. Actual device memory, other workloads and build options
determine how many long prompts fit. Four lanes do not guarantee four
simultaneous 1M contexts.

To control sizing, stop the service and pass limits after `up`.

```bash
./start.sh stop
./start.sh --mode spark up --context 1048576 --lanes 4 --session-slots 12 --kv-pool-tokens 1572864
```

The explicit pool limit must be a multiple of 16,384 covering at least
one context. Automatic sizing may lower it to fit the device. Startup
fails if even one full window cannot fit. The resident slot count can
range from the active lane count to 64. Each extra slot uses about 81 MiB
for recurrent state, rollback and a checkpoint before allocating KV.

## Optional NVMe overflow

By default checkpoints stay in memory for the server lifetime. To retain
cold sessions on local storage and across clean stops, opt into a private
directory on a Linux filesystem.

```bash
./start.sh stop
./start.sh --prefix-cache-dir "$HOME/.cache/sparkchonk" --prefix-cache-gb 32 up
```

The directory holds **unencrypted model state**. Use a trusted account
and local disk. The server binds to loopback without authentication.
Session keys isolate lookups but do not provide access control.
The disk budget is per executable, checkpoint and recipe namespace.
An idle eviction writes the matching KV and recurrent snapshot. A clean
`./start.sh stop` flushes remaining idle checkpoints. An abrupt kill can
lose recent turns. Restores check the token prefix, scope and payload
checksum. Corrupt records fall back to prefill. Writes and restores can
delay other requests, especially with very large histories. Disable the
disk tier for workloads that should leave no prompt state on disk.
