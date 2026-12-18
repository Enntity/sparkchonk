# SPDX-License-Identifier: AGPL-3.0-only
"""Run a fresh local server and check a real response before reporting success."""

import json
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
url = f"http://127.0.0.1:{port}"
exe = str(Path(__file__).resolve().parents[1] / "start.sh")
proc = subprocess.Popen([exe, "serve", "--port", str(port), *sys.argv[1:]])


def request(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url + path, data, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as resp:
        return json.load(resp)


try:
    for attempt in range(240):
        if proc.poll() is not None:
            raise RuntimeError("server exited during startup")
        try:
            print(request("/health"), flush=True)
            break
        except urllib.error.URLError:
            time.sleep(1)
    else:
        raise RuntimeError("startup timeout")
    model = request("/v1/models")["data"][0]["id"]
    prompt = [{"role": "user", "content": "What is the capital of Italy? Answer in one word."}]
    body = {"model": model, "messages": prompt, "temperature": 0, "max_tokens": 256}
    for i in range(2):
        r = request("/v1/chat/completions", body)
        text = r["choices"][0]["message"]["content"]
        print(
            json.dumps({"answer": text[:80], "usage": r["usage"], "timings": r["timings"]}),
            flush=True,
        )
        if (
            "--cache" in sys.argv
            and i == 1
            and r["timings"]["cached"] != r["usage"]["prompt_tokens"] - 1
        ):
            raise ValueError("Expected a prefix hit on replay")
        if "rome" not in text.lower() or "[THINK]" in text:
            raise ValueError("Unexpected response")
    try:
        request("/v1/chat/completions", dict(body, max_tokens=10000000))
    except urllib.error.HTTPError as e:
        if e.code != 400:
            raise
        print(json.dumps({"over_limit_status": e.code}), flush=True)
    else:
        raise ValueError("over-limit request accepted")
finally:
    proc.terminate()
    proc.wait(timeout=20)
