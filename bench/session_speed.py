# SPDX-License-Identifier: AGPL-3.0-only
"""Fixed uncached retrieval and full prose on the live dispatcher or the RC binary."""

import contextlib
import json
import os
import time
from pathlib import Path
from types import SimpleNamespace

from compare import notes
from context import make_prompt
from qualify import digest, emit
from run import Runner, answer, arguments
from serving import Dispatch, Job


def check(r):
    baseline = not r.args.sessions
    d = Dispatch(r)
    serial = 0

    def generate(ids, limit):
        nonlocal serial
        serial += 1
        body = {
            "ids": ids,
            "max_tokens": limit,
            "eos": r.eos,
            "mtp": True,
            "screen": True,
            "stream": True,
            "serial": False,
            "cache": False,
        }
        if not baseline:
            body["scope"] = f"cold-{serial}"
        job = Job(body)
        start = time.monotonic()
        d.jobs.put(job)
        first = None
        while True:
            event = job.events.get()
            if isinstance(event, Exception):
                raise event
            if isinstance(event, dict):
                break
            if first is None:
                first = time.monotonic()
        assert first is not None and not event["cached"] and event["ids"] == job.tokens
        event["wall_ttft_s"] = first - start
        return event

    try:
        emit(
            context=r.args.context,
            lanes=r.args.lanes,
            prefill=r.args.prefill,
            baseline=baseline,
            kv_pool_tokens=r.info.get("kv_pool_tokens"),
        )
        prompts = json.loads(Path(os.environ["RIGMARK_PROMPTS"]).read_text())
        memo = r.encode(
            [
                {"role": "system", "content": prompts["system"]},
                {"role": "user", "content": prompts["workloads"]["prose"]},
            ],
            "low",
        )
        inventory = make_prompt(
            SimpleNamespace(args=SimpleNamespace(context=32768), encode=r.encode)
        )
        generate(notes(r, 32), 12)
        for name, ids, limit, expected in [
            ("retrieval", notes(r, 910), 256, "turquoise"),
            ("retrieval", inventory, 256, "marmot"),
            ("memo", memo, 8192, None),
        ]:
            for trial in range(3):
                row = generate(ids, limit)
                tokens = row["ids"]
                if expected and expected not in answer(r.tok, tokens).lower():
                    raise ValueError("retrieval mismatch")
                emit(
                    case=name,
                    trial=trial,
                    prompt=len(ids),
                    input_hash=digest(ids),
                    count=len(tokens),
                    token_hash=digest(tokens),
                    cached=row["cached"],
                    admission_s=row.get("admission_s"),
                    ttft_s=row["ttft_s"],
                    wall_ttft_s=row["wall_ttft_s"],
                    prefill_tps=len(ids) / row["ttft_s"],
                    decode_tps=row["decode_tps"],
                )
    finally:
        d.close()


if __name__ == "__main__":
    opts = arguments()
    if os.getenv("BASELINE") == "1":
        opts.sessions = False
    with contextlib.closing(Runner(opts)) as runner:
        check(runner)
