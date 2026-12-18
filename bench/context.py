# SPDX-License-Identifier: AGPL-3.0-only
"""One near-capacity text prompt with an early fact and an exact cache replay."""

import contextlib

from qualify import digest, emit
from run import Runner, answer, arguments


def make_prompt(runner):
    budget = runner.args.context - 256
    if budget < 4096:
        raise ValueError("Use at least 4352 context tokens for this check")
    lines = [
        f"Item {i:05d} was checked and returned to the inventory shelf.\n"
        for i in range(budget // 5)
    ]

    def tokens(n):
        split = n // 4
        prompt = (
            "Read the inventory log. Remember the project mascot.\n"
            + "".join(lines[:split])
            + "The official mascot for project Lighthouse is a marmot.\n"
            + "".join(lines[split:n])
            + "Which animal is the mascot of project Lighthouse? Give one word."
        )
        return runner.encode([{"role": "user", "content": prompt}], "low")

    lo, hi = 0, len(lines)
    while hi - lo > 1:
        middle = (lo + hi) // 2
        if len(tokens(middle)) <= budget:
            lo = middle
        else:
            hi = middle
    ids = tokens(lo)
    if not budget - 32 <= len(ids) <= budget:
        raise ValueError("Unexpected tokenized prompt size")
    return ids


def check(runner):
    emit(**runner.info)
    ids = make_prompt(runner)
    emit(case="input", count=len(ids), token_hash=digest(ids))
    previous = None
    for label in ["cold", "replay"]:
        row = runner.infer(ids, 256, cache=True)
        tokens = row.pop("ids")
        text = answer(runner.tok, tokens)
        emit(case=label, answer=text[:100], count=len(tokens), token_hash=digest(tokens), **row)
        if row["cached"] != (len(ids) - 1 if previous is not None else 0):
            raise ValueError("Wrong cache length")
        if previous is not None and tokens != previous:
            raise ValueError("Cache replay drift")
        previous = tokens
    if "marmot" not in text.lower():
        raise ValueError("Early fact retrieval failed")
    emit(qualified="near-capacity retrieval and replay")


if __name__ == "__main__":
    args = arguments()
    if args.screen or args.mtp:
        raise SystemExit("This test uses the full vocabulary and prefix cache")
    with contextlib.closing(Runner(args)) as runner:
        check(runner)
