# Raw completions and tools

For multi-turn chat, see [session identifiers and prefix reuse](SESSIONS.md).

Use `POST /v1/completions` with one string or a flat array of token IDs.
String prompts start with BOS unless `add_special_tokens` is false. Token
arrays are used as supplied unless `add_special_tokens` is true. Use
`POST /tokenize` with `prompt` to get raw IDs. Greedy text completion
supports SSE, an optional `cache_salt` and `ignore_eos` for fixed-length
output. The last usage event reports `prompt_tokens_details.cached_tokens`.
The replay snapshot excludes the final input token. Reuse requires the
same token prefix and salt. Raw requests use target-only generation.

For teacher-forced probabilities, send `echo: true`, `logprobs: 1`,
`max_tokens: 1`, `temperature: 0` and no streaming or cache salt.
The response reports a null score for the first token, a log probability
per subsequent prompt token and one greedy completion token. It uses
the active trunk and the entire original BF16 output head. This matches
the 0-ULP certified greedy head used by default in both modes (unless
`NANO_CERT_HEAD=0` opts into legacy Q2 target screening).

On `POST /v1/chat/completions`, pass OpenAI function definitions in
`tools` with `tool_choice: "auto"`. Use text messages for tools. Append
the returned assistant message and one tool result per
`tool_call_id` for the next turn. The server only returns proposed calls.
With SSE the server streams each validated tool call as soon as the next
`[TOOL_CALLS]` delimiter or EOS arrives, ending with `finish_reason="tool_calls"`
on completion. If `max_tokens` is reached mid-call, prior delimited valid calls
are preserved and the incomplete trailing call is dropped cleanly without
leaking raw Tekken tool markup into `content` (matching non-streaming behavior).
Validate and authorize each action in the client before execution.

`tool_choice: "none"` removes tools from the template. Supplied tool definitions
are validated first. `tool_choice: "required"` is rejected because constrained
tool decoding is not supported.

An integer `seed` is accepted for greedy decoding. Sampling with a seed
is unsupported. An explicit `chat_template_kwargs.enable_thinking=false`
closes an empty thinking block in the input because the checkpoint only
defines low, high and max reasoning effort.

`max_completion_tokens` is accepted as an alias for `max_tokens` and
takes precedence when both are present;
`parallel_tool_calls` and `store` are validated and ignored. Unknown
chat fields are logged and ignored unless
`SPARKCHONK_IGNORE_UNKNOWN_FIELDS=0`. `response_format` is rejected:
guided decoding is not implemented.
