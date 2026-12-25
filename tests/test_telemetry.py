# SPDX-License-Identifier: AGPL-3.0-only
import json
import queue
import re
import threading
import unittest

from telemetry import Telemetry
from serving import Dispatch, Job, Handler, pieces, request_finish_reason
from test_protocol import Tokens


class TestTelemetry(unittest.TestCase):
    def test_completed_request_counters_and_cache(self):
        telemetry = Telemetry()
        job = Job({"ids": [1, 2, 3], "stream": True})
        telemetry.start(job)
        job.tokens.extend([4, 5])
        telemetry.progress(job)
        self.assertIn("vllm:generation_tokens_running 2", telemetry.render({}).decode())
        telemetry.finish(job, {"ids": [4, 5, 2], "cached": 2}, "stop")
        text = telemetry.render(
            {"kv_pool_tokens": 100, "kv_mapped_tokens": 42}
        ).decode()
        self.assertIn("vllm:prompt_tokens_total 3\n", text)
        self.assertIn("vllm:generation_tokens_total 3\n", text)
        self.assertIn("vllm:prompt_tokens_cached_total 2\n", text)
        self.assertIn("vllm:generation_tokens_running 0\n", text)
        self.assertIn("vllm:num_requests_running 0\n", text)
        self.assertIn('vllm:request_success_total{finished_reason="stop"} 1', text)
        self.assertIn("vllm:gpu_cache_usage_perc 0.420000\n", text)

    def test_live_tokens_and_admission_rejection(self):
        telemetry = Telemetry()
        job = Job({"ids": [1, 2], "max_tokens": 1, "stream": True})
        telemetry.start(job)
        telemetry.running(job)
        job.tokens.extend([3])
        telemetry.progress(job)
        text = telemetry.render({}).decode()
        self.assertIn("vllm:generation_tokens_total 1\n", text)
        self.assertIn("vllm:num_requests_running 1\n", text)
        telemetry.fail(job, admitted=False)
        text = telemetry.render({}).decode()
        self.assertIn("vllm:admission_rejections_total 1\n", text)
        self.assertIn("vllm:request_failure_total 0\n", text)
        self.assertIn("vllm:num_requests_waiting 0\n", text)
        self.assertIn('finished_reason="abort"} 0', text)
        telemetry.queue_update(3)
        self.assertIn("vllm:num_requests_waiting 3\n", telemetry.render({}).decode())

    def test_waiting_includes_http_and_atlas_queues(self):
        telemetry = Telemetry()
        jobs = [Job({"ids": [1], "stream": True}) for _ in range(10)]
        for job in jobs:
            telemetry.start(job)
        telemetry.queue_update(5)
        self.assertIn("vllm:num_requests_waiting 15\n", telemetry.render({}).decode())

        for job in jobs[:2]:
            telemetry.submitted(job)
        self.assertIn("vllm:num_requests_waiting 13\n", telemetry.render({}).decode())

        for job in jobs[:2]:
            telemetry.running(job)
        self.assertIn("vllm:num_requests_waiting 13\n", telemetry.render({}).decode())

    def test_scrape_state_snapshot_is_consistent(self):
        telemetry = Telemetry()
        job = Job({"ids": [1], "stream": True})
        telemetry.start(job)
        failures = []
        stop = threading.Event()

        def transition():
            try:
                while not stop.is_set():
                    telemetry.submitted(job)
                    telemetry.running(job)
                    telemetry.submitted(job)
            except Exception as exc:
                failures.append(exc)

        worker = threading.Thread(target=transition)
        worker.start()
        try:
            for _ in range(1000):
                text = telemetry.render({}).decode()
                running = int(re.search(r"num_requests_running (\d+)", text)[1])
                waiting = int(re.search(r"num_requests_waiting (\d+)", text)[1])
                if running and waiting:
                    failures.append(AssertionError("mixed scrape states"))
                    break
        finally:
            stop.set()
            worker.join()
        self.assertEqual(failures, [])

    def test_finish_reason(self):
        telemetry = Telemetry()
        job = Job({"ids": [1], "max_tokens": 2, "stream": True})
        telemetry.start(job)
        telemetry.finish(job, {"ids": [2], "cached": 0})
        self.assertIn('finished_reason="length"} 1', telemetry.render({}).decode())

    def test_tool_call_finish_reason_matches_streaming(self):
        tokenizer = Tokens()
        runner = type("Runner", (), {"tok": tokenizer})()
        job = Job({"ids": [1], "max_tokens": 100, "eos": 2}, request_tools=True)
        encode = lambda text: tokenizer.encode(text, False, False)
        complete = [9, *encode("read_file"), 32, *encode('{"path":"a"}')]
        malformed = [9, *encode("write_file"), 32, *encode('{"path":')]

        cases = (
            ([*complete, 2], "tool_calls"),
            ([*complete, *malformed, 2], "tool_calls"),
            ([*complete, *malformed], "length"),
            ([*malformed, 2], "stop"),
        )
        for ids, expected in cases:
            with self.subTest(ids=ids, expected=expected):
                events = queue.SimpleQueue()
                events.put(ids)
                streamed = list(pieces(tokenizer, 2, events, len(ids), tools=tokenizer))
                self.assertEqual(request_finish_reason(runner, job, {"ids": ids}), expected)
                self.assertEqual(streamed[-1][2], expected)

    def test_failed_and_disconnected_requests(self):
        telemetry = Telemetry()
        job = Job({"ids": [1], "stream": True})
        telemetry.start(job)
        telemetry.fail(job)
        text = telemetry.render({}).decode()
        self.assertIn("vllm:prompt_tokens_total 0\n", text)
        self.assertIn("vllm:generation_tokens_total 0\n", text)
        self.assertIn("vllm:request_failure_total 1\n", text)
        self.assertIn('vllm:request_success_total{finished_reason="error"} 1', text)
        self.assertIn('vllm:request_success_total{finished_reason="stop"} 0', text)

    def test_batch_totals_are_monotonic(self):
        telemetry = Telemetry()
        for prompt, output in (([1, 2], [3]), ([1], [2, 3])):
            job = Job({"ids": prompt, "stream": True})
            telemetry.start(job)
            telemetry.finish(job, {"ids": output, "cached": 0})
        text = telemetry.render({}).decode()
        self.assertIn("vllm:prompt_tokens_total 3\n", text)
        self.assertIn("vllm:generation_tokens_total 3\n", text)

    def test_http_metrics_endpoint(self):
        exited = [False]
        r = type(
            "Runner",
            (),
            {"child": type("Child", (), {"poll": lambda self: 1 if exited[0] else None})(), "info": {}},
        )()
        h = Handler.__new__(Handler)
        h.server = type("Server", (), {"runner": r})()
        h.path = "/metrics"
        h.send_response = lambda status: None
        h.send_header = lambda name, value: None
        h.end_headers = lambda: None
        h.wfile = __import__("io").BytesIO()
        h.server.dispatch = type("Dispatch", (), {"telemetry": Telemetry()})()
        h.do_GET()
        body = json.dumps({"health": "not prometheus"})
        self.assertNotIn(body, h.wfile.getvalue().decode())
        self.assertIn(b"vllm:prompt_tokens_total 0\n", h.wfile.getvalue())
        exited[0] = True
        h.wfile = __import__("io").BytesIO()
        h.do_GET()
        self.assertIn(b"vllm:prompt_tokens_total 0\n", h.wfile.getvalue())


if __name__ == "__main__":
    unittest.main()
