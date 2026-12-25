# SPDX-License-Identifier: AGPL-3.0-only
import io
import json
import queue
import unittest
from types import SimpleNamespace

from run import Runner
from serving import Dispatch, Handler, Job, pieces


class Tokenizer:
    def id_to_byte_piece(self, i):
        return {7: b"h", 8: b"i", 9: b"\xe2\x82", 10: b"\xac"}[i]

    def encode(self, text, bos, eos):
        return [len(text), int(bos), int(eos)]


def fake():
    r = Runner.__new__(Runner)
    r.eos = 2
    r.tok = SimpleNamespace(instruct_tokenizer=SimpleNamespace(tokenizer=Tokenizer()))
    r.args = SimpleNamespace(
        context=64, mtp=False, screen=False, cache=False, lanes=2, effort="low"
    )
    r.encode = lambda messages, effort: [7, 8]
    r.child = SimpleNamespace(stdin=io.StringIO())
    return r


class TestServing(unittest.TestCase):
    def test_framing(self):
        h = Handler.__new__(Handler)
        h.server = SimpleNamespace(runner=fake())
        h.wfile = io.BytesIO()
        job = Job({"max_tokens": 32, "ids": [7, 8]})
        for chunk in ([34, 7], [8, 35], [9], [10, 2]):
            job.events.put(chunk)
        h.stream(job, {"stream_options": {"include_usage": True}})
        raw = h.wfile.getvalue().split(b"\n\n")
        self.assertEqual(raw[-2:], [b"data: [DONE]", b""])
        body = [json.loads(line[6:]) for line in raw[:-2]]
        choice = [entry["choices"][0] for entry in body[:-1]]
        self.assertEqual(
            [c["delta"] for c in choice],
            [{"role": "assistant"}, {"reasoning": "h"}, {"reasoning": "i"}, {"content": "€"}, {}],
        )
        self.assertEqual(choice[-1]["finish_reason"], "stop")
        self.assertEqual(
            body[-1]["usage"], {"prompt_tokens": 2, "completion_tokens": 7, "total_tokens": 9}
        )

    def test_limit_and_errors(self):
        q = queue.SimpleQueue()
        q.put([34, 7])
        self.assertEqual(
            list(pieces(Tokenizer(), 2, q, 2)), [({"reasoning": "h"}, 2, None), ({}, 2, "length")]
        )
        for error in ({}, RuntimeError("bad worker")):
            q.put(error)
            with self.assertRaises(RuntimeError):
                list(pieces(Tokenizer(), 2, q, 2))

    def test_mixed_batch(self):
        r = fake()
        events = iter(
            [
                {"lane": 0, "chunk": [7]},
                {"lane": 0, "chunk": [2]},
                {"batch": [{"ids": [7, 2]}, {"ids": [8]}]},
            ]
        )
        r.read = lambda: next(events)
        dispatch = Dispatch(r, window=2.0)
        a = Job({"stream": True, "ids": [7, 8]})
        b = Job({"stream": False, "ids": [9]})
        dispatch.telemetry.start(a)
        dispatch.telemetry.start(b)
        dispatch.jobs.put(a)
        dispatch.jobs.put(b)
        dispatch.close()
        self.assertEqual(json.loads(r.child.stdin.getvalue()), [a.body, b.body])
        self.assertEqual([a.events.get_nowait() for _ in range(3)], [[7], [2], {"ids": [7, 2]}])
        self.assertEqual(b.events.get_nowait(), {"ids": [8]})
        metrics = dispatch.telemetry.render({}).decode()
        self.assertIn("vllm:prompt_tokens_total 3\n", metrics)
        self.assertIn("vllm:generation_tokens_total 3\n", metrics)
        self.assertIn("vllm:generation_tokens_running 0\n", metrics)

    def test_error_propagation(self):
        r = fake()

        def fail():
            raise RuntimeError("device unavailable")

        r.read = fail
        dispatch = Dispatch(r)
        job = Job({"stream": True})
        dispatch.jobs.put(job)
        dispatch.close()
        self.assertIsInstance(job.events.get_nowait(), RuntimeError)

    def test_request(self):
        r = fake()
        self.assertEqual(r.prepare({"prompt": "abc"}, tokenize=True)["ids"], [3, 0, 0])
        q = {
            "messages": [{"role": "user", "content": "hi"}],
            "temperature": 1,
            "min_p": 0.005,
            "max_tokens": 4,
            "top_p": 1,
        }
        self.assertEqual(r.prepare(q)["sample"], [1, 0.005])
        for bad in [
            {"top_p": False},
            {"top_p": 0.7},
            {"temperature": True},
            {"temperature": float("nan")},
            {"min_p": -0.01},
            {"min_p": 2},
            {"temperature": 0},
            {"stream_options": {"include_usage": True}},
            {"stream": True, "stream_options": {"include_usage": 0}},
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                r.prepare(dict(q, **bad))
        r.args.screen = True
        r.args.mtp = True
        prepared = r.prepare(q)
        self.assertEqual(prepared["sample"], [1, 0.005])
        self.assertFalse(prepared["screen"] or prepared["mtp"])
        seen = []
        r.encode = lambda msgs, effort: (seen.append(msgs), [7, 8])[1]
        r.prepare(
            {
                "messages": [
                    {"role": "user", "content": "hi"},
                    {"role": "assistant", "content": ""},
                    {"role": "user", "content": "retry"},
                ],
                "max_tokens": 4,
            }
        )
        self.assertEqual(seen[-1][1]["content"], " ")

    def test_text_parts_do_not_consume_image_slots(self):
        import threading

        r = fake()
        r.args.sessions = True
        r.tok = SimpleNamespace(
            instruct_tokenizer=SimpleNamespace(tokenizer=Tokenizer()),
            encode_chat_completion=lambda req: SimpleNamespace(tokens=[7, 8], images=[]),
        )
        req_body = json.dumps(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "<system-reminder>hi</system-reminder>"},
                            {"type": "text", "text": "Yo"},
                        ],
                    }
                ],
                "tools": [
                    {
                        "type": "function",
                        "function": {
                            "name": "read",
                            "description": "Read",
                            "parameters": {"type": "object", "properties": {}},
                        },
                    }
                ],
            }
        ).encode()
        h = Handler.__new__(Handler)
        h.path = "/tokenize"
        h.headers = {"Content-Length": str(len(req_body))}
        h.rfile = io.BytesIO(req_body)
        h.wfile = io.BytesIO()
        sent = []
        h.send = lambda status, obj: sent.append((status, obj))
        # Exhaust image_slots completely (0 available): a text-only part list must still succeed.
        sem = threading.BoundedSemaphore(1)
        sem.acquire()
        h.server = SimpleNamespace(runner=r, image_slots=sem)
        h.handle_request()
        self.assertEqual(sent, [(200, {"count": 2, "tokens": [7, 8]})])

    def test_streaming_multi_tool_calls_and_truncation(self):
        class ToolTok:
            def id_to_byte_piece(self, i):
                return chr(i - 100).encode("utf-8") if i >= 100 else b""

            def decode(self, ids):
                return "".join(chr(i - 100) for i in ids if i >= 100)

        tok = ToolTok()
        enc = lambda s: [100 + ord(c) for c in s]
        prefix = enc("Ok.")
        c1 = [9, *enc("fn1"), 32, *enc('{"a":1}')]
        c2_trunc = [9, *enc("fn2"), 32, *enc('{"b":')]

        # Truncated mid-second-call: emits prefix, emits valid c1 immediately at second 9,
        # drops incomplete c2_trunc without leaking raw JSON to content, finishes with length.
        q = queue.SimpleQueue()
        stream_tokens = [*prefix, *c1, *c2_trunc]
        q.put(stream_tokens)
        out = list(pieces(tok, 2, q, len(stream_tokens), raw=False, tools=tok))
        contents = "".join(d.get("content", "") for d, _, _ in out)
        emitted_calls = [tc for d, _, _ in out for tc in d.get("tool_calls", [])]
        self.assertEqual(contents, "Ok.")
        self.assertEqual(len(emitted_calls), 1)
        self.assertEqual(emitted_calls[0]["index"], 0)
        self.assertEqual(emitted_calls[0]["function"], {"name": "fn1", "arguments": '{"a":1}'})
        self.assertEqual(out[-1][2], "length")

        # Complete two-call stream reaching EOS emits both calls cleanly and finishes with tool_calls.
        c2_ok = [9, *enc("fn2"), 32, *enc('{"b":2}')]
        q2 = queue.SimpleQueue()
        all_ok = [*prefix, *c1, *c2_ok, 2]
        q2.put(all_ok)
        out2 = list(pieces(tok, 2, q2, 100, raw=False, tools=tok))
        contents2 = "".join(d.get("content", "") for d, _, _ in out2)
        emitted2 = [tc for d, _, _ in out2 for tc in d.get("tool_calls", [])]
        self.assertEqual(contents2, "Ok.")
        self.assertEqual([tc["index"] for tc in emitted2], [0, 1])
        self.assertEqual([tc["function"]["name"] for tc in emitted2], ["fn1", "fn2"])
        self.assertEqual(out2[-1][2], "tool_calls")
