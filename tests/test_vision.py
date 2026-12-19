# SPDX-License-Identifier: AGPL-3.0-only
import base64
import io
import os
import sys
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
from run import arguments
from vision import pack, validate


def image_part(color="black", kind="png"):
    out = io.BytesIO()
    Image.new("RGB", (53, 59), color).save(out, kind)
    url = f"data:image/{kind};base64," + base64.b64encode(out.getvalue()).decode()
    return {"type": "image_url", "image_url": {"url": url}}


class TestImages(unittest.TestCase):
    def test_inputs(self):
        cases = [image_part(kind=k) for k in ["png", "jpeg", "webp"]]
        self.assertEqual(validate([{"role": "user", "content": cases}]), 3)
        self.assertEqual(validate([{"role": "user", "content": "Hello"}]), 0)
        for role, chunks, enabled in [
            ("user", cases * 2, True),
            ("user", cases, False),
            ("system", cases, True),
            ("assistant", cases, True),
            ("user", [{"type": "audio_url"}], True),
        ]:
            with self.assertRaises((TypeError, ValueError)):
                validate([{"role": role, "content": chunks}], enabled)

    def test_never_fetch(self):
        for url in [
            "file:///etc/passwd",
            "http://localhost/test.png",
            "https://example.net/",
            "data:image/png;base64,AA==",
            "data:image/jpeg;base64,#",
            image_part()["image_url"]["url"].replace("png", "webp"),
        ]:
            with self.assertRaises((TypeError, ValueError)):
                validate(
                    [
                        {
                            "role": "user",
                            "content": [{"type": "image_url", "image_url": {"url": url}}],
                        }
                    ]
                )

    def test_patch_layout(self):
        x = np.zeros((3, 28, 56), dtype=np.float32)
        x[0, 0, :2] = [1 + 1 / 256, 1 + 3 / 256]
        x[2, 14, 14] = -2
        patches = pack(x)
        self.assertEqual((patches["rows"], patches["cols"]), (2, 4))
        raw = np.frombuffer(bytes.fromhex(patches["patches"]), "<u2").reshape(2, 4, 3, 14, 14)
        self.assertEqual(raw[1, 1, 2, 0, 0], 0xC000)
        self.assertEqual(raw[0, 0, 0, 0, :2].tolist(), [0x3F80, 0x3F82])
        with self.assertRaises((TypeError, ValueError)):
            pack(x[:, :, :55])


class TestLaunch(unittest.TestCase):
    def args(self, *flags):
        with (
            patch.dict(os.environ, {"MODE": "spark", "PROFILE": "1x32k"}),
            patch.object(sys, "argv", ["run", "--binary", "bin", "--weights", "weights", *flags]),
        ):
            return arguments()

    def test_modes(self):
        fast = self.args()
        self.assertEqual(
            (fast.engine_mode, fast.screen, fast.mtp, fast.prefill), ("flash", True, True, 32768)
        )
        strict = self.args("--mode", "strict")
        self.assertEqual(
            (strict.engine_mode, strict.screen, strict.mtp, strict.prefill),
            ("fidelity", True, True, 32768),
        )
        strict_raw = self.args("--mode", "strict", "--no-screen", "--no-mtp", "--prefill", "8")
        self.assertEqual(
            (strict_raw.engine_mode, strict_raw.screen, strict_raw.mtp, strict_raw.prefill),
            ("fidelity", False, False, 8),
        )
        self.assertEqual(self.args("--mode", "strict", "--profile", "4x64k").lanes, 4)
        self.assertEqual(self.args("--profile", "4x64k").lanes, 4)
        self.assertFalse(self.args("--cache").mtp)
        self.assertFalse(self.args("--no-vision").vision)
        for bad in [
            ("--mode", "strict", "--no-mtp", "--profile", "4x64k"),
            ("--mode", "strict", "--no-screen", "--profile", "4x64k"),
            ("--profile", "4x64k", "--cache"),
        ]:
            with patch("sys.stderr", io.StringIO()), self.assertRaises(SystemExit):
                self.args(*bad)
