# SPDX-License-Identifier: AGPL-3.0-only
"""Replay cold text on the same process, optionally after encoding the mascot."""

import contextlib
import json
import os
from pathlib import Path

from compare import notes
from context import make_prompt
from qualify import digest, emit
from run import Runner, arguments
from vision import prompt


def run(runner):
    if not (runner.args.screen and runner.args.mtp and runner.args.context == 32768):
        raise ValueError("This comparison requires the default 1x32k Spark recipe")
    opts = {"mtp": True, "screen": True}
    if os.environ.get("RESIDENT") == "1":
        cat = Path(__file__).resolve().parents[1] / "docs/assets/chonk.png"
        content = prompt("What color is the animal and what animal is it? Be concise.", [cat])
        result = runner.chat(
            {"messages": [{"role": "user", "content": content}], "max_tokens": 256}
        )
        text = result["choices"][0]["message"]["content"]
        emit(case="mascot", answer=text, **result["timings"])
        if not all(word in text.lower() for word in ("orange", "cat")):
            raise ValueError("Unexpected mascot description")
    runner.infer(notes(runner, 32), 1, **opts)
    for ids in [notes(runner, 910), make_prompt(runner)]:
        for trial in range(4):
            row = runner.infer(ids, 256, **opts)
            emit(
                case="retrieval",
                trial=trial,
                prompt=len(ids),
                tps=len(ids) / row["ttft_s"],
                token_hash=digest(row["ids"]),
                cached=row["cached"],
            )
    p = json.loads(Path(os.environ["RIGMARK_PROMPTS"]).read_text())
    ids = runner.encode(
        [
            {"role": "system", "content": p["system"]},
            {"role": "user", "content": p["workloads"]["prose"]},
        ],
        "low",
    )
    runner.infer(ids, 12, **opts)
    for trial in range(2):
        row = runner.infer(ids, 8192, **opts)
        emit(
            case="memo",
            trial=trial,
            prompt=len(ids),
            tps=row["decode_tps"],
            count=len(row["ids"]),
            token_hash=digest(row["ids"]),
            cached=row["cached"],
        )


if __name__ == "__main__":
    with contextlib.closing(Runner(arguments())) as worker:
        run(worker)
