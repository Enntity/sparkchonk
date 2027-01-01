# SPDX-License-Identifier: AGPL-3.0-only
"""Token counters under vLLM's Prometheus names, which sparkDash and vLLM dashboards read.

Only the dispatch owner thread writes; HTTP threads read single attributes.
"""


class Metrics:
    def __init__(self):
        self.running = 0
        self.requests = 0
        self.prompt = 0
        self.cached = 0
        self.generated = 0
        self.first_tokens = 0
        self.ttft = 0.0

    def admit(self):
        self.running += 1

    def chunk(self, piece):
        self.generated += len(piece)

    def finish(self, job, row):
        self.running -= 1
        self.requests += not job.gone
        # Tokens of a request that was not streamed arrive only with its final row.
        self.generated += max(0, len(row.get("ids") or ()) - len(job.tokens))
        self.prompt += row.get("prompt") or 0
        self.cached += row.get("cached") or 0
        if row.get("ttft_s"):
            self.first_tokens += 1
            self.ttft += row["ttft_s"]

    def fail(self, count):
        self.running -= count

    def render(self, info, waiting):
        queued = info.get("queued") or 0
        pool = info.get("kv_pool_tokens") or 0
        series = [
            ("num_requests_running", "gauge", max(0, self.running - queued)),
            ("num_requests_waiting", "gauge", waiting + queued),
            ("prompt_tokens_total", "counter", self.prompt),
            ("prefix_cache_queries_total", "counter", self.prompt),
            ("prefix_cache_hits_total", "counter", self.cached),
            ("generation_tokens_total", "counter", self.generated),
            ("request_success_total", "counter", self.requests),
        ]
        if pool:
            used = (info.get("kv_mapped_tokens") or 0) / pool
            series.append(("kv_cache_usage_perc", "gauge", round(used, 6)))
        lines = []
        for name, kind, value in series:
            lines += [f"# TYPE vllm:{name} {kind}", f"vllm:{name} {value}"]
        # Prefill time is the engine's time to first token, from admission.
        for name, total in (
            ("time_to_first_token_seconds", round(self.ttft, 6)),
            ("request_prefill_time_seconds", round(self.ttft, 6)),
            ("request_prefill_kv_computed_tokens", max(0, self.prompt - self.cached)),
        ):
            lines += [
                f"# TYPE vllm:{name} summary",
                f"vllm:{name}_sum {total}",
                f"vllm:{name}_count {self.first_tokens}",
            ]
        return "\n".join(lines) + "\n"
