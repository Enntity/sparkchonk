# SPDX-License-Identifier: AGPL-3.0-only
"""Same-process prompt and decode comparison. Replay and model loading excluded."""

import contextlib
from statistics import median

from qualify import digest, emit
from run import Runner, answer, arguments


def notes(runner, n):
    text = (
        "Read these notes carefully. The safe access color is turquoise. "
        + "This line repeats to exercise the attention index. " * n
        + " What was the safe access color? One word."
    )
    return runner.encode([{"role": "user", "content": text}], "low")


def measure(runner):
    emit(**runner.info)

    def encode(p):
        return runner.encode([{"role": "user", "content": p}], "low")

    code = encode("Write a Python parser for a CSV file. Include extensive tests and examples.")
    targets = {}
    for mtp in [False, True]:
        for screen in [False, True]:
            runner.infer(code, 8, screen=screen, mtp=mtp)
            runs = [runner.infer(code, 96, screen=screen, mtp=mtp) for _ in range(3)]
            if not all(len(r["ids"]) == 96 and r["ids"] == runs[0]["ids"] for r in runs):
                raise ValueError("Short or nondeterministic code trial")
            row = runs[0]
            if mtp and row["ids"] != targets[screen]:
                raise ValueError("Verification differs from the matched target")
            targets[screen] = row["ids"]
            rates = [r["decode_tps"] for r in runs]
            emit(
                case="decode",
                mtp=mtp,
                screen=screen,
                rates=rates,
                median=median(rates),
                accepted=row.get("accepted"),
                drafted=row.get("drafted"),
                token_hash=digest(row["ids"]),
                steps=len(row["ids"]) - 1,
            )
    for n in (32, 128, 255, 910):
        ids = notes(runner, n)
        row = runner.infer(ids, 128)
        text = answer(runner.tok, row["ids"])
        emit(
            case="cold",
            prompt=len(ids),
            ttft=row["ttft_s"],
            tps=len(ids) / row["ttft_s"],
            answer=text[:70],
            token_hash=digest(row["ids"]),
        )
        if "turquoise" not in text.lower() or row["cached"]:
            raise ValueError("Cold retrieval failed")

    # End the prefix just below, at and past the graph transition.
    # The cache and MTP schedules consume the final prompt token singly.
    source = notes(runner, 255)
    for size in (2040, 2047, 2048, 2049):
        ids = source[: size - 64] + source[-64:]
        target = runner.infer(ids, 48, cache=True)
        paired = runner.infer(ids, 48, mtp=True)
        if target["ids"] != paired["ids"] or len(target["ids"]) + size <= 2049:
            raise ValueError(f"Verification at the index boundary failed for {size}")
        emit(
            case="boundary",
            prompt=size,
            count=len(target["ids"]),
            token_hash=digest(target["ids"]),
            identical=True,
            accepted=paired["accepted"],
            drafted=paired["drafted"],
        )
    emit(qualified="verified decode, cold retrieval and index boundaries")


if __name__ == "__main__":
    args = arguments()
    if args.mode != "spark" or not (args.mtp and args.screen) or args.context < 9000:
        raise SystemExit("compare requires --mode spark and context >= 9000")
    with contextlib.closing(Runner(args)) as engine:
        measure(engine)
