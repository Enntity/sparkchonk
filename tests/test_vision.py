# SPDX-License-Identifier: AGPL-3.0-only
import base64
import hashlib
import io
import os
import struct
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import sessions
from PIL import Image
from run import Runner, arguments
from serving import encode_wire
from vision import ImageEncoderCache, MAX_IMAGES, pack, pack_b64, validate


def image_part(color="black", kind="png"):
    out = io.BytesIO()
    Image.new("RGB", (53, 59), color).save(out, kind)
    url = f"data:image/{kind};base64," + base64.b64encode(out.getvalue()).decode()
    return {"type": "image_url", "image_url": {"url": url}}


class TestImages(unittest.TestCase):
    def test_inputs(self):
        cases = [image_part(kind=k) for k in ["png", "jpeg", "webp"]]
        self.assertEqual(validate([{"role": "user", "content": cases}]), 3)
        self.assertEqual(validate([{"role": "user", "content": cases * 2}]), 6)
        self.assertEqual(validate([{"role": "user", "content": "Hello"}]), 0)
        # Up to MAX_IMAGES across multiple turns succeeds; MAX_IMAGES + 1 fails.
        many = [{"role": "user", "content": [image_part(color=(i, 0, 0))]} for i in range(MAX_IMAGES)]
        self.assertEqual(validate(many), MAX_IMAGES)
        # Re-validating the same history hits the validation cache and preserves exact count.
        self.assertEqual(validate(many), MAX_IMAGES)
        with self.assertRaises(ValueError):
            validate([*many, {"role": "user", "content": [image_part(color="white")]}])
        for role, chunks, enabled in [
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

        b64 = pack_b64(x)
        raw_bytes = base64.b64decode(b64["patches_b64"])
        self.assertEqual(raw_bytes, bytes.fromhex(patches["patches"]))
        expected_hash = hashlib.sha256(struct.pack("<QQ", 2, 4) + raw_bytes).hexdigest()
        self.assertEqual(b64["hash"], expected_hash)
        with self.assertRaises((TypeError, ValueError)):
            pack(x[:, :, :55])

    def test_encoder_cache_and_wire_elision(self):
        calls = []

        def fake_inner(chunk):
            calls.append(chunk.get_url())
            arr = np.zeros((3, 28, 28), dtype=np.float32)
            arr[0, 0, 0] = len(calls)
            return SimpleNamespace(tokens=[10, 13], image=arr)

        cache = ImageEncoderCache(fake_inner, max_entries=2)
        c1 = SimpleNamespace(get_url=lambda: "data:image/png;base64,AAA=")
        c2 = SimpleNamespace(get_url=lambda: "data:image/png;base64,BBB=")

        with cache.capture() as cap1:
            e1 = cache(c1)
            e1_again = cache(c1)
        self.assertEqual(len(calls), 1)
        self.assertEqual(e1.tokens, [10, 13])
        self.assertEqual(e1_again.tokens, [10, 13])
        self.assertEqual(len(cap1), 2)
        self.assertEqual(cap1[0]["hash"], cap1[1]["hash"])

        with cache.capture() as cap2:
            cache(c1)
            cache(c2)
        self.assertEqual(len(calls), 2)
        h1, h2 = cap2[0]["hash"], cap2[1]["hash"]
        self.assertNotEqual(h1, h2)

        # Wire elision strips patches_b64 for resident hashes without mutating cache dicts.
        body = {"ids": [1, 10, 13, 10, 13], "images": list(cap2)}
        wire = encode_wire(body, resident_hashes={h1})
        self.assertEqual(wire["images"][0], {"rows": 2, "cols": 2, "hash": h1})
        self.assertIn("patches_b64", wire["images"][1])
        self.assertIn("patches_b64", cap2[0])

        # Runner sync/reset tracks Rust feature-cache deltas cleanly.
        r = Runner.__new__(Runner)
        r._rust_vision_hashes = set()
        ev = {"done": [], "vision_cached": [h1, h2]}
        r.sync_vision_cache(ev)
        self.assertEqual(r._rust_vision_hashes, {h1, h2})
        self.assertNotIn("vision_cached", ev)
        r.sync_vision_cache({"vision_evicted": [h1]})
        self.assertEqual(r._rust_vision_hashes, {h2})
        r.reset_vision_cache()
        self.assertEqual(r._rust_vision_hashes, set())

    def test_vision_session_eligibility_and_scope(self):
        self.assertTrue(
            sessions.eligible({"images": [{"rows": 2, "cols": 2}], "mtp": True, "screen": True})
        )
        self.assertTrue(
            sessions.eligible(
                {"images": [{"rows": 2, "cols": 2}], "mtp": False, "screen": False, "sample": [0.7, 0.0]}
            )
        )
        r = Runner.__new__(Runner)
        r.eos = 2
        r.args = SimpleNamespace(
            effort="low", context=32768, mtp=True, screen=True, cache=False, sessions=True, vision=True
        )
        arr = np.zeros((3, 28, 28), dtype=np.float32)
        r.tok = SimpleNamespace(
            instruct_tokenizer=SimpleNamespace(tokenizer=SimpleNamespace()),
            encode_chat_completion=lambda req: SimpleNamespace(tokens=[1, 10, 13, 4], images=[arr]),
        )
        body = r.prepare(
            {
                "messages": [{"role": "user", "content": [image_part(), {"type": "text", "text": "Look"}]}],
                "session_id": "omp-vision",
                "max_tokens": 16,
            }
        )
        self.assertEqual(body["scope"], "omp-vision")
        self.assertEqual(len(body["images"]), 1)
        self.assertIn("hash", body["images"][0])
        self.assertIn("patches_b64", body["images"][0])

        body_pck = r.prepare(
            {
                "messages": [{"role": "user", "content": [image_part()]}],
                "prompt_cache_key": "omp-pck",
                "max_tokens": 16,
            }
        )
        self.assertEqual(body_pck["scope"], "omp-pck")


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
