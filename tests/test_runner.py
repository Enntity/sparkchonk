# SPDX-License-Identifier: AGPL-3.0-only
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from fetch import verify
from run import answer, thought


class Tokenizer:
    @staticmethod
    def decode(ids):
        return ",".join(map(str, ids))


class Tests(unittest.TestCase):
    def test_hidden_thought(self):
        self.assertEqual(answer(Tokenizer(), [34, 17, 21, 35, 65, 99]), "65,99")
        self.assertEqual(answer(Tokenizer(), [34, 17, 21]), "")
        self.assertEqual(answer(Tokenizer(), [70, 71]), "70,71")
        self.assertEqual(thought(Tokenizer(), [34, 17, 21, 35, 65, 99]), "17,21")
        self.assertEqual(thought(Tokenizer(), [34, 17, 21, 2]), "17,21")
        self.assertEqual(thought(Tokenizer(), [70, 71]), "")

    def test_non_streaming_response_includes_reasoning(self):
        from run import Runner

        runner = Runner.__new__(Runner)
        runner.tok = Tokenizer()
        runner.eos = 2
        resp = runner.response(
            {"prompt": 4, "cached": 0, "ids": [34, 17, 21, 35, 65, 99, 2]},
            "sparkchonk-nano",
            {},
        )
        msg = resp["choices"][0]["message"]
        self.assertEqual(msg["content"], "65,99")
        self.assertEqual(msg["reasoning"], "17,21")
        resp_plain = runner.response(
            {"prompt": 4, "cached": 0, "ids": [65, 99, 2]},
            "sparkchonk-nano",
            {},
        )
        self.assertNotIn("reasoning", resp_plain["choices"][0]["message"])

    def test_prepare_strips_echoed_assistant_reasoning(self):
        from run import Runner

        runner = Runner.__new__(Runner)
        runner.eos = 2
        runner.args = SimpleNamespace(
            effort="low", context=32768, mtp=True, screen=True, cache=False, vision=True
        )
        seen = []
        runner.encode = lambda msgs, effort: (seen.append(msgs), [1, 7])[1]
        runner.prepare(
            {
                "messages": [
                    {"role": "user", "content": "Remember abc."},
                    {
                        "role": "assistant",
                        "content": "OK",
                        "reasoning": "thinking...",
                        "reasoning_content": "legacy",
                    },
                    {"role": "user", "content": "Repeat it."},
                ],
                "max_tokens": 16,
            }
        )
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0][1], {"role": "assistant", "content": "OK"})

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
            legacy = root / "NemoChonk-Nano-95B-A7B-DFlash2"
            drafter = root / "NemoChonk-Nano-95B-A7B-DFlash2-tlwu"
            weights.mkdir()
            legacy.mkdir()
            (legacy / "model.safetensors").write_bytes(b"ok")

            def parse(*flags):
                with (
                    patch.dict(os.environ, {"MODE": "spark", "PROFILE": "auto"}, clear=True),
                    patch.object(
                        sys, "argv", ["run", "--binary", "bin", "--weights", str(weights), *flags]
                    ),
                    patch("sys.stderr", io.StringIO()),
                ):
                    return arguments()

            self.assertEqual(parse().drafter, legacy)
            drafter.mkdir()
            (drafter / "model.safetensors").write_bytes(b"ok")
            self.assertEqual(parse().drafter, drafter)
            self.assertIsNone(parse("--no-drafter").drafter)
            self.assertEqual(parse("--drafter", str(drafter)).drafter, drafter)
            with self.assertRaises(SystemExit):
                parse("--drafter", str(root / "missing"))
