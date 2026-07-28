# Hy3 ReproScope MCP 客户端验证记录

> 更新日期：2026-07-28
> Server 版本：`hy3-reproscope-mcp 0.5.0`
> 传输方式：本地 stdio

## 1. 验证结论

ReproScope 已在 CodeBuddy 和 Visual Studio Code 两个不同的 MCP 客户端中完成实际调用。

| 客户端 | Tool 发现 | 真实 Hy3 调用 | 本地工件 | 当前证据 |
| --- | --- | --- | --- | --- |
| CodeBuddy | 已通过 | 已完成论文 Claim 抽取和工作流调用 | 已生成 | 用户实际运行；最终 PR 前建议重新保存截图或录屏 |
| Visual Studio Code | 5/5 Tool | `reproscope_compare_results` 已通过 | completed comparison + run manifest | 两张脱敏截图和本地工件 |

Visual Studio Code 的证据已经保存在 `docs/assets/`。截图没有 API Key、`.env`
内容或 Authorization Header。

## 2. Visual Studio Code 环境

| 项目 | 值 |
| --- | --- |
| VS Code | 1.129.1 x64 |
| 操作系统 | Windows |
| Python | 3.13.5 |
| ReproScope | 0.5.0 |
| Provider | 腾讯云 TokenHub |
| 模型 | `hy3` |
| MCP 配置 | 工作区 `.vscode/mcp.json` |
| 环境变量 | 私有 `.env`，未写入截图或项目配置 |

VS Code 使用内置 MCP Agent/Chat，项目配置采用 `"servers"` 和 stdio：

```json
{
  "servers": {
    "hy3Reproscope": {
      "type": "stdio",
      "command": "${workspaceFolder}/mcp_servers/reproscope/.venv/Scripts/python.exe",
      "args": ["-m", "hy3_reproscope_mcp"],
      "cwd": "${workspaceFolder}/mcp_servers/reproscope",
      "envFile": "${workspaceFolder}/mcp_servers/reproscope/.env"
    }
  }
}
```

## 3. Tool 发现

VS Code 成功发现并启用全部五个 Tool：

- `reproscope_extract_claims`
- `reproscope_compare_results`
- `reproscope_score_paper`
- `reproscope_build_evidence_graph`
- `reproscope_render_report`

![VS Code MCP Tool discovery](assets/vscode-tool-discovery.png)

## 4. 真实比较调用

实际调用：

```text
reproscope_compare_results
```

输入为仓库中的合成论文、CSV 结果和训练日志。VS Code 展示的关键结果：

| 指标 | 结果 |
| --- | --- |
| 论文 accuracy | 0.91 |
| 复现 accuracy 均值 | 0.876 |
| 样本数 | 5 |
| 样本标准差 | 0.0114 |
| 绝对差 | -0.034 |
| 相对差 | -3.7363% |
| 严重度 | `material` |
| latency 均值 | 14.3 ms |
| latency 样本数 | 5 |
| latency 严重度 | `unknown`，论文未报告该指标 |

![VS Code comparison result](assets/vscode-compare-results.png)

## 5. 本地工件复核

截图对应的本地运行：

```text
compare_e91ecd751b02
```

复核结果：

| 项目 | 值 |
| --- | --- |
| Tool | `reproscope_compare_results` |
| Schema | 1.10 |
| Run status | `completed` |
| Status history | `created -> running -> completed` |
| Comparison artifact | `compare_e91ecd751b02/compare_results.json` |
| Lifecycle artifact | `compare_e91ecd751b02/run_manifest.json` |

本地 JSON 中的确定性指标与截图一致：

- `accuracy=0.876`
- `sample_count=5`
- `absolute_delta=-0.034`
- `relative_delta_percent=-3.7363`
- `epochs=match`
- `learning_rate=match`
- `optimizer=match`
- `seed=missing_in_paper`

## 6. 当前证据边界

现有证据可以证明：

- 两个不同 MCP 客户端均可连接 ReproScope；
- Visual Studio Code 能发现完整 Tool Schema；
- Visual Studio Code 能通过 stdio 发起真实 Hy3 Tool 调用；
- GUI 输出、本地确定性结果和运行生命周期工件一致。

最终 Ready PR 前仍建议补充 CodeBuddy 的持久化截图或在 Demo GIF 中同时展示
CodeBuddy 调用，以便官方评审不依赖本地对话记录。
