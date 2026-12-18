# SPDX-License-Identifier: AGPL-3.0-only
"""Matched cold, graph, replay, and optional screened-head checks on one process."""

import contextlib
import hashlib
import json
import re

from run import Runner, answer, arguments

CASES = [
    ("Answer with the number only. What is 19 plus 23?", r"\b42\b"),
    ("What is the capital city of France? Answer with a single word.", r"\bParis\b"),
    (
        "Write a Python function named add that returns the sum of a and b. Code only.",
        r"def\s+add\s*\(",
    ),
]


def emit(**data):
    print(json.dumps(data), flush=True)


def digest(tokens):
    return hashlib.sha256(json.dumps(tokens).encode()).hexdigest()


def test(runner):
    emit(**runner.info)

    def infer(label, ids, n, **opts):
        row = runner.infer(ids, n, **opts)
        tokens = row.pop("ids")
        emit(case=label, count=len(tokens), token_hash=digest(tokens), **row)
        return tokens, row

    encode = lambda p: runner.encode([{"role": "user", "content": p}], "low")
    bos, _ = infer("bos", [1], 1, serial=True)
    emit(case="first-token", top1=bos[0])
    if runner.args.mode == "strict" and bos != [1035]:
        raise ValueError("Unexpected top token for the CPU reference input")
    first = encode(CASES[0][0])
    serial, _ = infer("eager", first, 12, serial=True)
    graph, _ = infer("graph", first, 12)
    if serial != graph:
        raise ValueError("eager and tiled graph token IDs differ")
    for i, (msg, regex) in enumerate(CASES):
        ids = encode(msg)
        full, _ = infer(f"full-{i}", ids, 256, cache=True)
        text = answer(runner.tok, full)
        ok = bool(re.search(regex, text, re.IGNORECASE))
        emit(case=f"answer-{i}", passed=ok, answer=text[:200])
        if not ok:
            raise ValueError(f"failed task {i}")
        replay, row = infer(f"replay-{i}", ids, 256, cache=True)
        if row["cached"] != len(ids) - 1 or replay != full:
            raise ValueError("prefix replay mismatch")
        if runner.args.screen:
            fast, _ = infer(f"screen-{i}", ids, 256, cache=True, screen=True)
            emit(
                case=f"screen-agreement-{i}",
                identical=fast == full,
                passed=bool(re.search(regex, answer(runner.tok, fast), re.IGNORECASE)),
            )
        if runner.args.mtp:
            draft, _ = infer(f"mtp-{i}", ids, 256, mtp=True)
            emit(
                case=f"mtp-agreement-{i}",
                identical=draft == full,
                passed=bool(re.search(regex, answer(runner.tok, draft), re.IGNORECASE)),
            )
    again, _ = infer("reset", first, 12, cache=False)
    if again != serial:
        raise ValueError("sequence reset failed")
    text = (
        "Read these notes carefully. The safe access color is turquoise. "
        + "This line repeats to exercise the attention index. " * 255
        + " What was the safe access color? One word."
    )
    long = encode(text)
    if len(long) <= 2048:
        raise ValueError("test did not reach sparse attention")
    cold, _ = infer("sparse", long, 128, cache=True)
    hit, row = infer("sparse-replay", long, 128, cache=True)
    if (
        cold != hit
        or row["cached"] != len(long) - 1
        or "turquoise" not in answer(runner.tok, cold).lower()
    ):
        raise ValueError("sparse retrieval/replay failed")
    if runner.args.mtp:
        spec, _ = infer("sparse-mtp", long, 128, mtp=True)
        emit(
            case="sparse-mtp-agreement",
            identical=spec == cold,
            passed="turquoise" in answer(runner.tok, spec).lower(),
        )
    code = encode("Write a Python parser for a CSV file. Include extensive tests and examples.")
    # Let each enabled CUDA graph capture once before the timed trials.
    for screen in [False, True] if runner.args.screen else [False]:
        for mtp in [False, True] if runner.args.mtp else [False]:
            infer(f"warm-screen{int(screen)}-mtp{int(mtp)}", code, 6, screen=screen, mtp=mtp)
    for i in range(3):
        full, _ = infer(f"code-{i}", code, 96)
        if runner.args.screen:
            fast, _ = infer(f"code-screen-{i}", code, 96, screen=True)
            emit(case=f"code-agreement-{i}", identical=fast == full)
        if runner.args.mtp:
            draft, _ = infer(f"code-mtp-{i}", code, 96, mtp=True)
            emit(case=f"code-mtp-agreement-{i}", identical=draft == full)
            if runner.args.screen:
                both, _ = infer(f"code-both-{i}", code, 96, mtp=True, screen=True)
                emit(case=f"code-both-agreement-{i}", identical=both == fast)
    emit(qualified="greedy TP1 smoke", screened=runner.args.screen, mtp=runner.args.mtp)


if __name__ == "__main__":
    with contextlib.closing(Runner(arguments())) as worker:
        test(worker)
