# SPDX-License-Identifier: AGPL-3.0-only
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "results/0.1.0"


class TestReceipts(unittest.TestCase):
    def test_tokens(self):
        outputs = {}
        for name in ["pair-old", "pair-text", "pair-resident", "release-regression"]:
            rows = [json.loads(line) for line in (ROOT / f"{name}.jsonl").read_text().splitlines()]
            prompts = [row["prompt"] for row in rows if "trial" in row]
            self.assertEqual(prompts, [8229] * 4 + [32502] * 4 + [99] * 2)
            for r in rows:
                self.assertEqual(r["cached"], 0)
                if "trial" in r:
                    expected = outputs.setdefault(r["prompt"], r["token_hash"])
                    self.assertEqual(expected, r["token_hash"])
        for variant in ("before", "after"):
            for task in ("sweep", "prose"):
                for line in (ROOT / f"{variant}-{task}.jsonl").read_text().splitlines():
                    row = json.loads(line)
                    if "token_hash" in row:
                        self.assertEqual(row["token_hash"], outputs[row["prompt"]])
