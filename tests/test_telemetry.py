# SPDX-License-Identifier: AGPL-3.0-only
import json
import unittest

from telemetry import Telemetry
from serving import Dispatch, Job, Handler


class TestTelemetry(unittest.TestCase):
    def test_completed_request_counters_and_cache(self):
        telemetry = Telemetry()
        job = Job({"ids": [1, 2, 3], "stream": True})
        telemetry.start(job)
        job.tokens.extend([4, 5])
        telemetry.progress(job)
        self.assertIn("vllm:generation_tokens_running 2", telemetry.render({}).decode())
        telemetry.finish(job, {"ids": [4, 5, 2], "cached": 2})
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
        r = type(
            "Runner",
            (),
            {"child": type("Child", (), {"poll": lambda self: None})(), "info": {}},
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


if __name__ == "__main__":
    unittest.main()
