# SPDX-License-Identifier: AGPL-3.0-only
"""A streamed agent turn, synthetic tool response, and cached continuation."""

import json

from http_vision import post

if __name__ == "__main__":
    tool = {
        "name": "list_files",
        "description": "List available files.",
        "parameters": {"type": "object", "properties": {}},
    }
    messages = [
        {
            "role": "user",
            "content": "Call list_files once to list the available files, then tell me the result.",
        }
    ]
    req = {
        "session_id": "tools-smoke",
        "tools": [{"type": "function", "function": tool}],
        "messages": messages,
        "max_tokens": 512,
        "reasoning_effort": "low",
    }
    calls = []
    with post(dict(req, stream=True, stream_options={"include_usage": True})) as stream:
        for line in stream:
            if not line.startswith(b"data: ") or b"[DONE]" in line:
                continue
            event = json.loads(line[6:])
            if event.get("usage"):
                length = event["usage"]["prompt_tokens"]
                continue
            choice = event["choices"][0]
            calls.extend(choice["delta"].get("tool_calls", []))
            finish = choice["finish_reason"]
    assert finish == "tool_calls" and len(calls) == 1
    call = calls[0]
    assert call.pop("index") == 0 and call["function"]["name"] == "list_files"
    messages.extend(
        [
            {"role": "assistant", "content": None, "tool_calls": calls},
            {"role": "tool", "tool_call_id": call["id"], "content": '["orchard.txt"]'},
        ]
    )
    with post(req) as response:
        row = json.load(response)
    assert "orchard.txt" in row["choices"][0]["message"]["content"]
    assert row["timings"]["cached"] == length - 1
    print(
        json.dumps(
            {
                "streamed_call": "list_files",
                "verified_tool_result": True,
                "reused": length - 1,
            }
        )
    )
