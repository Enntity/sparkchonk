# SPDX-License-Identifier: AGPL-3.0-only
"""Exercise image placement, isolation and return to text on a single worker."""

import contextlib
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw
from qualify import digest, emit
from run import Runner, arguments
from vision import prompt


def check(runner):
    emit(**runner.info)
    opts = {"mtp": runner.args.mtp, "screen": runner.args.screen}
    ids = runner.encode(
        [{"role": "user", "content": "What is 12 times 9? Give the number only."}], "low"
    )
    before = runner.infer(ids, 96, **opts)["ids"]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name in ("red", "blue"):
            Image.new("RGB", (277, 219), name).save(root / (name + ".png"))
        shapes = Image.new("RGB", (504, 252), "white")
        draw = ImageDraw.Draw(shapes)
        for i in range(3):
            draw.ellipse((25 + 165 * i, 60, 155 + 165 * i, 190), fill="black")
        shapes.save(root / "circles.png")

        def ask(names, question, answers):
            content = prompt(question, [root / (name + ".png") for name in names])
            req = {"messages": [{"role": "user", "content": content}], "max_tokens": 256}
            row = runner.chat(req)
            text = row["choices"][0]["message"]["content"]
            emit(images=names, answer=text, **row["timings"])
            if row["timings"]["cached"] or not any(a in text.lower() for a in answers):
                raise ValueError(f"Vision mismatch on {names}")

        for color in ("red", "blue", "red"):
            ask([color], "What color fills this image? Reply in one word.", [color])
        ask(
            ["blue", "red"],
            "What colors are these images in order? Only two colors separated by a comma.",
            ["blue, red", "blue,red"],
        )
        ask(["circles"], "How many black circles are there? Reply with one digit.", ["3", "three"])
    after = runner.infer(ids, 96, **opts)["ids"]
    if before != after:
        raise ValueError("Text changed after encoding images")
    emit(qualified="vision and return to text", token_hash=digest(before))


if __name__ == "__main__":
    with contextlib.closing(Runner(arguments())) as worker:
        check(worker)
