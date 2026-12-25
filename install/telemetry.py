# SPDX-License-Identifier: AGPL-3.0-only
"""Thread-safe request accounting and Prometheus-compatible usage metrics."""

import threading


class Telemetry:
    """Track processed work independently of HTTP clients and disconnects."""

    def __init__(self):
        self._lock = threading.Lock()
        self._jobs = {}
        self._prompt_tokens = 0
        self._generation_tokens = 0
        self._cached_tokens = 0
        self._finished = {"stop": 0, "length": 0, "tool_calls": 0}
        self._failed = 0
        self._atlas_queued = 0
        self._kv_mapped = None
        self._admission_rejections = 0

    def start(self, job):
        with self._lock:
            self._jobs[id(job)] = {
                "prompt": len(job.body.get("ids", ())),
                "generated": 0,
                "state": "queued",
            }

    def submitted(self, job):
        """Mark a job dequeued from HTTP and submitted to the Atlas owner."""
        with self._lock:
            record = self._jobs.get(id(job))
            if record is not None:
                record["state"] = "submitted"

    def running(self, job):
        with self._lock:
            record = self._jobs.get(id(job))
            if record is not None:
                record["state"] = "running"

    def progress(self, job):
        """Count processed output as it arrives, not only at request completion."""
        with self._lock:
            record = self._jobs.get(id(job))
            if record is not None:
                generated = len(job.tokens)
                self._generation_tokens += generated - record["generated"]
                record["generated"] = generated
                record["state"] = "running"

    def queue_update(self, queued, kv_mapped=None):
        with self._lock:
            self._atlas_queued = max(0, queued)
            self._kv_mapped = kv_mapped

    def finish(self, job, result, finish_reason=None):
        with self._lock:
            record = self._jobs.pop(id(job), None)
            if record is None:
                return
            generated = len(result["ids"])
            self._generation_tokens += max(0, generated - record["generated"])
            record["generated"] = generated
            cached = result.get("cached", 0)
            if type(cached) is not int or cached < 0:
                cached = 0
            self._prompt_tokens += record["prompt"]
            self._cached_tokens += min(cached, record["prompt"])
            if finish_reason is None:
                eos = job.body.get("eos")
                finish_reason = (
                    "length"
                    if eos is None or not result["ids"] or result["ids"][-1] != eos
                    else "stop"
                )
            self._finished[finish_reason] += 1

    def fail(self, job, admitted=True):
        with self._lock:
            record = self._jobs.pop(id(job), None)
            if admitted and record is not None:
                self._failed += 1
            elif not admitted:
                self._admission_rejections += 1

    def render(self, info):
        """Render one consistent snapshot in sparkDash's vLLM metric format."""
        with self._lock:
            records = [dict(record) for record in self._jobs.values()]
            active = [record for record in records if record["state"] == "running"]
            generated = sum(record["generated"] for record in active)
            prompt = self._prompt_tokens
            generation = self._generation_tokens
            cached = self._cached_tokens
            failed = self._failed
            atlas_queued = self._atlas_queued
            failures = failed
            admission_rejections = self._admission_rejections
            kv_mapped = self._kv_mapped
            finished = dict(self._finished)
        info = dict(info)
        if kv_mapped is not None:
            info["kv_mapped_tokens"] = kv_mapped

        # Atlas can include work outside this process. Locally submitted jobs
        # may be prefilling before their first chunk, while jobs still in the
        # HTTP queue cannot yet appear in Atlas's count.
        submitted_waiting = sum(
            record["state"] == "submitted" for record in records
        )
        http_waiting = sum(record["state"] == "queued" for record in records)
        waiting = max(atlas_queued, submitted_waiting) + http_waiting
        running = len(active)
        pool = info.get("kv_pool_tokens")
        mapped = info.get("kv_mapped_tokens")
        usage = None
        if type(pool) in (int, float) and type(mapped) in (int, float) and pool > 0:
            usage = min(1, max(0, mapped / pool))

        lines = [
            "# HELP vllm:prompt_tokens_total Prompt tokens admitted to completed requests.",
            "# TYPE vllm:prompt_tokens_total counter",
            f"vllm:prompt_tokens_total {prompt}",
            "# HELP vllm:generation_tokens_total Tokens processed by inference.",
            "# TYPE vllm:generation_tokens_total counter",
            f"vllm:generation_tokens_total {generation}",
            "# HELP vllm:generation_tokens_running Generated tokens currently in flight.",
            "# TYPE vllm:generation_tokens_running gauge",
            f"vllm:generation_tokens_running {generated}",
            "# HELP vllm:prompt_tokens_cached_total Prompt tokens served from the prefix cache.",
            "# TYPE vllm:prompt_tokens_cached_total counter",
            f"vllm:prompt_tokens_cached_total {cached}",
            "# HELP vllm:num_requests_running Requests actively processed by Atlas.",
            "# TYPE vllm:num_requests_running gauge",
            f"vllm:num_requests_running {running}",
            "# HELP vllm:num_requests_waiting Requests queued by HTTP or Atlas.",
            "# TYPE vllm:num_requests_waiting gauge",
            f"vllm:num_requests_waiting {waiting}",
        ]
        lines.append("# TYPE vllm:request_success_total counter")
        for reason in ("stop", "length", "tool_calls", "error", "abort"):
            value = failed if reason == "error" else finished.get(reason, 0)
            lines.append(f'vllm:request_success_total{{finished_reason="{reason}"}} {value}')
        lines.extend(
            [
                "# HELP vllm:request_failure_total Failed inference requests.",
                "# TYPE vllm:request_failure_total counter",
                f"vllm:request_failure_total {failures}",
                "# HELP vllm:admission_rejections_total Requests rejected before entering a queue.",
                "# TYPE vllm:admission_rejections_total counter",
                f"vllm:admission_rejections_total {admission_rejections}",
            ]
        )
        if usage is not None:
            lines.extend(
                [
                    "# TYPE vllm:gpu_cache_usage_perc gauge",
                    f"vllm:gpu_cache_usage_perc {usage:.6f}",
                ]
            )
        return ("\n".join(lines) + "\n").encode("utf-8")
