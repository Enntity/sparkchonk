# SPDX-License-Identifier: AGPL-3.0-only
"""Single-user Linux process control. Only signal a process group we started."""

import fcntl
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

WORK = Path(os.environ["SPARKCHONK_HOME"])
STATE = WORK / "service.json"
LOG = WORK / "service.log"


def birth(pid):
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[-1].split()[19]
    except (FileNotFoundError, ProcessLookupError):
        return None


def alive(state):
    pid = state["pid"]
    try:
        return (
            bool(state["birth"])
            and birth(pid) == state["birth"]
            and os.getpgid(pid) == pid
        )
    except ProcessLookupError:
        return False


def health(state):
    with urllib.request.urlopen(
        f"http://127.0.0.1:{state['port']}/health", timeout=3
    ) as r:
        info = json.load(r)
        if not info["ready"] or info["instance"] != str(state["pid"]):
            raise ValueError("Another process owns this address")
        return info


def stop(state):
    if alive(state):
        # Stop the HTTP owner first. Its EOF lets Atlas flush idle sessions.
        os.kill(state["pid"], signal.SIGTERM)
        for _ in range(3050 if state.get("spill") else 200):
            if not alive(state):
                break
            time.sleep(0.1)
        else:
            raise SystemExit("Server did not exit. Inspect ./start.sh logs")
    STATE.unlink(missing_ok=True)


def main(action, command):
    state = json.loads(STATE.read_text()) if STATE.exists() else None
    running = state and alive(state)
    if action == "stop":
        if state:
            stop(state)
        print("SparkChonk stopped")
    elif action == "status":
        print(json.dumps(health(state)) if running else "SparkChonk stopped")
    elif running:
        raise SystemExit("SparkChonk already running. Stop it before changing modes.")
    else:
        port = int(os.environ["PORT"])
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("127.0.0.1", port))
        with LOG.open("ab") as log:
            child = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                start_new_session=True,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        state = {
            "spill": bool(
                os.environ.get("PREFIX_CACHE_DIR")
                or any(opt.startswith("--prefix-cache-dir") for opt in command)
            ),
            "pid": child.pid,
            "birth": birth(child.pid),
            "port": port,
        }
        try:
            STATE.write_text(json.dumps(state))
            for _ in range(900):
                if child.poll() is not None:
                    raise SystemExit("Startup failed. Inspect ./start.sh logs")
                try:
                    info = health(state)
                except OSError:
                    time.sleep(1)
                    continue
                payload = json.dumps(
                    {
                        "messages": [{"role": "user", "content": "Reply OK."}],
                        "max_tokens": 48,
                    }
                ).encode()
                url = f"http://127.0.0.1:{port}/v1/chat/completions"
                with urllib.request.urlopen(url, data=payload, timeout=120) as r:
                    if not json.load(r)["usage"]["completion_tokens"]:
                        raise ValueError("No generated tokens")
                print(
                    f"SparkChonk ready at http://127.0.0.1:{port}/v1 ({info['mode']})"
                )
                return
            raise SystemExit("Startup timed out. Inspect ./start.sh logs")
        except BaseException:
            if child.poll() is None and alive(state):
                os.killpg(child.pid, signal.SIGTERM)
                child.wait(timeout=20)
            STATE.unlink(missing_ok=True)
            raise


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    with (WORK / "service.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        main(sys.argv[1], sys.argv[2:])
