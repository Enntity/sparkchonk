# SPDX-License-Identifier: AGPL-3.0-only
"""Verify mixed native image and text IDs against single requests."""

import contextlib
import json

from run import Runner, answer, arguments
from test_vision import image_part


def check(r):
    jobs = []
    for color in ("blue", "red", None, "green"):
        if color:
            content = [
                image_part(color),
                {"type": "text", "text": "Which color fills this image? One word."},
            ]
        else:
            content = "What is the capital of Japan? One word."
        jobs.append(
            r.prepare({"messages": [{"role": "user", "content": content}], "max_tokens": 192})
        )

    def run(payload):
        r.child.stdin.write(json.dumps(payload) + "\n")
        r.child.stdin.flush()
        return r.read()

    reference = [run(job)["ids"] for job in jobs]
    batch = run(jobs)["batch"]
    if len(batch) != 4:
        raise ValueError("Missing lanes")
    for i, row in enumerate(batch):
        same = row["ids"] == reference[i]
        print(
            json.dumps(
                {
                    "lane": i,
                    "match": same,
                    "count": len(row["ids"]),
                    "answer": answer(r.tok, row["ids"]),
                    "standalone": answer(r.tok, reference[i]),
                }
            ),
            flush=True,
        )
        if not same:
            raise ValueError("Batched and single IDs differ")


if __name__ == "__main__":
    with contextlib.closing(Runner(arguments())) as worker:
        check(worker)
