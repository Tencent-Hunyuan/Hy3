# Hy3 Forge Developer Agent MCP Server

Hy3 Forge is a local stdio developer-agent MCP Server. It combines current technical research, constraint-governed implementation, and code-change risk review into one AI development workflow: establish the facts from current evidence, implement only inside user-confirmed boundaries, then independently search the real Git diff for bugs and regressions.

It is not three disconnected prompts or a collection of scripts that lets a model modify a project freely. Hy3 Forge places Hy3 web, reasoning, and coding capabilities inside a traceable engineering process with clear inputs, scope, evidence, and results at every stage.

```text
Current official documentation and version evidence
  -> User-confirmed implementation contract
    -> Independent bug review of the real Git diff
```

## Why Hy3 Forge

The hard part of AI-assisted development is not only whether a model can write code:

- Documentation, APIs, and model capabilities change quickly, so training knowledge can be outdated.
- A user may say "do not change the interface", "touch only two files", or "do not add dependencies", while a model can still exceed those boundaries during a long task or repair attempt.
- Code can parse successfully and stay within the requested files while still introducing logic bugs, edge-case failures, compatibility regressions, or security risks.
- Search, generation, testing, and review are often scattered across separate conversations without a shared record of evidence, confirmation, or Git state.

Hy3 Forge provides three MCP tools that can be used independently or as one workflow. It moves AI development from "answer or edit immediately" to an engineering loop based on evidence, controlled writing, and independent review.

## Three Tools

### Tool1: `deep_research`

The Deep Research Assistant. Given a natural-language technical question, Tool1 lets Hy3 discover relevant material online, safely retrieves page bodies, identifies versions, dates, sections, and API information, then returns a research report with sources and verbatim citations.

It is designed for current documentation, version-specific usage, release information, API integration, upgrade differences, and technical decisions. It supports complementary queries, a global search budget, concurrent retrieval, one targeted follow-up search, version verification, source-conflict detection, and research statistics.

Details: [docs/Tool1_Deep_Research.md](docs/Tool1_Deep_Research.md) | [Chinese](docs/Tool1_深度研究助手.md)

### Tool2: `implement_with_constraints`

The Constraint-Governed Implementation Assistant. It compiles a user's natural-language request and project facts into a reviewable change contract. The contract explicitly states the goal, allowed and forbidden files, interface and dependency rules, validation requirements, and ambiguities. Hy3 can generate and apply edits only after the user explicitly confirms that contract.

During implementation, Tool2 validates the Git baseline, file scope, protected paths, Python syntax, public interfaces, dependencies, internal APIs, and user-confirmed read-only tests. Failed candidates are restored and receive targeted repair feedback.

Details: [docs/Tool2_Constrained_Implementation.md](docs/Tool2_Constrained_Implementation.md) | [Chinese](docs/Tool2_约束守护式实现助手.md)

### Tool3: `review_code_changes`

The Code Change Risk Review Assistant. It reads real Git diffs together with before-and-after code, callers, tests, and configuration context, then lets Hy3 actively search for bugs, behavior regressions, exception and boundary mistakes, cross-file impact, compatibility issues, security risks, and missing tests.

Every confirmed finding is tied to a real file, line, and substantive evidence, with impact, a minimal repair direction, and a focused test suggestion. Tool3 is read-only throughout: it does not format, write, or alter Git state.

Details: [docs/Tool3_Code_Change_Risk_Review.md](docs/Tool3_Code_Change_Risk_Review.md) | [Chinese](docs/Tool3_代码变更风险审查助手.md)

## Repository Layout

```text
mcp_server/
├── src/
│   └── hy3_dev_mcp/
│       ├── server.py                         # MCP Server entry point and tool registration
│       ├── config.py                         # Environment and runtime configuration
│       └── features/
│           ├── deep_research/                # Tool1: Deep Research
│           ├── constrained_implementation/   # Tool2: Constrained Implementation
│           └── code_change_review/           # Tool3: Change Risk Review
├── tests/                                    # Unit tests, integration tests, and fixtures
├── docs/                                     # Detailed Chinese and English tool documentation
├── install.ps1                               # Install, reinstall, and status inspection
├── api_key.ps1                               # Configure or update Hy3 credentials
├── uninstall.ps1                             # Remove local runtime and .env
├── pyproject.toml                            # Python package and dependency declaration
├── README.md                                 # This English overview
└── README_CN.md                              # Chinese overview
```

The managed runtime is created next to `mcp_server` after installation:

```text
Hy3/
├── mcp_server/
└── hy3_mcp_runtime/
    └── .venv/
```

The runtime does not need to be committed to the repository.

## Installation and Deployment

### 1. Prerequisites

- Windows PowerShell
- Python `3.10+` installed and available through `python`
- A usable Hy3 TokenHub API key
- A client supporting stdio MCP, such as Codex or Trae

You do not need to create a virtual environment, install Python dependencies manually, or install the three tools separately.

### 2. Install the Server

Open PowerShell in this directory:

```powershell
cd D:\桌面\腾讯混元\Hy3\mcp_server
.\install.ps1
```

The script automatically:

1. Creates an isolated `hy3_mcp_runtime\.venv` next to the source directory.
2. Installs the current `mcp_server` source in editable mode.
3. Prints the stdio MCP configuration for this machine.
4. Does not request or write an API key.

If PowerShell execution policy blocks the script, use:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
```

### 3. Configure Hy3 Credentials Separately

After installation, run:

```powershell
.\api_key.ps1
```

The script securely prompts for `HY3_API_KEY` and writes local runtime configuration to `mcp_server\.env`. This file is ignored by Git and must not be committed, shared, or packaged.

The default configuration uses the TokenHub OpenAI-compatible endpoint and the `hy3` model. To explicitly override the endpoint or model:

```powershell
.\api_key.ps1 `
  -Hy3BaseUrl "https://tokenhub.tencentmaas.com/v1" `
  -Hy3Model "hy3"
```

The local `.env` contains:

```text
HY3_API_KEY=...
HY3_BASE_URL=https://tokenhub.tencentmaas.com/v1
HY3_MODEL=hy3
HY3_WEB_SEARCH_MODEL=hy3
```

Tool1 uses `HY3_WEB_SEARCH_MODEL` for web discovery. When it is not configured separately, it reuses `HY3_MODEL`.

### 4. Configure an MCP Client

Every `install.ps1` run prints the exact configuration for the current machine. Copy its `command`, `args`, and `cwd` into Codex, Trae, or another stdio MCP client. Do not guess a Python path manually.

The configuration has this shape; use the actual paths printed by the installer:

```json
{
  "mcpServers": {
    "hy3-dev-mcp": {
      "command": "D:\\桌面\\腾讯混元\\Hy3\\hy3_mcp_runtime\\.venv\\Scripts\\python.exe",
      "args": ["-m", "hy3_dev_mcp"],
      "cwd": "D:\\桌面\\腾讯混元\\Hy3\\mcp_server"
    }
  }
}
```

Restart or reconnect the MCP Server after saving the client configuration. The client should discover `deep_research`, `implement_with_constraints`, and `review_code_changes`.

### 5. Inspect, Update, and Uninstall

Inspect the runtime, configuration, and active MCP processes:

```powershell
.\install.ps1 -Status
```

After source changes, close the MCP client and rebuild the managed runtime:

```powershell
.\install.ps1 -Reinstall
```

Remove the managed runtime and local `.env` while keeping the source directory:

```powershell
.\uninstall.ps1
```

To update only the API key, run `.\api_key.ps1` again. Reinstallation is not required.

## Using the Tools in a Client

After installation, configuration, and reconnection, users interact with the client in natural language. The agent selects the appropriate MCP tool.

### Use Tool1 for Current Research

```text
Find the official release date for DeepSeek V4 Flash and its API integration documentation.
```

The agent calls `deep_research`. Tool1 uses Hy3 web discovery, retrieves page bodies, and returns sources, citations, version evidence, and conclusions.

### Use Tool2 for Controlled Implementation

```text
Project path: D:/project
Only modify src/client.py and tests/test_client.py. Do not change public interfaces
or add dependencies. Add timeout retries to the client. Show me the change contract first.
```

The first call returns a contract without writing files. After review, the user says:

```text
Confirm the contract from the previous step.
```

The agent carries the real prior `contract_id` into the confirmation call. On success, Tool2 returns the operation-level diff, changed files, and evidence for each constraint.

### Use Tool3 to Find Bugs

```text
Project path: D:/project
Review the current uncommitted Git changes. Focus on bugs, behavior regressions,
compatibility issues, and missing tests. Read-only review only.
```

Tool3 reviews the real diff and related context, then returns severity-sorted findings with paths, lines, evidence, impact, minimal fixes, and test suggestions.

## Recommended Workflow

The tools work independently and can also form a complete development loop:

```text
1. Tool1: research current documentation, versions, APIs, and implementation constraints
2. Tool2: compile the requirement into a user-confirmed change contract and implement it
3. Tool3: independently find bugs, regressions, and test gaps in the real Git diff
4. Developer: repair, accept, validate further, or commit the change
```

For example, use Tool1 to confirm current SDK parameters and version differences; use Tool2 to limit an upgrade to approved source and test files; then use Tool3 to inspect the final diff for missed callers, error paths, or compatibility risks.

## Validation Status

Hy3 Forge has completed the following client integration and real-workflow validation:

- **Codex**: all three tools have been called in a real MCP session.
  - Tool1 completed Hy3 web discovery, official page-body retrieval, citation binding, and research-report validation.
  - Tool2 completed a real workflow from natural-language request, to contract, explicit confirmation, Hy3 implementation, constraint validation, and diff output.
  - Tool3 performed read-only review on a real Git diff and identified a deliberately introduced unknown-unicast forwarding regression.
- **Trae**: MCP client connection and Server loading have been verified.

The `tests` directory also covers tool registration, content extraction, source safety, contract confirmation, rollback, diff review, read-only checks, and redaction rules through unit and integration tests.

## Security and Runtime Principles

- The Server communicates through local stdio and does not require a public network port.
- API keys are loaded only from local `.env` or environment variables; real credentials are never hard-coded in source.
- Tool1 accepts page bodies as evidence only after public-web safety validation and successful extraction.
- Tool2 never writes before explicit user confirmation and writes only within contract-permitted scope.
- Tool3 stays read-only and compares Git state before and after review.
- Do not commit `.env`, virtual environments, caches, build artifacts, or real credentials.

## Documentation Index

- [Tool1 Detailed Documentation](docs/Tool1_Deep_Research.md)
- [Tool2 Detailed Documentation](docs/Tool2_Constrained_Implementation.md)
- [Tool3 Detailed Documentation](docs/Tool3_Code_Change_Risk_Review.md)
- [Tool1 中文详细文档](docs/Tool1_深度研究助手.md)
- [Tool2 中文详细文档](docs/Tool2_约束守护式实现助手.md)
- [Tool3 中文详细文档](docs/Tool3_代码变更风险审查助手.md)

Hy3 Forge has a direct goal: when AI participates in development, knowledge should come from current evidence, writes should follow user confirmation, and quality should be checked against real code changes.

