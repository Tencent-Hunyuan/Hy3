"""Render the demo transcript into an animated terminal-style GIF (high-res).

Self-contained, offline replacement for asciinema (which needs a Unix PTY and
cannot run on Windows). Reads the transcript produced by `demo_session.py`
and "types" it into a scrolling terminal window, frame by frame, then writes
`assets/demo.gif`.

Usage:
    python scripts/make_demo_gif.py --in assets/demo_transcript.md --out assets/demo.gif
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Terminal palette (VS Code Dark+ inspired)
BG = (30, 30, 30)
FG = (212, 212, 212)
TITLE = (86, 156, 214)
ACCENT = (78, 201, 176)
PROMPT = (86, 156, 214)

PAD = 24
TITLE_H = 38
LINE_H = 28
VISIBLE_LINES = 26
WIDTH = 1440
HEIGHT = TITLE_H + PAD * 2 + VISIBLE_LINES * LINE_H
FRAME_MS = 42


def load_font(size: int = 18) -> ImageFont.FreeTypeFont:
    candidates = [
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\cour.ttf",
        r"C:\Windows\Fonts\DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/Library/Fonts/Menlo.ttc",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def wrap_text(text: str, max_chars: int) -> list[str]:
    lines: list[str] = []
    for raw in text.split("\n"):
        if raw == "":
            lines.append("")
            continue
        while len(raw) > max_chars:
            lines.append(raw[:max_chars])
            raw = raw[max_chars:]
        lines.append(raw)
    return lines


def render_window(full_wrapped: list[str], font: ImageFont.FreeTypeFont,
                  char_w: int, max_chars: int) -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, WIDTH, TITLE_H], fill=(45, 45, 48))
    d.text((PAD, 9), "● ● ●  hy3-research-mcp — demo", font=font, fill=TITLE)
    visible = full_wrapped[-VISIBLE_LINES:]
    y = TITLE_H + PAD
    for line in visible:
        color = FG
        if line.startswith("## "):
            color = ACCENT
        elif line.startswith(("topic:", "diff_file:", "file:", "question:")):
            color = PROMPT
        d.text((PAD, y), line, font=font, fill=color)
        y += LINE_H
    return img


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", default="assets/demo_transcript.md")
    ap.add_argument("--out", dest="dst", default="assets/demo.gif")
    ap.add_argument("--frames", type=int, default=200)
    args = ap.parse_args()

    text = Path(args.src).read_text(encoding="utf-8")

    font = load_font(18)
    char_w = font.getbbox("M" * 80)[2] // 80
    max_chars = max(40, (WIDTH - 2 * PAD) // char_w)

    full = wrap_text(text, max_chars)

    frames: list[Image.Image] = []
    total = len(text)
    steps = max(1, total // args.frames)
    shown = 0
    while shown <= total:
        sub = wrap_text(text[:shown], max_chars)
        frames.append(render_window(sub, font, char_w, max_chars))
        shown += steps
    frames.append(render_window(full, font, char_w, max_chars))

    out = Path(args.dst)
    out.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        out, save_all=True, append_images=frames[1:],
        duration=FRAME_MS, loop=0, optimize=True,
    )
    print(f"[demo] wrote {out} ({len(frames)} frames, {out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
