# SPDX-License-Identifier: AGPL-3.0-only
"""Time repeated uncached prompts, excluding the first CUDA library initialization."""

import contextlib
from statistics import median

from compare import notes
from context import make_prompt
from qualify import digest, emit
from run import Runner, answer, arguments


def sweep(runner):
    options = {"mtp": runner.args.mtp, "screen": runner.args.screen}
    emit(**runner.info, **options)
    runner.infer(notes(runner, 32), 1, **options)
    for ids, expected in [(notes(runner, 910), "turquoise"), (make_prompt(runner), "marmot")]:
        seconds = []
        previous = None
        for _ in range(3):
            result = runner.infer(ids, 256, **options)
            text = answer(runner.tok, result["ids"])
            if result["cached"] or expected not in text.lower():
                raise ValueError("Expected a cold retrieval")
            if previous and previous != result["ids"]:
                raise ValueError("Greedy tokens changed between repetitions")
            previous = result["ids"]
            seconds.append(result["ttft_s"])
        emit(
            case="cold",
            prompt=len(ids),
            input_hash=digest(ids),
            cached=0,
            seconds=seconds,
            ttft=median(seconds),
            tps=len(ids) / median(seconds),
            answer=text[:70],
            count=len(previous),
            token_hash=digest(previous),
        )
    emit(qualified="uncached repeat retrieval")


if __name__ == "__main__":
    args = arguments()
    if args.cache or args.context < 9000:
        raise SystemExit("sweep requires no cache and context >= 9000")
    with contextlib.closing(Runner(args)) as runner:
        sweep(runner)
