# SPDX-License-Identifier: AGPL-3.0-only
"""Compare independent, mixed-length, streamed GPU lanes with single-request targets."""

import contextlib
import json
import time

from compare import notes
from qualify import digest, emit
from run import Runner, arguments


def check(r):
    emit(**r.info)
    if r.info["lanes"] != 4:
        raise ValueError("Use --mode spark --lanes 4")
    ids = [
        r.encode([{"role": "user", "content": p}], "low")
        for p in (
            "Write Python to scan a CSV for missing cells and report line numbers.",
            "What is the capital of France? One word.",
            "List the first twenty primes and show how to calculate them.",
            "Explain CPU caches to an engineer in about 300 words.",
        )
    ]
    source = notes(r, 255)

    def request(seq, n):
        return {
            "ids": seq,
            "max_tokens": n,
            "eos": r.eos,
            "screen": True,
            "cache": False,
            "serial": False,
            "mtp": True,
            "stream": True,
        }

    def trial(rr):
        chunks = [[] for _ in rr]
        start = time.monotonic()
        r.child.stdin.write(json.dumps(rr) + "\n")
        r.child.stdin.flush()
        while True:
            data = r.read()
            if "batch" in data:
                break
            chunks[data["lane"]].extend(data["chunk"])
        wall = time.monotonic() - start
        if [it["ids"] for it in data["batch"]] != chunks:
            raise ValueError("stream differs from final output")
        emit(
            width=len(rr),
            seconds=wall,
            tps=sum(map(len, chunks)) / wall,
            counts=list(map(len, chunks)),
            tokens=[digest(c) for c in chunks],
        )
        for q, result in zip(rr, chunks, strict=True):
            ref = r.infer(q["ids"], q["max_tokens"], screen=True, mtp=True)["ids"]
            if result != ref:
                i = next(
                    (i for i, (x, y) in enumerate(zip(result, ref)) if x != y),
                    min(len(result), len(ref)),
                )
                raise ValueError(f"mismatch {len(q['ids'])} at {i} {result[:12]} vs {ref[:12]}")

    trial([request(s, n) for s, n in zip(ids, [23, 1, 4, 65])])
    trial([request(s, n) for s, n in zip(ids, [160, 128, 85, 99])])
    trial([request(ids[2], 17), request(source[:2040], 31), request(source, 34)])
    trial([request(ids[1], 39), request(ids[3], 8)])
    emit(qualified="four through one live slots, compacted, indexed, streamed and matched")


if __name__ == "__main__":
    with contextlib.closing(Runner(arguments())) as engine:
        check(engine)
