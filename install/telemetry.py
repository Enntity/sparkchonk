# SPDX-License-Identifier: AGPL-3.0-only
"""Thread-safe request accounting and Prometheus-compatible usage metrics."""

import threading


class Telemetry:
    """Track token usage at the dispatcher, independently of HTTP disconnects."""

    def __init__(self):
        self._lock = threading.Lock()
        self._jobs = {}
        self._prompt_tokens = 0
        self._generation_tokens = 0
        self._cached_tokens = 0
        self._requests = 0
        self._failed_requests = 0

    def start(self, job):
        with self._lock:
            self._jobs[id(job)] = {
                "prompt": len(job.body.get("ids", ())),
                "generated": 0,
                "state": "queued",
            }

    def running(self, job):
        with self._lock:
            record = self._jobs.get(id(job))
            if record is not None:
                record["state"] = "running"

    def progress(self, job):
        with self._lock:
            record = self._jobs.get(id(job))
            if record is not None:
                record["state"] = "running"
                record["generated"] = len(job.tokens)

    def finish(self, job, result):
        with self._lock:
            record = self._jobs.pop(id(job), None)
            if record is None:
                return
            generated = len(result["ids"])
            cached = result.get("cached", 0)
            if type(cached) is not int or cached < 0:
                cached = 0
            self._prompt_tokens += record["prompt"]
            self._generation_tokens += generated
            self._cached_tokens += min(cached, record["prompt"])
            self._requests += 1

    def fail(self, job):
        with self._lock:
            if self._jobs.pop(id(job), None) is not None:
                self._failed_requests += 1

    def render(self, info):
        """Render counters sparkDash's vLLM probe can consume."""
        with self._lock:
            records = list(self._jobs.values())
            running = sum(record["state"] == "running" for record in records)
            waiting = sum(record["state"] == "queued" for record in records)
            generated = sum(record["generated"] for record in records)
            cached = self._cached_tokens
            requests = self._requests
            failed = self._failed_requests
            prompt = self._prompt_tokens

        pool = info.get("kv_pool_tokens")
        mapped = info.get("kv_mapped_tokens")
        usage = None
        if (
            type(pool) in (int, float)
            and type(mapped) in (int, float)
            and pool > 0
        ):
            usage = min(1, max(0, mapped / pool))

        lines = [
            "# HELP vllm:prompt_tokens_total Total prompt tokens in completed requests.",
            "# TYPE vllm:prompt_tokens_total counter",
            f"vllm:prompt_tokens_total {prompt}",
            "# HELP vllm:generation_tokens_total Total generated tokens in completed requests.",
            "# TYPE vllm:generation_tokens_total counter",
            f"vllm:generation_tokens_total {self._generation_tokens}",
            "# HELP vllm:generation_tokens_running Generated tokens currently in flight.",
            "# TYPE vllm:generation_tokens_running gauge",
            f"vllm:generation_tokens_running {generated}",
            "# HELP vllm:prompt_tokens_cached_total Prompt tokens served from the prefix cache.",
            "# TYPE vllm:prompt_tokens_cached_total counter",
            f"vllm:prompt_tokens_cached_total {cached}",
            "# HELP vllm:num_requests_running Requests currently being processed.",
            "# TYPE vllm:num_requests_running gauge",
            f"vllm:num_requests_running {running}",
            "# HELP vllm:num_requests_waiting Requests waiting for a decode lane.",
            "# TYPE vllm:num_requests_waiting gauge",
            f"vllm:num_requests_waiting {waiting}",
            "# HELP vllm:request_success_total Completed inference requests by finish reason (engine failures use error).",
            "# TYPE vllm:request_success_total counter",
            f'vllm:request_success_total{{finished_reason="stop"}} {requests}',
            f'vllm:request_success_total{{finished_reason="error"}} {failed}',
            "# HELP vllm:request_failure_total Failed inference requests.",
            "# TYPE vllm:request_failure_total counter",
            f"vllm:request_failure_total {failed}",
        ]
        # The running counters above intentionally include only this process's jobs.
        # Completed totals are process-lifetime counters and reset on restart.
        if usage is not None:
            lines.extend(
                [
                    "# HELP vllm:gpu_cache_usage_perc Fraction of the KV pool currently mapped.",
                    "# TYPE vllm:gpu_cache_usage_perc gauge",
                    f"vllm:gpu_cache_usage_perc {usage:.6f}",
                ]
            )
        return ("\n".join(lines) + "\n").encode("utf-8")
