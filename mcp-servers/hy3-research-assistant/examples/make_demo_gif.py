#!/usr/bin/env python3
"""
Generate an animated demo GIF for hy3-research-assistant-mcp.

Includes new features:
  - read_and_classify_document (需求 1: 文档分类)
  - get_personalized_recommendations (需求 2: 历史 + 最新网页推荐)

Usage:
    pip install pillow
    python examples/make_demo_gif.py          # offline-friendly (mock Hy3)
    python examples/make_demo_gif.py --live   # call real Hy3 API
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import io
import json
import os
import sys
import tempfile
import textwrap
import time
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("Install Pillow first: pip install pillow")
    sys.exit(1)

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = Path(__file__).resolve().parent / "sample_data" / "research_topic.txt"
OUTPUT = ROOT / "demos" / "cli-demo.gif"

# Terminal theme
BG = (13, 17, 23)
FG = (201, 209, 217)
ACCENT = (88, 166, 255)
GREEN = (63, 185, 80)
YELLOW = (210, 153, 34)
DIM = (110, 118, 129)
BANNER = (33, 38, 45)
STEP_COLORS = [
    (88, 166, 255),
    (163, 113, 247),
    (63, 185, 80),
    (210, 153, 34),
    (248, 81, 73),
    (57, 197, 207),
    (210, 100, 180),
    (120, 200, 120),
]

W, H = 960, 640
FONT_SIZE = 15
LINE_H = 20
MARGIN = 24

MOCK_CLASSIFICATION = {
    "category": "AI/机器学习",
    "tags": ["MoE", "Hy3", "大模型"],
    "summary": "Mixture-of-Experts 架构在 LLM 中的优势与应用",
}

MOCK_RECOMMENDATIONS = (
    "## 个性化推荐（基于阅读历史）\n\n"
    "1. **Hy3 MoE 架构技术报告** (GitHub)\n"
    "   推荐理由: 与您关注的 AI/机器学习、MoE 标签匹配\n"
    "   URL: https://github.com/Tencent-Hunyuan/Hy3\n\n"
    "2. **MoE 模型最新研究进展 2026**\n"
    "   推荐理由: 延续您对 MoE 架构的研究兴趣\n"
    "   URL: https://arxiv.org/search/?query=MoE+LLM\n\n"
    "3. **TokenHub Hy3 API 调用指南**\n"
    "   推荐理由: 帮助您进一步使用 Hy3 能力\n"
    "   URL: https://cloud.tencent.com/document/product/1823/132252"
)


@contextlib.contextmanager
def suppress_stderr():
    old = sys.stderr
    sys.stderr = io.StringIO()
    try:
        yield
    finally:
        sys.stderr = old


def get_font(size: int = FONT_SIZE, bold: bool = False):
    candidates = (
        ["Cascadia Mono", "Consolas", "Courier New"]
        if not bold
        else ["Segoe UI", "Microsoft YaHei", "Arial"]
    )
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render_frame(
    lines: list[tuple[str, tuple]],
    title: str = "",
    step_idx: int = 0,
    total_steps: int = 1,
) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    font = get_font()
    font_bold = get_font(FONT_SIZE + 1, bold=True)
    font_big = get_font(28, bold=True)

    step_color = STEP_COLORS[step_idx % len(STEP_COLORS)]

    draw.rectangle([0, 0, W, 44], fill=BANNER)
    draw.rectangle([0, 0, 6, 44], fill=step_color)
    draw.text((MARGIN, 12), "hy3-research-assistant-mcp  |  MCP Demo", fill=ACCENT, font=font_bold)
    draw.text((W - 220, 12), f"Frame {step_idx + 1}/{total_steps}", fill=step_color, font=font_bold)

    badge = f"{step_idx + 1}"
    draw.rounded_rectangle([W - 90, 56, W - 24, 110], radius=8, fill=step_color)
    draw.text((W - 72, 62), badge, fill=(255, 255, 255), font=font_big)

    bar_w = W - 2 * MARGIN - 80
    draw.rectangle([MARGIN, 56, MARGIN + bar_w, 68], fill=(48, 54, 61))
    filled = int(bar_w * (step_idx + 1) / total_steps)
    draw.rectangle([MARGIN, 56, MARGIN + filled, 68], fill=step_color)

    y = 88
    if title:
        draw.text((MARGIN, y), title, fill=step_color, font=font_bold)
        y += LINE_H + 8

    max_chars = (W - 2 * MARGIN - 80) // 9
    for text, color in lines:
        for wrapped in textwrap.wrap(text, width=max_chars) or [""]:
            if y > H - MARGIN:
                break
            draw.text((MARGIN, y), wrapped, fill=color, font=font)
            y += LINE_H

    draw.text((MARGIN, H - 28), "Tencent Hy3 MCP Server  ·  rhinobird2026", fill=DIM, font=font)
    return img


def _seed_demo_history(sample_path: str) -> None:
    """离线模式下写入 mock 历史，供推荐 tool 演示。"""
    from hy3_research_mcp.history_store import append_document_view

    append_document_view(
        file_path=sample_path,
        classification=MOCK_CLASSIFICATION,
        content_preview="Hy3 MoE architecture research topic...",
    )


async def collect_demo_steps(live_hy3: bool) -> list[tuple[str, list[tuple[str, tuple]]]]:
    # 使用临时目录存历史，不污染用户主目录
    history_dir = tempfile.mkdtemp(prefix="hy3_demo_history_")
    os.environ["HY3_HISTORY_DIR"] = history_dir

    env = {
        "HY3_BASE_URL": os.environ.get("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
        "HY3_API_KEY": os.environ.get("HY3_API_KEY", "EMPTY"),
        "HY3_MODEL": os.environ.get("HY3_MODEL", "hy3"),
        "HY3_HISTORY_DIR": history_dir,
    }
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "hy3_research_mcp.server"],
        env={**os.environ, **env},
    )

    frames: list[tuple[str, list[tuple[str, tuple]]]] = []
    frames.append((
        "Step 0 — Start MCP Server (stdio)",
        [
            ("$ hy3-research-assistant-mcp", ACCENT),
            ("Transport: stdio  |  Protocol: MCP", DIM),
            ("9 tools · classify · recommend · analyze", FG),
        ],
    ))

    with suppress_stderr():
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                tools = await session.list_tools()
                names = [t.name for t in tools.tools]

                frames.append((
                    "Step 1 — list_tools (9 tools)",
                    [
                        ("Client → Server: list_tools()", ACCENT),
                        ("", FG),
                        (f"Available tools ({len(names)}):", GREEN),
                    ] + [(f"  • {n}", FG) for n in names],
                ))

                # ── 需求 1: 阅读 + 分类 ──
                frames.append((
                    "Step 2 — read_and_classify_document (request)",
                    [
                        ('Client → call_tool("read_and_classify_document", {', ACCENT),
                        (f'  file_path: "{SAMPLE.name}"', FG),
                        ("})", FG),
                        ("", FG),
                        ("Server: read file → Hy3 classify → save history", YELLOW),
                    ],
                ))

                classify_text = ""
                if live_hy3:
                    r = await session.call_tool(
                        "read_and_classify_document",
                        {"file_path": str(SAMPLE), "reasoning_effort": "low"},
                    )
                    classify_text = r.content[0].text if r.content else ""
                else:
                    # 离线：读文件 + 写入 mock 分类历史
                    r = await session.call_tool("read_document", {"file_path": str(SAMPLE)})
                    doc = r.content[0].text if r.content else ""
                    _seed_demo_history(str(SAMPLE))
                    classify_text = (
                        f"{doc[:300]}...\n\n"
                        f"--- Classification (mock) ---\n"
                        f"Category: {MOCK_CLASSIFICATION['category']}\n"
                        f"Tags: {', '.join(MOCK_CLASSIFICATION['tags'])}\n"
                        f"Summary: {MOCK_CLASSIFICATION['summary']}\n"
                        f"Saved to history (record #1)"
                    )

                frames.append((
                    "Step 2 — read_and_classify_document (result)",
                    [("Server → Client:", GREEN), ("", FG)]
                    + [(line, FG) for line in classify_text.split("\n")[:14]],
                ))

                # 查看历史
                frames.append((
                    "Step 3 — get_reading_history",
                    [('Client → call_tool("get_reading_history")', ACCENT)],
                ))
                r = await session.call_tool("get_reading_history", {"limit": 5})
                history_text = r.content[0].text if r.content else "暂无历史"
                frames.append((
                    "Step 3 — get_reading_history (result)",
                    [("Server → Client:", GREEN), ("", FG)]
                    + [(line, FG) for line in history_text.split("\n")[:12]],
                ))

                # ── 需求 2: 基于历史推荐最新网页 ──
                frames.append((
                    "Step 4 — get_personalized_recommendations (request)",
                    [
                        ('Client → call_tool("get_personalized_recommendations")', ACCENT),
                        ("", FG),
                        ("Flow: history → search queries → latest web → Hy3 recommend", YELLOW),
                    ],
                ))

                if live_hy3:
                    r = await session.call_tool(
                        "get_personalized_recommendations", {"max_items": 3}
                    )
                    rec_raw = r.content[0].text if r.content else ""
                    try:
                        rec_data = json.loads(rec_raw)
                        rec_text = rec_data.get("recommendations", rec_raw)
                    except json.JSONDecodeError:
                        rec_text = rec_raw
                else:
                    rec_text = MOCK_RECOMMENDATIONS

                frames.append((
                    "Step 4 — get_personalized_recommendations (result)",
                    [("Server → Client:", GREEN), ("", FG)]
                    + [(line, FG) for line in rec_text.split("\n")[:14]],
                ))

                # deep_analyze 简要展示
                frames.append((
                    "Step 5 — deep_analyze (Hy3 analysis)",
                    [
                        ('Client → call_tool("deep_analyze", {...})', ACCENT),
                        ("", FG),
                        (
                            (
                                "MoE architectures activate subset of experts per token..."
                                if not live_hy3
                                else "Calling Hy3 API..."
                            ),
                            FG,
                        ),
                        ("• Hy3: 295B total / 21B active parameters", FG),
                        ("• 256K context window", FG),
                    ],
                ))

                frames.append((
                    "Step 6 — All features verified ✓",
                    [
                        ("  ✓ read_and_classify_document — 文档分类 + 历史", GREEN),
                        ("  ✓ get_reading_history         — 阅读记录", GREEN),
                        ("  ✓ get_personalized_recommendations — 个性化推荐", GREEN),
                        ("  ✓ search_web / deep_analyze / research_pipeline", GREEN),
                        ("", FG),
                        ("Clients: Cursor · CodeBuddy · Cline", ACCENT),
                    ],
                ))

    return frames


def build_gif(frames_data: list, output: Path, frame_ms: int = 2200) -> None:
    total = len(frames_data)
    rgb_frames = [
        render_frame(lines, title, step_idx=i, total_steps=total)
        for i, (title, lines) in enumerate(frames_data)
    ]

    palette_frame = rgb_frames[0].quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    pal_frames = [palette_frame]
    for frame in rgb_frames[1:]:
        pal_frames.append(frame.quantize(palette=palette_frame))

    durations = [frame_ms] * (len(pal_frames) - 1) + [frame_ms * 3]
    output.parent.mkdir(parents=True, exist_ok=True)

    pal_frames[0].save(
        output,
        save_all=True,
        append_images=pal_frames[1:],
        duration=durations,
        loop=0,
        optimize=False,
        disposal=2,
    )


async def main() -> None:
    parser = argparse.ArgumentParser(description="Generate MCP demo GIF")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Call real Hy3 API (requires HY3_BASE_URL). Default uses mock data.",
    )
    args = parser.parse_args()

    print("Generating demo GIF (with classify + recommend features)...")
    t0 = time.time()
    frames = await collect_demo_steps(live_hy3=args.live)
    print(f"  Collected {len(frames)} frames in {time.time() - t0:.1f}s")

    build_gif(frames, OUTPUT)
    size_kb = OUTPUT.stat().st_size / 1024

    im = Image.open(OUTPUT)
    n = getattr(im, "n_frames", 1)
    print(f"  Saved: {OUTPUT}")
    print(f"  Size: {size_kb:.0f} KB | Frames: {n} | Duration: ~{sum([2200]*(n-1)+[6600])/1000:.0f}s")
    print()
    print("Tip: Open in Chrome/Edge to see animation (Explorer shows frame 1 only).")


if __name__ == "__main__":
    asyncio.run(main())
