# SPDX-License-Identifier: AGPL-3.0-only
"""Run against a fresh four-lane server with exactly two physical KV pages."""

import concurrent.futures
import json
import threading
import urllib.request

from http_sessions import ROOT, request, run, stream


def status():
    with urllib.request.urlopen(ROOT + "/health") as response:
        return json.load(response)


def check():
    meta = status()
    assert meta["context"] == meta["kv_pool_tokens"] == 32768
    assert meta["lanes"] == 4 and meta["session_slots"] >= 4
    a = request("pressure-a", "What is 6 times 7? Give just the number.")
    first = run(a)
    assert first["timings"]["cached"] == 0
    b = request("pressure-b", "Write a guide to testing compilers.")
    b.update(max_tokens=256, ignore_eos=True)
    active = threading.Event()
    with concurrent.futures.ThreadPoolExecutor(1) as executor:
        streaming = executor.submit(stream, b, active)
        assert active.wait(60)
        # This request needs both physical pages until its early EOS. It
        # cannot run alongside the live stream even with three lanes free.
        c = request("pressure-c", "What is 2 plus 2? Reply with one digit.")
        c.update(max_tokens=16384)
        large = run(c)
        assert not large["timings"]["joined"]
        assert "4" in large["choices"][0]["message"]["content"]
        assert streaming.result()[2]["completion_tokens"] == 256
    assert status()["kv_mapped_tokens"] == 16384
    cold = run(a)
    assert cold["timings"]["cached"] == 0 and cold["choices"] == first["choices"]
    hot = run(a)
    assert hot["timings"]["cached"] == first["timings"]["prompt"] - 1
    assert status()["kv_mapped_tokens"] == 32768
    print(json.dumps({"verified": "admission under pressure and tail reclamation"}))


if __name__ == "__main__":
    check()
