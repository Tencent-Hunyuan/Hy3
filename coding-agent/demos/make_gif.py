"""从真实 demo 输出生成终端风格演示 GIF（用于 README 端到端 demo 附件）。

用法：
  python demos/make_gif.py

读取 demos/out_read.txt 与 demos/out_write.txt，输出 assets/demo-readonly.gif、
assets/demo-write.gif。纯文本渲染，无需录制屏幕；复现 demo 后重跑本脚本即可更新。
"""
from __future__ import annotations

import re
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)

# 终端外观
BG = (24, 24, 28)
FG = (220, 220, 220)
DIM = (130, 130, 140)
CYAN = (90, 200, 230)
GREEN = (110, 220, 130)
YELLOW = (235, 210, 110)
RED = (235, 120, 120)
FONT_SIZE = 18
LINE_H = 24
PAD = 16
COLS = 96  # 每行最多字符数（用于换行）
FPS = 8


def load_font() -> ImageFont.FreeTypeFont:
    for path in (
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ):
        if Path(path).exists():
            return ImageFont.truetype(path, FONT_SIZE)
    return ImageFont.load_default()


def color_for(line: str):
    if line.startswith("[tool_call]") or line.startswith("→"):
        return CYAN
    if line.startswith("[tool_result]") or line.startswith("[green]"):
        return GREEN
    if line.startswith("[final]") or line.startswith("[yellow]"):
        return YELLOW
    if "ERROR" in line or "FAIL" in line:
        return RED
    if line.startswith("[") and (line.startswith("[config]") or line.startswith("[demo") or line.startswith("[live")):
        return DIM
    return FG


def wrap_lines(text: str) -> list[str]:
    out: list[str] = []
    for raw in text.splitlines():
        if not raw:
            out.append("")
            continue
        out.extend(textwrap.wrap(raw, COLS, break_long_words=True, replace_whitespace=False) or [""])
    return out


def build_gif(src: Path, dst: Path, max_lines: int = 200) -> None:
    data = src.read_bytes()
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        raw = data.decode("utf-16", errors="ignore")
    elif data[:3] == b"\xef\xbb\xbf":
        raw = data.decode("utf-8-sig", errors="ignore")
    else:
        raw = data.decode("utf-8", errors="ignore")
    raw = raw.strip("\n")
    # 去掉最前面的 prompt 行里可能出现的超长路径，保证可读
    lines = wrap_lines(raw)[:max_lines]

    font = load_font()
    # 计算画布：显示最近 VISIBLE 行，逐帧"播放"
    VISIBLE = 22
    frames: list[Image] = []

    for i in range(1, len(lines) + 1):
        window = lines[max(0, i - VISIBLE):i]
        h = PAD * 2 + VISIBLE * LINE_H
        w = PAD * 2 + COLS * (FONT_SIZE - 4)
        img = Image.new("RGB", (w, h), BG)
        d = ImageDraw.Draw(img)
        for r, ln in enumerate(window):
            y = PAD + (VISIBLE - len(window) + r) * LINE_H
            d.text((PAD, y), ln, font=font, fill=color_for(ln))
        frames.append(img)

    # 末帧停留更久，便于看清楚最终结果
    frames.append(frames[-1])
    duration = [1000 // FPS] * (len(frames) - 1) + [1400]
    frames[0].save(
        dst,
        save_all=True,
        append_images=frames[1:],
        duration=duration,
        loop=0,
        optimize=True,
    )
    print(f"[gif] {dst.name}  frames={len(frames)}  -> {dst.stat().st_size // 1024} KB")


def main() -> None:
    build_gif(ROOT / "demos" / "out_read.txt", ASSETS / "demo-readonly.gif")
    build_gif(ROOT / "demos" / "out_write.txt", ASSETS / "demo-write.gif")


if __name__ == "__main__":
    main()
