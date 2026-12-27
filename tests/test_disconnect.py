# SPDX-License-Identifier: AGPL-3.0-only
"""A real server and real sockets over an engine that speaks the tick protocol."""

import json
import queue
import socket
import threading
import time
import unittest
from types import SimpleNamespace

from serving import Dispatch, Handler, HTTPServer
from test_serving import fake

LIMIT = 800  # Two seconds of decoding at four tokens per tick.


class Engine:
    def __init__(self):
        self.stdin = SimpleNamespace(write=self.tick, flush=lambda: None)
        self.events = queue.SimpleQueue()
        self.live = {}
        self.freed = queue.SimpleQueue()

    def tick(self, line):
        command = json.loads(line)
        done = []
        for a in command["tick"]:
            self.live[a["tag"]] = a["req"], []
        for tag in command.get("cancel", ()):
            self.finish(tag, done)
        time.sleep(0.01)
        for tag, (req, ids) in list(self.live.items()):
            if req["prefill"]:
                req["prefill"] -= 1
                continue
            chunk = [7] * 4 if ids else [req["first"], 7, 7, 7]
            ids += chunk
            self.events.put({"lane": tag, "chunk": chunk})
            if len(ids) == req["max_tokens"]:
                self.finish(tag, done)
        self.events.put({"done": done, "kv_mapped_tokens": 0, "queued": 0})

    def finish(self, tag, done):
        _, ids = self.live.pop(tag)
        done.append({"tag": tag, "row": {"ids": ids, "cached": 0}})
        self.freed.put((time.monotonic(), len(ids)))


class TestDisconnect(unittest.TestCase):
    def setUp(self):
        r = fake()
        r.args.sessions = True
        r.info = {}
        r.child = self.engine = Engine()
        r.read = self.engine.events.get
        r.prepare = lambda q, **_: {
            "ids": [7, 8],
            "stream": True,
            "mtp": True,
            "screen": True,
            **{k: q[k] for k in ("max_tokens", "prefill", "first")},
        }
        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.server.runner = r
        self.server.slots = threading.BoundedSemaphore(4)
        self.server.dispatch = Dispatch(r)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.addCleanup(self.server.dispatch.close)
        self.addCleanup(setattr, Handler, "log_message", Handler.log_message)
        Handler.log_message = lambda *_: None

    def ask(self, **options):
        body = {"messages": [], "stream": True, "prefill": 0, "first": 7, **options}
        data = json.dumps({"max_tokens": LIMIT, **body}).encode()
        client = socket.create_connection(self.server.server_address)
        client.sendall(
            b"POST /v1/chat/completions HTTP/1.1\r\nContent-Length: %d\r\n\r\n" % len(data) + data
        )
        return client

    def hang_up(self, **options):
        client = self.ask(**options)
        time.sleep(0.3)
        client.close()
        closed = time.monotonic()
        at, count = self.engine.freed.get(timeout=10)
        self.assertLess(at - closed, 1)
        return count

    def test_decoding(self):
        self.assertIn(self.hang_up(), range(4, LIMIT))

    def test_silent_prefill(self):
        self.assertEqual(self.hang_up(prefill=150), 0)

    def test_buffered_tool_call(self):
        # The server withholds an unfinished call, so no write can fail.
        self.assertIn(self.hang_up(first=9, tools=[{}]), range(4, LIMIT))

    def test_neighbor_finishes(self):
        # A client that waits in silence longer than the poll is not a hang-up.
        with self.ask(max_tokens=200, prefill=100) as neighbor:
            self.hang_up()
            text = b"".join(iter(lambda: neighbor.recv(65536), b""))
        self.assertEqual(text.count(b'"content": "h"'), 200)
        self.assertIn(b'"finish_reason": "length"', text)
        self.assertTrue(text.endswith(b"data: [DONE]\n\n"))
        self.assertEqual(self.engine.freed.get(timeout=1)[1], 200)


if __name__ == "__main__":
    unittest.main()
