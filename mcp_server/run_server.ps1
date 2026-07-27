$ErrorActionPreference = 'Stop'

$serverRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $serverRoot

$installedCommand = Join-Path $serverRoot '.venv\Scripts\hy3-mcp.exe'
if (Test-Path -LiteralPath $installedCommand) {
    & $installedCommand serve
    exit $LASTEXITCODE
}

$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCommand) {
    throw 'Python was not found. Run .\install.ps1 first.'
}

$env:PYTHONPATH = Join-Path $serverRoot 'src'
& $pythonCommand.Source -m hy3_mcp serve
exit $LASTEXITCODE
