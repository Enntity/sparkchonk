# SPDX-License-Identifier: AGPL-3.0-only
"""Engine timing on the RigMark memo, using a local prompts.json without a nonce."""

import contextlib
import json
import os
from pathlib import Path
from statistics import median

from qualify import digest, emit
from run import Runner, answer, arguments


def measure(engine):
    prompts = json.loads(Path(os.environ["RIGMARK_PROMPTS"]).read_text())
    ids = engine.encode(
        [
            {"role": "system", "content": prompts["system"]},
            {"role": "user", "content": prompts["workloads"]["prose"]},
        ],
        "low",
    )
    limit = int(os.getenv("PROSE_CAP", "8192"))
    reps = int(os.getenv("PROSE_REPS", "3"))
    if reps < 1 or limit < 1:
        raise ValueError("Set positive PROSE_REPS and PROSE_CAP")
    opts = {"screen": engine.args.screen, "mtp": engine.args.mtp}
    emit(**engine.info, **opts, prompt_hash=digest(ids), cap=limit)
    engine.infer(ids, 12, **opts)
    previous = None
    rates = []
    for i in range(reps):
        row = engine.infer(ids, limit, **opts)
        tokens = row.pop("ids")
        text = answer(engine.tok, tokens)
        emit(
            trial=i + 1,
            count=len(tokens),
            visible_words=len(text.split()),
            sample=text[:120],
            ending=text[-90:],
            eos=tokens[-1] == engine.eos,
            token_hash=digest(tokens),
            **row,
        )
        if tokens[-1] == engine.eos and not text.strip():
            raise ValueError("No visible prose")
        if previous is not None and tokens != previous:
            raise ValueError("Greedy prose decode changed on replay")
        previous = tokens
        rates.append(row["decode_tps"])
    emit(median_tps=median(rates), min_tps=min(rates), max_tps=max(rates))


if __name__ == "__main__":
    if not os.environ.get("RIGMARK_PROMPTS"):
        raise SystemExit("Set RIGMARK_PROMPTS to the RigMark prompts.json file")
    with contextlib.closing(Runner(arguments())) as runner:
        measure(runner)
