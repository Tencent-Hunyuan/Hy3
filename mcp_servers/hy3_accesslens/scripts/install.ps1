param(
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
$PackageRoot = Split-Path -Parent $PSScriptRoot
Set-Location $PackageRoot

& $Python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install .

Write-Host "Hy3 AccessLens installed. MCP command:"
Write-Host "$PackageRoot\.venv\Scripts\python.exe -m hy3_accesslens"
