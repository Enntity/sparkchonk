# SPDX-License-Identifier: AGPL-3.0-only
import json
import threading
import unittest
import urllib.request
from types import SimpleNamespace

from serving import Dispatch, Handler, HTTPServer, Job


class Runner:
    """Plays Atlas: two streamed pieces, then a final row, each released by the test."""

    model = "m"

    def __init__(self, sessions, fail=False):
        self.args = SimpleNamespace(sessions=sessions, lanes=1)
        self.info = {"kv_pool_tokens": 100, "kv_mapped_tokens": 25, "queued": 0}
        self.child = SimpleNamespace(stdin=self, poll=lambda: None)
        self.fail = fail
        self.step = 0
        self.gate = threading.Semaphore(0)
        self.waiting = threading.Semaphore(0)

    def write(self, line):
        self.request = json.loads(line)

    def flush(self):
        pass

    def read(self):
        self.step += 1
        if self.step == 1:
            return {"lane": 1 if self.args.sessions else 0, "chunk": [5, 6, 7]}
        self.waiting.release()
        self.gate.acquire()
        if self.fail:
            raise RuntimeError("Atlas died")
        row = {"ids": [5, 6, 7], "prompt": 1000, "cached": 600, "ttft_s": 0.5}
        if self.args.sessions:
            done = [{"tag": 1, "row": row}]
            return {"done": done, "kv_mapped_tokens": 50, "queued": 0}
        return row


class MetricsTest(unittest.TestCase):
    def scrape(self, server):
        url = f"http://127.0.0.1:{server.server_address[1]}/metrics"
        with urllib.request.urlopen(url, timeout=5) as r:
            text = r.read().decode()
        rows = [x.split() for x in text.splitlines() if not x.startswith("#")]
        return {name.removeprefix("vllm:"): float(value) for name, value in rows}

    def run_job(self, sessions, fail=False, gone=False):
        r = Runner(sessions, fail)
        dispatch = Dispatch(r)
        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            server.RequestHandlerClass.log_message = lambda *_: None
            server.runner, server.dispatch = r, dispatch
            threading.Thread(target=server.serve_forever, daemon=True).start()
            job = Job({"ids": [1], "stream": True, "mtp": True, "screen": True})
            dispatch.jobs.put(job)
            self.assertTrue(r.waiting.acquire(timeout=5))
            during = self.scrape(server)
            job.gone = gone
            r.gate.release()
            dispatch.close()
            after = self.scrape(server)
            server.shutdown()
        return during, after

    def test_counts_live_and_final(self):
        for sessions in (True, False):
            with self.subTest(sessions=sessions):
                during, after = self.run_job(sessions)
                self.assertEqual(during["num_requests_running"], 1)
                self.assertEqual(during["generation_tokens_total"], 3)
                self.assertEqual(during["prompt_tokens_total"], 0)
                self.assertEqual(after["num_requests_running"], 0)
                self.assertEqual(after["generation_tokens_total"], 3)
                self.assertEqual(after["request_success_total"], 1)
                self.assertEqual(after["prompt_tokens_total"], 1000)
                self.assertEqual(after["prefix_cache_hits_total"], 600)
                self.assertEqual(after["request_prefill_kv_computed_tokens_sum"], 400)
                self.assertEqual(after["request_prefill_time_seconds_sum"], 0.5)
                self.assertEqual(after["kv_cache_usage_perc"], 0.5 if sessions else 0.25)

    def test_disconnect_is_not_a_success(self):
        _, after = self.run_job(True, gone=True)
        self.assertEqual(after["num_requests_running"], 0)
        self.assertEqual(after["request_success_total"], 0)
        self.assertEqual(after["generation_tokens_total"], 3)

    def test_failure_clears_running(self):
        for sessions in (True, False):
            with self.subTest(sessions=sessions):
                _, after = self.run_job(sessions, fail=True)
                self.assertEqual(after["num_requests_running"], 0)

    def test_non_streaming_pop_ids_before_finish_does_not_lose_tokens(self):
        for sessions in (True, False):
            with self.subTest(sessions=sessions):
                row = {"ids": [5, 6, 7], "prompt": 1000, "cached": 600, "ttft_s": 0.5}
                r = Runner(sessions)
                r.read = lambda row=row, s=sessions: (
                    {"done": [{"tag": 1, "row": row}], "kv_mapped_tokens": 50, "queued": 0}
                    if s
                    else row
                )
                dispatch = Dispatch(r)
                try:
                    job = Job({"ids": [1], "stream": False, "mtp": True, "screen": True})
                    dispatch.jobs.put(job)
                    got = job.events.get(timeout=5)
                    got.pop("ids")
                finally:
                    dispatch.close()
                self.assertEqual(dispatch.metrics.generated, 3)
                self.assertEqual(dispatch.metrics.requests, 1)
                self.assertEqual(dispatch.metrics.running, 0)


if __name__ == "__main__":
    unittest.main()
