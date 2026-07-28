# One-click install for hy3-research-mcp (Windows).
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$uv = Get-Command uv -ErrorAction SilentlyContinue
if ($uv) {
    Write-Host "[install] using uv"
    uv venv .venv
    uv pip install --python .venv\Scripts\python.exe ".[pdf]"
} else {
    Write-Host "[install] using python venv + pip"
    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install --upgrade pip --quiet
    .\.venv\Scripts\pip.exe install ".[pdf]"
}

Write-Host ""
Write-Host "[install] done. Configure your MCP client with:"
Write-Host "  command: $PSScriptRoot\.venv\Scripts\hy3-research-mcp.exe"
Write-Host "  env:     HY3_BASE_URL=http://127.0.0.1:8000/v1  (required)"
Write-Host "           SEARCH_API_KEY=<tavily-or-bocha-key>   (for search tools)"
Write-Host "See examples/ for ready-made client configs."
