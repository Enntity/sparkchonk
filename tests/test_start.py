# SPDX-License-Identifier: AGPL-3.0-only
"""The launcher only starts an engine that was built for this checkout."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class StartTests(unittest.TestCase):
    """Run the real start.sh. Python and Cargo are stubs that print their arguments."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        shutil.copy(ROOT / "start.sh", self.home)
        shutil.copytree(ROOT / "install", self.home / "install")
        built = "target/release/examples/nemochonk"
        for name in (
            "cuda/bin/python3",
            "cuda/bin/cargo",
            ".work/.venv/bin/python",
            f"first/{built}",
            f"second/{built}",
        ):
            stub = self.home / name
            stub.parent.mkdir(parents=True, exist_ok=True)
            stub.write_text('#!/bin/sh\necho "ran $*"\n')
            stub.chmod(0o755)

    def start(self, action, engine):
        return subprocess.run(
            ["bash", str(self.home / "start.sh"), action, "hello"],
            env={
                "PATH": "/usr/bin:/bin",
                "HOME": str(self.home),
                "CUDA_HOME": str(self.home / "cuda"),
                "ATLAS_SOURCE": str(self.home / engine),
            },
            capture_output=True,
            text=True,
        )

    def assert_refused(self, action, engine):
        run = self.start(action, engine)
        self.assertNotEqual(run.returncode, 0, action)
        self.assertNotIn("--binary", run.stdout, action)
        self.assertIn("./start.sh build", run.stderr, action)

    def test_engine_from_an_older_release_is_refused(self):
        self.assertEqual(self.start("build", "first").returncode, 0)
        self.assertIn("run.py --binary", self.start("serve", "first").stdout)
        pin = self.home / "install/atlas-source.json"
        pin.write_text(pin.read_text().replace('"version": "', '"version": "9'))
        for action in ("serve", "ask", "bench", "batch-images"):
            self.assert_refused(action, "first")

    def test_building_one_engine_does_not_approve_another(self):
        self.assertEqual(self.start("build", "second").returncode, 0)
        self.assert_refused("serve", "first")
        self.assertNotIn("engine.py", self.start("up", "second").stdout)
        installer = self.home / "cuda/bin/python3"
        installer.write_text('#!/bin/sh\ncase $1 in *engine.py) exit 3 ;; esac\necho "ran $*"\n')
        run = self.start("up", "first")
        self.assertEqual((run.returncode, run.stdout), (3, ""))


if __name__ == "__main__":
    unittest.main()
