# SPDX-License-Identifier: AGPL-3.0-only
"""Hang up on a dedicated auto server. Abandoned requests must leave no trace."""

import json
import time
from concurrent.futures import ThreadPoolExecutor

from http_pressure import status
from http_sessions import request, run
from http_vision import post
from test_vision import image_part

# More than one prefill tick, so that a hang-up lands before the checkpoint.
RUN = time.time_ns()
LINE = "Each module has its own tests. "
FILLER = LINE * 8000
FACT = "The project is called Willow. "
ASK = "What is the project called?"


def session(name, question, **options):
    return request(f"{name}-{RUN}", question, **options)


def hang_up(*bodies, after):
    streams = [post(dict(body, stream=True)) for body in bodies]
    time.sleep(after)
    for response in streams:
        response.close()


def same(body, reference, cached):
    row = run(body)
    assert row["choices"] == reference["choices"]
    assert row["timings"]["cached"] == cached
    return row


def recalls(body, word, cached):
    # Greedy text can change with a long prefill or a moved drafter window.
    # What the prompt says cannot.
    row = run(dict(body, max_tokens=600))
    assert word in row["choices"][0]["message"]["content"].lower()
    assert row["timings"]["cached"] == cached


def check():
    guides = [session(f"guide-{i}", f"Write guide {i} to compilers.") for i in range(8)]
    done = [run(g) for g in guides]
    mapped = status()["kv_mapped_tokens"]
    hang_up(*(dict(g, max_tokens=1500, ignore_eos=True) for g in guides), after=1.5)
    time.sleep(1)
    # The first arrival finds no live lane, and every session is still warm.
    rows = [same(g, d, d["timings"]["prompt"] - 1) for g, d in zip(guides, done)]
    assert not rows[0]["timings"]["joined"]
    assert status()["kv_mapped_tokens"] == mapped

    # During prefill a cold session keeps nothing. A warm one keeps its last turn.
    cold = session("cold", FACT + FILLER + ASK)
    hang_up(cold, after=0.2)
    recalls(cold, "willow", 0)
    # Up to 512 tokens the engine may prefer a cold read that restores its drafter.
    first = session("warm", FACT + LINE * 100 + ASK)
    one = run(first)
    hit = one["timings"]["prompt"] - 1
    turn = [one["choices"][0]["message"], {"role": "user", "content": FILLER + ASK}]
    second = dict(first, messages=[*first["messages"], *turn])
    hang_up(second, after=0.2)
    recalls(first, "willow", hit)
    hang_up(second, after=0.2)
    recalls(second, "willow", hit)

    parts = [image_part("red"), {"type": "text", "text": FILLER + "Name the image color."}]
    picture = session("picture", parts)
    hang_up(picture, after=0.2)
    recalls(picture, "red", 0)

    # A neighbor that stays gets its whole answer to its own prompt.
    story = session("story", FACT + "Tell a story about it.", ignore_eos=True)
    story["max_tokens"] = 1024
    with ThreadPoolExecutor(1) as pool:
        answer = pool.submit(run, story)
        hang_up(*(dict(g, max_tokens=1500) for g in guides[:4]), after=0.5)
        row = answer.result()
    assert row["timings"]["peak_lanes"] > 1
    assert row["usage"]["completion_tokens"] == 1024
    assert "willow" in str(row["choices"][0]["message"]).lower()
    print(json.dumps({"verified": "hang-ups free lanes and keep sessions"}))


if __name__ == "__main__":
    check()
