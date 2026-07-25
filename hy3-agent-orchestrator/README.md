# hy3-agent-orchestrator

A Python MCP (Model Context Protocol) Server that serves as an AI Agent Orchestrator. It receives complex tasks, uses Hy3 to decompose them, simulates multiple sub-agents working in parallel, and synthesizes the final result. Built with FastMCP and Hy3.

## Features

- **4 MCP Tools**: `decompose_task`, `assign_team`, `monitor_progress`, `synthesize_results`
- **Hy3-powered orchestration**: Uses Hy3 AI to break complex tasks into parallel subtasks
- **Mock mode**: `MOCK_MODE=true` enables full testing without an API key
- **Cross-platform**: Windows, Linux, macOS

## Requirements

- Python 3.10+
- See [requirements.txt](requirements.txt) for dependencies

## Installation

```bash
cd hy3-agent-orchestrator
pip install -e .
```

## Configuration

### Environment Variables

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

| Variable | Required | Default | Description |
|----------|:---:|---|---|
| `HY3_API_KEY` | N* | — | Your Hy3 API key |
| `HY3_API_BASE_URL` | N | `https://tokenhub-intl.tencentmaas.com/v1` | API endpoint |
| `HY3_MODEL_NAME` | N | `hy3` | Model name |
| `MOCK_MODE` | N | `false` | Set to `true` to test without an API key |

\* `HY3_API_KEY` is not required when `MOCK_MODE=true`.

### Start the Server

```bash
python -m hy3_agent_orchestrator.server
```

## MCP Client Configuration

### CodeBuddy

```json
{
  "mcpServers": {
    "hy3-agent-orchestrator": {
      "command": "/path/to/your/python",
      "args": ["-m", "hy3_agent_orchestrator.server"],
      "env": {
        "HY3_ENV_FILE": "/path/to/hy3-agent-orchestrator/.env",
        "MOCK_MODE": "true"
      }
    }
  }
}
```

### Trae

```json
{
  "mcpServers": {
    "hy3-agent-orchestrator": {
      "command": "/path/to/your/python",
      "args": ["-m", "hy3_agent_orchestrator.server"],
      "env": {
        "HY3_ENV_FILE": "/path/to/hy3-agent-orchestrator/.env",
        "MOCK_MODE": "true"
      }
    }
  }
}
```

Pre-made config templates are also available in [shared/](../shared/).

## Tools

| Tool | Description |
|------|-------------|
| `decompose_task` | Break a complex task into 3-5 parallel-executable subtasks |
| `assign_team` | Assign agent roles, model configs, and tools for each subtask |
| `monitor_progress` | Report execution progress (status + percentage) for subtasks |
| `synthesize_results` | Merge all subtask outputs into a comprehensive final report |

## Typical Workflow

1. **Decompose**: "Build a full-stack todo app with user authentication" → `decompose_task`
2. **Assign team**: Pass subtasks to `assign_team` → role assignments with configs
3. **Monitor progress**: Call `monitor_progress` → completion status for each subtask
4. **Synthesize**: After completion, call `synthesize_results` → unified final report

## Mock Mode

Set `MOCK_MODE=true` to test without an API key. All four tools return predefined mock responses:

- `decompose_task` → 5-subtask breakdown (Researcher, Architect, Developer, Tester, Technical Writer)
- `assign_team` → Role configurations with model parameters
- `monitor_progress` → Simulated progress (59% overall)
- `synthesize_results` → Structured markdown final report

## Protocol Verification

```bash
MOCK_MODE=true python stdio_client.py
```

## Project Structure

```
hy3-agent-orchestrator/
├── src/hy3_agent_orchestrator/
│   ├── server.py          # Main entry point
│   ├── config.py          # Env var loading & validation
│   ├── hy3_client.py      # Hy3 API client with mock mode
│   └── tools.py           # MCP tool registration (4 tools)
├── requirements.txt       # Python dependencies
├── pyproject.toml         # Package metadata
├── stdio_client.py        # Protocol test client
└── .env.example           # Environment variable template
```

## License

MIT
