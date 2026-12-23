# SPDX-License-Identifier: AGPL-3.0-only
import io
import os
import queue
import sys
import unittest
from unittest.mock import patch

from run import arguments
from serving import pieces
from test_protocol import Tokens
from test_serving import fake


class TestSessions(unittest.TestCase):
    def args(self, *flags):
        with (
            patch.dict(os.environ, {"MODE": "spark", "PROFILE": "auto"}, clear=True),
            patch.object(
                sys, "argv", ["run", "--binary", "bin", "--weights", "weights", *flags]
            ),
            patch("sys.stderr", io.StringIO()),
        ):
            return arguments()

    def test_auto(self):
        a = self.args()
        self.assertEqual((a.context, a.lanes, a.prefill), (1048576, 16, 32768))
        self.assertTrue(a.sessions and a.mtp)
        self.assertEqual(a.session_slots, 32)
        b = self.args("--lanes", "32", "--session-slots", "64")
        self.assertEqual((b.lanes, b.session_slots), (32, 64))
        with self.assertRaises(SystemExit):
            self.args("--session-slots", "2")
        strict = self.args("--mode", "strict")
        self.assertEqual((strict.context, strict.lanes, strict.prefill), (1048576, 16, 16384))
        self.assertTrue(strict.sessions and strict.mtp and strict.screen)
        self.assertEqual(strict.session_slots, 32)
        self.assertFalse(self.args("--mode", "strict", "--no-mtp").sessions)
        self.assertEqual(self.args("--cache").lanes, 1)
        for args in [
            ("--kv-pool-tokens", "2048"),
            ("--prefix-cache-gb", "5"),
            ("--no-mtp", "--prefix-cache-dir", "/missing"),
        ]:
            with self.assertRaises(SystemExit):
                self.args(*args)

    def test_scope(self):
        r = fake()
        r.args = self.args()
        q = {"messages": [{"role": "user", "content": "Write a test."}]}
        for key in ["session_id", "cache_salt"]:
            self.assertEqual(r.prepare({**q, key: "project"})["scope"], "project")
            for bad in ([], 5, "", "x" * 257):
                with self.assertRaises(ValueError):
                    r.prepare({**q, key: bad})
        with self.assertRaises(ValueError):
            r.prepare({**q, "session_id": "a", "cache_salt": "b"})

    def test_sse_tool_boundary(self):
        t = Tokens()
        call = [
            9,
            *t.encode("list_files", False, False),
            32,
            *t.encode("{}", False, False),
        ]

        def events(stop):
            q = queue.SimpleQueue()
            q.put(call[:2])
            q.put(call[2:] + stop)
            return list(pieces(t, 2, q, len(call) + len(stop), tools=t))

        valid = events([2])
        self.assertEqual(valid[-1][2], "tool_calls")
        record = valid[0][0]["tool_calls"][0]
        self.assertEqual(record["index"], 0)
        self.assertEqual(record["function"], {"name": "list_files", "arguments": "{}"})
        clipped = events([])
        self.assertEqual(clipped[-1][2], "length")
        self.assertFalse(any("tool_calls" in row[0] for row in clipped))
