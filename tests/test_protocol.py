# SPDX-License-Identifier: AGPL-3.0-only
import unittest
from types import SimpleNamespace

import tool_calls
from run import Runner


class Tokens:
    def encode(self, text, bos, eos):
        return ([1] if bos else []) + [100 + ord(c) for c in text]

    def decode(self, ids):
        return "".join(chr(i - 100) for i in ids if i >= 100)


class Protocol(unittest.TestCase):
    def setUp(self):
        self.r = Runner.__new__(Runner)
        self.r.eos = 2
        self.r.args = SimpleNamespace(
            effort="low", context=32768, mtp=True, screen=True, cache=False
        )
        self.r.tok = SimpleNamespace(instruct_tokenizer=SimpleNamespace(tokenizer=Tokens()))
        self.r.encode = lambda messages, effort: [1, 7]

    def test_fixed_greedy(self):
        body = self.r.prepare(
            {
                "seed": 17,
                "messages": [{"role": "user", "content": "Hello"}],
                "ignore_eos": True,
                "chat_template_kwargs": {"enable_thinking": False},
            }
        )
        self.assertEqual(body["eos"], 262144)
        self.assertEqual(body["ids"], [1, 7, 34, 35])
        for value in ["1", False, {}, None]:
            with self.assertRaises(ValueError):
                self.r.prepare({"seed": value, "messages": []})

    def test_completions(self):
        r = self.r
        req = {
            "prompt": [134, 190],
            "add_special_tokens": False,
            "max_tokens": 8,
            "stream": True,
            "ignore_eos": True,
            "cache_salt": "first",
        }
        body = r.prepare(req, raw=True)
        self.assertEqual(body["ids"], req["prompt"])
        self.assertEqual(body["cache_salt"], "first")
        self.assertTrue(body["cache"] and not body["mtp"])
        echo = r.prepare({"prompt": "hello", "echo": True, "logprobs": 1}, raw=True)
        self.assertTrue(echo["logprobs"])
        self.assertFalse(echo["cache"] or echo["screen"])
        self.assertEqual(echo["ids"][0], 1)
        for bad in [
            {"prompt": [-1]},
            {"prompt": [True]},
            {"prompt": [262144]},
            {"cache_salt": ""},
            {"max_tokens": 32768},
            {"logprobs": 1},
            {"echo": True},
        ]:
            with self.assertRaises(ValueError):
                r.prepare({**req, **bad}, raw=True)

    def test_calls(self):
        t = Tokens()
        call = [9, *t.encode("list_files", False, False), 32, *t.encode("{}", False, False)]
        text, calls = tool_calls.parse(t, [34, *call, 35, *call, *call, 2])
        self.assertEqual(text, "")
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0]["function"], {"name": "list_files", "arguments": "{}"})
        self.assertEqual(len(calls[1]["id"]), 9)
        self.assertEqual(tool_calls.parse(t, [*call[:-1], 2])[1], [])
