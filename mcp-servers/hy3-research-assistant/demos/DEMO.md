# Demo Recording Guide

This document describes how to record a demo GIF/video showing hy3-research-assistant-mcp
working in MCP clients.

## Demo GIF

A pre-generated CLI demo GIF is included at **[demos/cli-demo.gif](cli-demo.gif)** (10 frames, ~130 KB).

Shows: list_tools → read_and_classify_document → get_reading_history → get_personalized_recommendations → deep_analyze.

Regenerate it anytime:

```bash
pip install pillow
python examples/make_demo_gif.py          # offline mock (fast, ~2s)
python examples/make_demo_gif.py --live     # real Hy3 API
```

### Troubleshooting GIF / logs

| 现象 | 原因 | 解决 |
|---|---|---|
| 终端出现 `DuckDuckGo search failed` | 网络无法访问 DuckDuckGo/Wikipedia | 正常，脚本会自动用示例搜索结果 |
| 终端出现 `Retrying request to /chat/completions` | Hy3 API 未启动或未配置 | 默认模式不调用 Hy3；加 `--live` 需先启动 Hy3 |
| GIF 看起来只有一张图 | Windows 资源管理器缩略图只显示第 1 帧 | 用 **Chrome/Edge 浏览器** 打开 GIF 查看动画 |
| 运行很慢（50s+） | 网络超时 + Hy3 重试 | 使用默认模式（不加 `--live`），日志已被抑制 |

For Cursor / CodeBuddy GUI recordings, follow the steps below.

---

1. Install the server: `./install.sh` or `.\install.ps1`
2. Set environment variables (or use OpenRouter for cloud Hy3):

```bash
export HY3_BASE_URL=http://127.0.0.1:8000/v1   # or OpenRouter URL
export HY3_API_KEY=EMPTY                         # or your API key
export HY3_MODEL=hy3
```

3. Install a screen recorder: [ScreenToGif](https://www.screentogif.com/) (Windows), [Kap](https://getkap.co/) (macOS), or OBS.

---

## Demo 1: Cursor

### Setup

1. Copy `configs/cursor.mcp.json` to your project's `.cursor/mcp.json`
2. Update the `command` path if not installed globally
3. Restart Cursor or reload MCP servers (Settings → MCP → Refresh)

### Recording Steps

1. Open Cursor chat in Agent mode
2. Type the demo prompt:

   ```
   Use the hy3-research-assistant MCP server:
   1. Call search_web with query "Tencent Hy3 MoE model architecture"
   2. Call deep_analyze with the search results as context
   ```

3. Record the tool calls appearing in the chat and Hy3's analysis output
4. Save as `demos/cursor-demo.gif`

### Expected Result

- MCP tools `search_web` and `deep_analyze` are invoked
- Search returns DuckDuckGo results about Hy3
- Analysis returns structured findings (Summary, Key Findings, etc.)

---

## Demo 2: CodeBuddy / WorkBuddy

### Setup

1. Copy `configs/codebuddy.mcp.json` to project root as `.mcp.json`
2. Or run the CLI add command from README.md
3. Restart CodeBuddy

### Recording Steps

1. Open CodeBuddy in your project
2. Type the demo prompt:

   ```
   请使用 hy3-research-assistant 的 research_pipeline 工具，
   研究主题："大语言模型 MoE 架构的优缺点"，
   报告格式：brief
   ```

3. Record the pipeline execution (search → analyze → report)
4. Save as `demos/codebuddy-demo.gif`

### Expected Result

- `research_pipeline` tool is called once
- Returns JSON with `search_summary`, `analysis`, and `report` fields

---

## Demo 3: CLI Verification (no GUI)

For quick verification without a GUI client:

```bash
cd mcp-servers/hy3-research-assistant
pip install -e .
SKIP_HY3=1 python examples/demo_client.py
```

Record terminal output with asciinema or terminal GIF tool:

```bash
# asciinema (optional)
asciinema rec demos/cli-demo.cast
SKIP_HY3=1 python examples/demo_client.py
# Ctrl+D to stop
asciinema play demos/cli-demo.cast
```

---

## Demo Script Output Reference

```
Connecting to hy3-research-assistant-mcp via stdio...
Available tools: ['search_web', 'read_document', 'deep_analyze', 'synthesize_report', 'research_pipeline']

=== 1. search_web ===
1. **Tencent Hy3 - GitHub**
   Hy3 is a 295B-parameter Mixture-of-Experts model...
   URL: https://github.com/Tencent-Hunyuan/Hy3
...

=== 2. read_document ===
--- File: .../research_topic.txt ---
Hy3 (Tencent Hunyuan) is a 295B-parameter...
```

---

## Troubleshooting

| Issue | Fix |
|---|---|
| MCP server not found | Run `pip install -e .` and verify `hy3-research-assistant-mcp` is on PATH |
| Hy3 API error | Check `HY3_BASE_URL` and `HY3_API_KEY`; test with `curl $HY3_BASE_URL/models` |
| Empty search results | DuckDuckGo may rate-limit; retry or reduce `max_results` |
| File read denied | Set `HY3_ALLOWED_ROOTS` to include the file's parent directory |
