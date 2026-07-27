param(
    [string]$Python = 'python',
    [switch]$Dev
)

$ErrorActionPreference = 'Stop'
$serverRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvRoot = Join-Path $serverRoot '.venv'
$venvPython = Join-Path $venvRoot 'Scripts\python.exe'

if (-not (Test-Path -LiteralPath $venvPython)) {
    & $Python -m venv $venvRoot
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to create virtual environment (exit code $LASTEXITCODE)."
    }
}

& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) {
    throw "Failed to upgrade pip (exit code $LASTEXITCODE)."
}
if ($Dev) {
    & $venvPython -m pip install "$serverRoot[dev]"
} else {
    & $venvPython -m pip install $serverRoot
}
if ($LASTEXITCODE -ne 0) {
    $installError = "Failed to install hy3-mcp (exit code $LASTEXITCODE). " +
        "Disable the MCP server in Cursor/CodeBuddy and retry if hy3-mcp.exe is in use."
    throw $installError
}

$envPath = Join-Path $serverRoot '.env'
if (-not (Test-Path -LiteralPath $envPath)) {
    Copy-Item -LiteralPath (Join-Path $serverRoot '.env.example') -Destination $envPath
    Write-Host "Created $envPath. Add your HY3_API_KEY before starting a client." -ForegroundColor Yellow
}

& (Join-Path $venvRoot 'Scripts\hy3-mcp.exe') doctor
if ($LASTEXITCODE -ne 0) {
    throw "hy3-mcp doctor failed (exit code $LASTEXITCODE)."
}
Write-Host 'Hy3 MCP installed. Reload Cursor or VS Code, trust the server, and enable its tools.' -ForegroundColor Green
