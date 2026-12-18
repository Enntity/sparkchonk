# SPDX-License-Identifier: AGPL-3.0-only
"""Keep the published performance comparison and session claims reproducible."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "results/0.2.0-rc.1"


def rows(name):
    return [
        json.loads(line) for line in (ROOT / f"{name}.jsonl").read_text().splitlines()
    ]


class TestSessionReceipts(unittest.TestCase):
    def test_uncached_controls(self):
        signatures = {}
        for version in ("baseline", "candidate"):
            for run in ("a", "b"):
                config, *samples = rows(f"{version}-{run}")
                self.assertEqual(config["baseline"], version == "baseline")
                self.assertEqual((config["lanes"], config["prefill"]), (4, 16384))
                self.assertEqual(
                    [r["prompt"] for r in samples], [8229] * 3 + [32502] * 3 + [99] * 3
                )
                for sample in samples:
                    self.assertEqual(sample["cached"], 0)
                    n = sample["prompt"]
                    self.assertAlmostEqual(sample["prefill_tps"], n / sample["ttft_s"])
                    sig = (sample["input_hash"], sample["token_hash"], sample["count"])
                    self.assertEqual(sig, signatures.setdefault(n, sig))
        self.assertEqual(signatures[99][-1], 1263)

    def test_window(self):
        for label, context in (("1m", 1048576), ("32k", 32768)):
            cfg, short, cold, warm, other, end = rows(label)
            self.assertEqual(cfg["context"], context)
            self.assertEqual(cold["prompt"], context - 256)
            self.assertEqual(cold["cached"], 0)
            self.assertTrue(short["joined"])
            self.assertLess(short["wall_s"], cold["wall_s"])
            self.assertIn("marmot", cold["text"].lower())
            self.assertIn("42", short["text"])
            for a, b in [(cold, warm), (short, other)]:
                self.assertEqual(a["token_hash"], b["token_hash"])
                self.assertEqual(b["cached"], a["prompt"] - 1)
                self.assertEqual(b["source"], "device")
            self.assertTrue(end["qualified"])

    def test_clients(self):
        late = next(r for r in rows("sessions") if "late_completed" in r)
        self.assertEqual((late["late_completed"], late["peak"]), (5, 4))
        self.assertLess(late["late_wall_s"], late["long_wall_s"])
        hit = rows("restore")[0]
        self.assertEqual(hit["cache_source"], "nvme")
        self.assertEqual(hit["cached"], hit["prompt"] - 1)
        self.assertTrue(rows("tools")[0]["verified_tool_result"])
        self.assertTrue(rows("pressure")[-1]["verified"])
