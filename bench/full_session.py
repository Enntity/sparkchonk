# SPDX-License-Identifier: AGPL-3.0-only
"""Exercise a full window and a second conversation through the HTTP dispatcher's queue."""

import contextlib
import time

from qualify import digest, emit
from run import Runner, answer, arguments
from serving import Dispatch, Job


def build(r):
    if r.args.context < 4352:
        raise ValueError("This probe needs at least 4352 tokens of context")
    data = "".join(
        f"Item {i:06d} was checked and returned to the inventory shelf.\n"
        for i in range(min(100000, r.args.context // 10))
    )
    split = len(data) // 4
    text = (
        "Read this inventory. Remember the project mascot.\n"
        + data[:split]
        + "The official mascot for project Lighthouse is a marmot.\n"
        + data[split:]
        + "Which animal is the mascot of project Lighthouse? Reply in one word."
    )
    ids = r.encode([{"role": "user", "content": text}], "low")
    n = r.args.context - 256
    assert len(ids) > n
    return ids[: n - 128] + ids[-128:]


def run(r):
    d = Dispatch(r)
    start = time.monotonic()

    def enqueue(scope, ids, limit):
        assert len(ids) + limit <= r.args.context
        j = Job(
            {
                "ids": ids,
                "scope": scope,
                "max_tokens": limit,
                "mtp": True,
                "screen": True,
                "cache": False,
                "serial": False,
                "eos": r.eos,
                "stream": False,
            }
        )
        d.jobs.put(j)
        return j

    def get(j, label):
        row = j.events.get()
        if isinstance(row, Exception):
            raise row
        ids = row["ids"]
        emit(
            case=label,
            prompt=row["prompt"],
            cached=row["cached"],
            source=row["cache_source"],
            ttft_s=row["ttft_s"],
            admission_s=row["admission_s"],
            mapped=r.info["kv_mapped_tokens"],
            wall_s=time.monotonic() - start,
            tokens=len(ids),
            text=answer(r.tok, ids)[:100],
            token_hash=digest(ids),
            peak=row["peak_lanes"],
            joined=row["joined"],
        )
        return row

    try:
        ids = build(r)
        emit(
            context=r.args.context,
            count=len(ids),
            input_hash=digest(ids),
            pool=r.info["kv_pool_tokens"],
            slots=r.info["session_slots"],
        )
        query = r.encode(
            [
                {
                    "role": "user",
                    "content": "What is 21 times two? Reply with the number.",
                }
            ],
            "low",
        )
        start = time.monotonic()
        big = enqueue("inventory", ids, 256)
        time.sleep(1)
        short = get(enqueue("math", query, 128), "short")
        assert short["joined"] and big.events.empty()
        assert "42" in answer(r.tok, short["ids"])
        cold = get(big, "cold")
        again = get(enqueue("inventory", ids, 256), "warm")
        assert cold["cached"] == 0 and again["cached"] == len(ids) - 1
        assert cold["ids"] == again["ids"]
        math = get(enqueue("math", query, 128), "other")
        assert math["cached"] == len(query) - 1 and math["ids"] == short["ids"]
        assert "marmot" in answer(r.tok, cold["ids"]).lower()
        emit(
            qualified="full-window chat, concurrent independent request and device replay"
        )
    finally:
        d.close()


if __name__ == "__main__":
    with contextlib.closing(Runner(arguments())) as worker:
        run(worker)
