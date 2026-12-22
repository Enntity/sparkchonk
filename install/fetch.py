# SPDX-License-Identifier: AGPL-3.0-only
"""Download each immutable object once. Recheck content before trusting a cache."""

import argparse
import hashlib
import subprocess
from pathlib import Path

MODEL = "mistralai/NemoChonk-Nano-95B-A7B-Preview"
REV = "734979ee6f2e51b194a223139ce58b00f7a6dde2"
DIGESTS = {
    "params.json": "78f3dd24695a9b8bd2a19b6613fedd5a44ce8b7a",
    "LICENSE.md": "a0e01412ef0def8fae1dc2772b80685783f19c87",
    "tekken.json": "27aeaa4a09f008272de4fb4636d39e11822ac0fe6b6c7431344a191d8f1bb70c",
    "consolidated.safetensors.index.json": "d87754a3392d0d271fc619a5ebff6e9aa4e75761",
    "consolidated-00001-of-00004.safetensors": "f7a6ffbcbe96242076b318ede8d13e9e38564722a32408d8518a8120ba25ba3e",
    "consolidated-00002-of-00004.safetensors": "6b7d762f3d42c0814af95b8072eeb80cf6fdf84bce5a11872cc76d8d7b5f156e",
    "consolidated-00003-of-00004.safetensors": "c223213ae9037270e62d21d140c9df7dea0811c7f7cd5586b2cb1eeb59e3e1c5",
    "consolidated-00004-of-00004.safetensors": "259048d286b6ba23b26c9664336be73976a7d9f296ac975420152c9a26b5bf54",
}

DRAFTER_MODEL = "TensorFold/NemoChonk-Nano-95B-A7B-DFlash2"
DRAFTER_REV = "58774b4a72a121a0ed1dfdb33de1504649b11a3f"
DRAFTER_DIGESTS = {
    "LICENSE.md": "6fe2ba6703c7530629e338d7e6cbb5e31a3bce8140872798fd75f21f2f70d38b",
    "config.json": "2e7da728c699d63ec70df78eb96647f78b66127209450f143bbd6351e3669045",
    "model.safetensors": "7c0a4ac72bc969c3dcef2f78ad68e23997580f71423c361c5f7cb50af8c071e1",
}


def verify(path, digest):
    with path.open("rb") as f:
        if len(digest) == 40:
            h = hashlib.sha1(f"blob {path.stat().st_size}\0".encode())
        else:
            h = hashlib.sha256()
        for block in iter(lambda: f.read(8 << 20), b""):
            h.update(block)
    if h.hexdigest() != digest:
        raise ValueError(f"Checksum mismatch for {path}. Preserving file for inspection.")


def _fetch_set(root, model, rev, digests, check):
    root.mkdir(parents=True, exist_ok=True)
    for name, digest in digests.items():
        path = root / name
        if path.exists() or check:
            verify(path, digest)
        else:
            temp = root / (name + ".partial")
            subprocess.run(
                [
                    "curl",
                    "--fail",
                    "--location",
                    "--retry",
                    "5",
                    "--continue-at",
                    "-",
                    "--output",
                    str(temp),
                    f"https://huggingface.co/{model}/resolve/{rev}/{name}",
                ],
                check=True,
            )
            verify(temp, digest)
            temp.rename(path)
        print("Verified", name, flush=True)


def fetch(root, check):
    _fetch_set(root, MODEL, REV, DIGESTS, check)


def fetch_drafter(root, check):
    _fetch_set(root, DRAFTER_MODEL, DRAFTER_REV, DRAFTER_DIGESTS, check)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--drafter", type=Path, default=None)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    fetch(args.root, args.check)
    if args.drafter is not None:
        fetch_drafter(args.drafter, args.check)
