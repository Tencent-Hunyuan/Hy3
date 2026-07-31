# One-click install script for hy3-research-assistant-mcp (Windows PowerShell)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "==> Installing hy3-research-assistant-mcp ..."

if (Get-Command uv -ErrorAction SilentlyContinue) {
    uv pip install -e .
    Write-Host "==> Installed with uv. Run: hy3-research-assistant-mcp"
}
elseif (Get-Command pip -ErrorAction SilentlyContinue) {
    pip install -e .
    Write-Host "==> Installed with pip. Run: hy3-research-assistant-mcp"
}
else {
    Write-Error "Neither 'uv' nor 'pip' found. Install Python 3.10+ first."
}

if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
    Write-Host "==> Created .env from .env.example — edit HY3_API_KEY before use."
}

Write-Host ""
Write-Host "==> Quick start:"
Write-Host '    $env:HY3_BASE_URL="http://127.0.0.1:8000/v1"'
Write-Host '    $env:HY3_API_KEY="EMPTY"'
Write-Host '    $env:HY3_MODEL="hy3"'
Write-Host "    hy3-research-assistant-mcp"
Write-Host ""
Write-Host "==> Or copy configs\codebuddy.mcp.json to your project as .mcp.json"
Write-Host "==> Or merge configs\cursor.mcp.json into %USERPROFILE%\.cursor\mcp.json"
