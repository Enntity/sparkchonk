# SPDX-License-Identifier: AGPL-3.0-only
"""Check a dedicated SparkChonk auto server. Use a fresh cache directory."""

import concurrent.futures
import json
import os
import threading
import time
import urllib.request

from http_vision import ROOT, post

OUTPUT = threading.Lock()


def request(scope, question, **options):
    return dict(
        session_id=scope,
        messages=[{"role": "user", "content": question}],
        max_tokens=96,
        **options,
    )


def run(body):
    with post(body) as response:
        row = json.load(response)
    timing = row["timings"]
    assert row["usage"]["prompt_tokens_details"]["cached_tokens"] == timing["cached"]
    with OUTPUT:
        print(
            json.dumps(
                {
                    k: timing[k]
                    for k in (
                        "prompt",
                        "cached",
                        "cache_source",
                        "peak_lanes",
                        "joined",
                        "ttft_s",
                    )
                }
            ),
            flush=True,
        )
    return row


def stream(body, started):
    first = None
    usage = None
    with post(
        dict(body, stream=True, stream_options={"include_usage": True})
    ) as response:
        for raw in response:
            if not raw.startswith(b"data: "):
                continue
            line = raw[6:].strip()
            if line == b"[DONE]":
                break
            event = json.loads(line)
            if event.get("usage"):
                usage = event["usage"]
            elif "role" not in event["choices"][0]["delta"] and first is None:
                first = time.monotonic()
                started.set()
    assert first and usage
    return first, time.monotonic(), usage


if __name__ == "__main__":
    with urllib.request.urlopen(ROOT + "/health") as response:
        meta = json.load(response)
        assert meta["lanes"] == 4 and meta["kv_pool_tokens"] >= meta["context"]
    a = request(
        "alpha",
        "Use this fact. The compiler project is called Willow. "
        + "Each module has its own tests. " * 330
        + "What is the compiler project called? One word.",
    )
    if os.getenv("RESTORE"):
        restored = run(a)
        assert restored["timings"]["cache_source"] == os.environ["RESTORE"]
        assert "willow" in restored["choices"][0]["message"]["content"].lower()
        raise SystemExit()
    b = request("beta", "What number is 3 plus 5? Give one number.")
    one = run(a)
    two = run(b)
    assert one["timings"]["cached"] == two["timings"]["cached"] == 0
    assert "willow" in one["choices"][0]["message"]["content"].lower()
    assert run(dict(a, session_id="gamma"))["timings"]["cached"] == 0
    again = run(a)
    assert again["choices"] == one["choices"]
    hit = one["usage"]["prompt_tokens"] - 1
    assert again["timings"]["cached"] == hit
    assert run(b)["timings"]["cached"] == two["usage"]["prompt_tokens"] - 1
    turn = dict(
        a,
        messages=[
            *a["messages"],
            one["choices"][0]["message"],
            {"role": "user", "content": "Repeat the name."},
        ],
    )
    extended = run(turn)
    assert extended["timings"]["cached"] == hit
    assert "willow" in extended["choices"][0]["message"]["content"].lower()
    assert run(dict(turn, session_id="oracle"))["choices"] == extended["choices"]
    changed = request("alpha", "What is 7 times 9?")
    assert run(changed)["timings"]["cached"] == 0
    active = threading.Event()
    slow = request("slow", "Write a long guide to compiler design.")
    slow.update(max_tokens=512, ignore_eos=True)
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        long_run = pool.submit(stream, slow, active)
        assert active.wait(60)
        queries = [request(str(i), f"Give the sum of {i} and 10.") for i in range(5)]
        trials = [pool.submit(run, q) for q in queries]
        late = [x.result()["timings"] for x in trials]
        short_done = time.monotonic()
        assert not long_run.done()
        begin, end, usage = long_run.result()
        assert begin < short_done < end and usage["completion_tokens"] == 512
        assert all(r["joined"] and r["peak_lanes"] >= 2 for r in late)
        print(
            json.dumps(
                {
                    "late_completed": len(late),
                    "peak": max(t["peak_lanes"] for t in late),
                    "late_wall_s": short_done - begin,
                    "long_wall_s": end - begin,
                }
            )
        )
    if os.getenv("SPILL"):
        # Several distinct prompts forced alpha out of all resident slots.
        run(a)
        for i in range(meta["session_slots"] + 1):
            run(request("evict" + str(i), "Reply only OK."))
        restored = run(a)
        assert restored["timings"]["cache_source"] == "nvme"
        assert restored["choices"] == one["choices"]
    else:
        run(a)
    assert (
        stream(a, threading.Event())[2]["prompt_tokens_details"]["cached_tokens"] == hit
    )
    print(json.dumps({"verified": "sessions"}))
