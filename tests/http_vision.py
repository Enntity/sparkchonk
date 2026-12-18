# SPDX-License-Identifier: AGPL-3.0-only
"""Exercise a running local server including the concurrent SSE path."""

import concurrent.futures
import json
import os
import urllib.error
import urllib.request

from test_vision import image_part

ROOT = "http://127.0.0.1:" + os.environ.get("PORT", "8893")


def post(body, path="/v1/chat/completions"):
    req = urllib.request.Request(
        ROOT + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
    )
    return urllib.request.urlopen(req, timeout=180)


def check(color):
    parts = [
        image_part(color),
        {
            "type": "text",
            "text": "Choose the color of this image from red, green or blue. Reply only with that word.",
        },
    ]
    body = {"messages": [{"role": "user", "content": parts}], "max_tokens": 192}
    with post(body, "/tokenize") as response:
        length = json.load(response)["count"]
    with post(dict(body, stream=True, stream_options={"include_usage": True})) as response:
        records = [line[6:].strip() for line in response if line.startswith(b"data: ")]
    if not records or records.pop() != b"[DONE]":
        raise ValueError("Truncated SSE")
    events = [json.loads(b) for b in records]
    text = "".join(c["delta"].get("content", "") for e in events for c in e["choices"])
    usage = events[-1]["usage"]
    with post(body) as reference:
        standalone = json.load(reference)["choices"][0]["message"]["content"]
    if (
        text.strip() != standalone.strip()
        or color not in text.lower()
        or usage["prompt_tokens"] != length
    ):
        raise ValueError((color, text, standalone, usage))
    return dict(color=color, answer=text, **usage)


if __name__ == "__main__":
    with urllib.request.urlopen(ROOT + "/health") as r:
        info = json.load(r)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for row in pool.map(check, ["red", "blue", "green", "red"]):
            print(json.dumps(row), flush=True)
    invalid = {"type": "image_url", "image_url": {"url": "http://127.0.0.1/"}}
    try:
        with post({"messages": [{"role": "user", "content": [invalid]}]}):
            raise ValueError("Accepted remote URL")
    except urllib.error.HTTPError as err:
        if err.code != 400:
            raise
    text = {
        "messages": [{"role": "user", "content": "What is the capital of France? One word."}],
        "max_tokens": 192,
    }
    with post(text) as response:
        row = json.load(response)
        answer = row["choices"][0]["message"]["content"]
        if "paris" not in answer.lower():
            raise ValueError(answer)
    print(
        json.dumps(
            {"mode": info["mode"], "lanes": info["lanes"], "remote_url": 400, "text": answer}
        )
    )
