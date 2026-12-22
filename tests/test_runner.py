# SPDX-License-Identifier: AGPL-3.0-only
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from fetch import verify
from run import answer


class Tokenizer:
    @staticmethod
    def decode(ids):
        return ",".join(map(str, ids))


class Tests(unittest.TestCase):
    def test_hidden_thought(self):
        self.assertEqual(answer(Tokenizer(), [34, 17, 21, 35, 65, 99]), "65,99")
        self.assertEqual(answer(Tokenizer(), [34, 17, 21]), "")
        self.assertEqual(answer(Tokenizer(), [70, 71]), "70,71")

    def test_bad_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "file"
            path.write_text("bad")
            with self.assertRaises(ValueError):
                verify(path, "0" * 64)

    def test_bad_requests(self):
        from run import Runner

        runner = Runner.__new__(Runner)
        runner.args = SimpleNamespace(effort="low", mtp=True)
        valid = {"messages": [{"role": "user", "content": "Hello"}]}
        for invalid in (
            {"stream": True},
            {"model": "wrong"},
            {"messages": []},
            {"temperature": -1},
            {"tools": []},
            {"reasoning_effort": "unknown"},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                runner.chat(dict(valid, **invalid))

    def test_budget(self):
        from run import Runner

        runner = Runner.__new__(Runner)
        runner.args = SimpleNamespace(context=4)
        for budget in (0, -1, 3, None, True, 1.5):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                runner.infer([1, 2], budget)

    def test_drafter_flags(self):
        import io
        import os
        import sys
        from unittest.mock import patch
        from run import arguments

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            weights = root / "NemoChonk-Nano-95B-A7B-Preview"
            drafter = root / "NemoChonk-Nano-95B-A7B-DFlash2"
            weights.mkdir()
            drafter.mkdir()
            (drafter / "model.safetensors").write_bytes(b"ok")

            def parse(*flags):
                with (
                    patch.dict(os.environ, {"MODE": "spark", "PROFILE": "auto"}, clear=True),
                    patch.object(
                        sys, "argv", ["run", "--binary", "bin", "--weights", str(weights), *flags]
                    ),
                    patch("sys.stderr", io.StringIO()),
                ):
                    return arguments()

            self.assertEqual(parse().drafter, drafter)
            self.assertIsNone(parse("--no-drafter").drafter)
            self.assertEqual(parse("--drafter", str(drafter)).drafter, drafter)
            with self.assertRaises(SystemExit):
                parse("--drafter", str(root / "missing"))
