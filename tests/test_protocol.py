# SPDX-License-Identifier: AGPL-3.0-only
import contextlib
import io
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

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

    def test_max_completion_tokens_alias(self):
        body = self.r.prepare(
            {
                "messages": [{"role": "user", "content": "Hello"}],
                "max_completion_tokens": 9,
            }
        )
        self.assertEqual(body["max_tokens"], 9)
        body = self.r.prepare(
            {
                "messages": [{"role": "user", "content": "Hello"}],
                "max_tokens": 4,
                "max_completion_tokens": 9,
            }
        )
        self.assertEqual(body["max_tokens"], 9)
        body = self.r.prepare(
            {
                "messages": [{"role": "user", "content": "Hello"}],
                "max_tokens": 0,
                "max_completion_tokens": 9,
            }
        )
        self.assertEqual(body["max_tokens"], 9)
        for bad in (0, -1, True, "9"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.r.prepare(
                    {
                        "messages": [{"role": "user", "content": "Hello"}],
                        "max_completion_tokens": bad,
                    }
                )

    def test_parallel_tool_calls_and_store_accepted(self):
        for request in (
            {"parallel_tool_calls": True},
            {"parallel_tool_calls": False},
            {"store": False},
            {"store": True},
        ):
            with self.subTest(request=request):
                self.r.prepare(
                    {
                        "messages": [{"role": "user", "content": "Hello"}],
                        "max_tokens": 4,
                        **request,
                    }
                )
        for request in ({"parallel_tool_calls": "yes"}, {"store": 0}):
            with self.subTest(request=request), self.assertRaises(ValueError):
                self.r.prepare(
                    {
                        "messages": [{"role": "user", "content": "Hello"}],
                        **request,
                    }
                )

    def test_unknown_fields_logged_and_ignored(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SPARKCHONK_IGNORE_UNKNOWN_FIELDS", None)
            out = io.StringIO()
            with contextlib.redirect_stderr(out):
                body = self.r.prepare(
                    {
                        "messages": [{"role": "user", "content": "Hello"}],
                        "max_tokens": 4,
                        "some_client_field": 1,
                    }
                )
            self.assertEqual(body["max_tokens"], 4)
            self.assertIn("some_client_field", out.getvalue())
        with patch.dict(os.environ, {"SPARKCHONK_IGNORE_UNKNOWN_FIELDS": "0"}):
            with self.assertRaises(ValueError):
                self.r.prepare(
                    {
                        "messages": [{"role": "user", "content": "Hello"}],
                        "some_client_field": 1,
                    }
                )

    def test_response_format_rejected(self):
        with patch.dict(os.environ, {"SPARKCHONK_IGNORE_UNKNOWN_FIELDS": "1"}):
            with self.assertRaises(ValueError):
                self.r.prepare(
                    {
                        "messages": [{"role": "user", "content": "Hello"}],
                        "response_format": {"type": "json_schema"},
                    }
                )

    def test_invalid_model_values_raise_value_error(self):
        for value in ({}, []):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.r.prepare(
                        {"model": value, "messages": [{"role": "user", "content": "Hi"}]}
                    )
                with self.assertRaises(ValueError):
                    self.r.prepare({"model": value, "prompt": "Hi"}, tokenize=True)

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

    def test_truncated_calls_keep_completed_and_never_leak_markup(self):
        t = Tokens()
        prefix = t.encode("Applying edits.", False, False)
        call1 = [9, *t.encode("edit_a", False, False), 32, *t.encode('{"x":1}', False, False)]
        call2 = [9, *t.encode("edit_b", False, False), 32, *t.encode('{"y":', False, False)]
        # Truncated mid-second-call: keep call1, drop incomplete call2, preserve only pre-tool prose.
        text, calls = tool_calls.parse(t, [*prefix, *call1, *call2], truncated=True)
        self.assertEqual(text, "Applying edits.")
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["function"], {"name": "edit_a", "arguments": '{"x":1}'})
        # Truncated mid-first-call: return zero calls and only pre-tool prose (never raw JSON).
        text2, calls2 = tool_calls.parse(t, [*prefix, *call2], truncated=True)
        self.assertEqual(text2, "Applying edits.")
        self.assertEqual(calls2, [])

    def test_non_streaming_response_truncated_tool_call(self):
        t = Tokens()
        self.r.tok = t
        prefix = t.encode("Working.", False, False)
        call1 = [9, *t.encode("edit_a", False, False), 32, *t.encode('{"x":1}', False, False)]
        call2 = [9, *t.encode("edit_b", False, False), 32, *t.encode('{"y":', False, False)]
        resp = self.r.response(
            {"prompt": 5, "cached": 0, "ids": [*prefix, *call1, *call2]},
            "sparkchonk-nano",
            {"tools": [{"type": "function", "function": {"name": "edit_a"}}]},
        )
        ch = resp["choices"][0]
        self.assertEqual(ch["finish_reason"], "length")
        self.assertEqual(ch["message"]["content"], "Working.")
        self.assertEqual(len(ch["message"]["tool_calls"]), 1)
        self.assertEqual(ch["message"]["tool_calls"][0]["function"]["name"], "edit_a")

    def test_tool_choice_none_suppresses_tools(self):
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "edit_a",
                    "parameters": {"type": "object", "properties": {}},
                },
            }
        ]
        for request in ({"tools": tools, "tool_choice": "none"}, {"tool_choice": "none"}):
            with self.subTest(request=request):
                body = self.r.prepare(
                    {
                        "messages": [{"role": "user", "content": "Hello"}],
                        "max_tokens": 4,
                        **request,
                    }
                )
                # Tools dropped: the plain (no-tools) encoding path is used.
                self.assertEqual(body["ids"], [1, 7])
        for bad in ({"type": "function", "function": {"name": "edit_a"}}, "bogus"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.r.prepare(
                    {
                        "messages": [{"role": "user", "content": "Hello"}],
                        "tools": tools,
                        "tool_choice": bad,
                    }
                )
        t = Tokens()
        self.r.tok = t
        prefix = t.encode("Working.", False, False)
        call = [9, *t.encode("edit_a", False, False), 32, *t.encode('{"x":1}', False, False)]
        resp = self.r.response(
            {"prompt": 5, "cached": 0, "ids": [*prefix, *call, 2]},
            "sparkchonk-nano",
            {"tools": tools, "tool_choice": "none"},
        )
        msg = resp["choices"][0]["message"]
        self.assertNotIn("tool_calls", msg)
        self.assertEqual(msg["content"], "Working.")

    def test_tool_choice_required_rejected(self):
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "edit_a",
                    "parameters": {"type": "object", "properties": {}},
                },
            }
        ]
        for request in (
            {"tools": tools, "tool_choice": "required"},
            {"tool_choice": "required"},
        ):
            with self.subTest(request=request), self.assertRaises(ValueError):
                self.r.prepare(
                    {
                        "messages": [{"role": "user", "content": "Hello"}],
                        **request,
                    }
                )

    def test_tool_conversations_accept_text_parts_and_user_images(self):
        from test_vision import image_part

        # OpenAI content-part lists of text blocks (e.g., OMP system-reminder + prompt, tool parts).
        msgs = [
            {"role": "system", "content": [{"type": "text", "text": "You are helpful."}]},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "<system-reminder>Today</system-reminder>"},
                    {"type": "text", "text": "Yo"},
                ],
            },
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "abcdef123",
                        "type": "function",
                        "function": {"name": "read", "arguments": '{"path":"a"}'},
                    }
                ],
            },
            {
                "role": "tool",
                "tool_call_id": "abcdef123",
                "content": [{"type": "text", "text": "contents"}],
            },
        ]
        self.assertEqual(tool_calls.messages_ok(msgs), 0)

        # User inline images remain validated and allowed alongside tools when vision is enabled.
        img_msgs = [
            {
                "role": "user",
                "content": [image_part(), {"type": "text", "text": "Inspect this"}],
            }
        ]
        self.assertEqual(tool_calls.messages_ok(img_msgs, vision_enabled=True), 1)
        with self.assertRaises(ValueError):
            tool_calls.messages_ok(img_msgs, vision_enabled=False)

        # Reject empty lists, non-user images, unsupported parts, and None on user/tool messages.
        for bad in [
            [{"role": "user", "content": []}],
            [{"role": "user", "content": None}],
            [{"role": "tool", "tool_call_id": "abcdef123", "content": None}],
            [{"role": "system", "content": [image_part()]}],
            [{"role": "assistant", "content": [image_part()]}],
            [{"role": "tool", "tool_call_id": "abcdef123", "content": [image_part()]}],
            [{"role": "user", "content": [{"type": "audio_url"}]}],
        ]:
            with self.subTest(bad=bad), self.assertRaises((TypeError, ValueError)):
                tool_calls.messages_ok(bad)

        # Runner.prepare preserves session scope for text-part tool requests.
        encoded_reqs = []
        self.r.args.sessions = True
        self.r.tok = SimpleNamespace(
            instruct_tokenizer=SimpleNamespace(tokenizer=Tokens()),
            encode_chat_completion=lambda req: (
                encoded_reqs.append(req),
                SimpleNamespace(tokens=[1, 7, 8], images=[]),
            )[1],
        )
        body = self.r.prepare(
            {
                "session_id": "omp-session-1",
                "tools": [
                    {
                        "type": "function",
                        "function": {
                            "name": "read",
                            "description": "Read a file",
                            "parameters": {"type": "object", "properties": {}},
                        },
                    }
                ],
                "messages": msgs[:2],
                "max_tokens": 16,
            }
        )
        self.assertEqual(body["ids"], [1, 7, 8])
        self.assertEqual(body["scope"], "omp-session-1")
        self.assertNotIn("images", body)
        self.assertEqual(len(encoded_reqs), 1)
