# Changelog

## 2024-07-25 — PR Preparation for RhinoBird 2026

### Added
- `hy3-agent-orchestrator`: New MCP Server for multi-agent task orchestration
  - 4 tools: `decompose_task`, `assign_team`, `monitor_progress`, `synthesize_results`
  - Mock mode (`MOCK_MODE=true`) for testing without API key
- `shared/` directory with common configuration templates
  - MCP client configs for CodeBuddy and Trae
  - Unified `.env.example` template
  - Project overview README

### Changed
- `hy3-data-analyst`: Updated config to support standardized env var naming (`HY3_API_BASE_URL`, `HY3_MODEL_NAME`)
- Updated all READMEs with clear installation and configuration instructions
- Replaced all hardcoded absolute paths with placeholders in config files

### Fixed
- `hy3-agent-orchestrator`: Fixed JSON response parsing to handle both wrapped objects (`{"subtasks": [...]}`) and bare arrays

### Verified
- All 8 tools (4 analyst + 4 orchestrator) tested with real Hy3 API
- Both servers verified on CodeBuddy and Trae MCP clients
- Demo videos recorded for both clients
