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
FILLER = "Each module has its own tests. " * 8000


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


def check():
    guides = [request(f"guide-{i}", f"Write guide {i} to compilers.") for i in range(8)]
    done = [run(g) for g in guides]
    mapped = status()["kv_mapped_tokens"]
    hang_up(*(dict(g, max_tokens=1500, ignore_eos=True) for g in guides), after=1.5)
    time.sleep(1)
    # The first arrival finds no live lane, and every session is still warm.
    rows = [same(g, d, d["timings"]["prompt"] - 1) for g, d in zip(guides, done)]
    assert not rows[0]["timings"]["joined"]
    assert status()["kv_mapped_tokens"] == mapped

    # During prefill a cold session keeps nothing. A warm one keeps its last turn.
    question = FILLER + "What does each module have? One word."
    cold = request("cold", question)
    oracle = run(dict(cold, session_id="cold-oracle"))
    hang_up(cold, after=0.2)
    same(cold, oracle, 0)
    first = request("warm", "Name one compiler. One word.")
    one = run(first)
    hit = one["timings"]["prompt"] - 1
    turn = [one["choices"][0]["message"], {"role": "user", "content": question}]
    second = dict(first, messages=[*first["messages"], *turn])
    oracle = run(dict(second, session_id="warm-oracle"))
    hang_up(second, after=0.2)
    same(first, one, hit)
    hang_up(second, after=0.2)
    same(second, oracle, hit)

    parts = [image_part("red"), {"type": "text", "text": FILLER + "Name the image color."}]
    picture = request("picture", parts)
    oracle = run(dict(picture, session_id="picture-oracle"))
    hang_up(picture, after=0.2)
    same(picture, oracle, 0)

    # Another lane's greedy answer does not depend on neighbors that vanish.
    story = request("story", "Write a guide to testing.", ignore_eos=True)
    story["max_tokens"] = 1024
    oracle = run(story)
    with ThreadPoolExecutor(1) as pool:
        answer = pool.submit(run, dict(story, session_id="story-beside"))
        hang_up(*(dict(g, max_tokens=1500) for g in guides[:4]), after=0.5)
        # On a mismatch, first repeat this with neighbors that finish normally.
        assert answer.result()["choices"] == oracle["choices"]
    print(json.dumps({"verified": "hang-ups free lanes and keep sessions"}))


if __name__ == "__main__":
    check()
