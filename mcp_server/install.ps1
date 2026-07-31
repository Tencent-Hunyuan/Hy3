param(
    [string]$RuntimeDir = "",
    [switch]$Reinstall,
    [switch]$Uninstall,
    [switch]$Status
)

$ErrorActionPreference = "Stop"

$ServerDir = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $RuntimeDir) {
    $RuntimeDir = Join-Path (Split-Path -Parent $ServerDir) "hy3_mcp_runtime"
}

$VenvDir = Join-Path $RuntimeDir ".venv"
$PythonExe = Join-Path $VenvDir "Scripts\python.exe"
$EnvPath = Join-Path $ServerDir ".env"
$LegacyRuntimeDir = Join-Path (
    Split-Path -Parent (Split-Path -Parent $ServerDir)
) "hy3_mcp_runtime"
$ManagedRuntimeDirs = @($RuntimeDir, $LegacyRuntimeDir) | Select-Object -Unique
$ManagedPythonPaths = @(
    $ManagedRuntimeDirs | ForEach-Object {
        Join-Path $_ ".venv\Scripts\python.exe"
    }
)

$selectedActions = @($Reinstall, $Uninstall, $Status) | Where-Object { $_ }
if ($selectedActions.Count -gt 1) {
    throw "Use only one of -Reinstall, -Uninstall, or -Status."
}

function Assert-ManagedPath([string]$Path, [string]$ParentPath) {
    $resolvedParent = [System.IO.Path]::GetFullPath($ParentPath).TrimEnd(
        [System.IO.Path]::DirectorySeparatorChar,
        [System.IO.Path]::AltDirectorySeparatorChar
    )
    $resolvedPath = [System.IO.Path]::GetFullPath($Path)
    $parentPrefix = $resolvedParent + [System.IO.Path]::DirectorySeparatorChar
    if (
        $resolvedPath -ne $resolvedParent -and
        -not $resolvedPath.StartsWith(
            $parentPrefix,
            [System.StringComparison]::OrdinalIgnoreCase
        )
    ) {
        throw "Refusing to remove path outside managed runtime: $resolvedPath"
    }
}

function Remove-ManagedRuntime {
    if (Test-Path -LiteralPath $RuntimeDir) {
        Assert-ManagedPath -Path $RuntimeDir -ParentPath (Split-Path -Parent $ServerDir)
        Remove-Item -LiteralPath $RuntimeDir -Recurse -Force
    }
}

function Get-ManagedMcpProcesses {
    try {
        return @(
            Get-CimInstance Win32_Process -ErrorAction Stop |
                Where-Object {
                    $process = $_
                    $managedPathMatch = $ManagedPythonPaths -contains $process.ExecutablePath
                    $moduleMatch = (
                        $process.CommandLine -and
                        $process.CommandLine -match '(?i)(?:^|\s)-m\s+hy3_dev_mcp(?:\s|$)'
                    )
                    $managedPathMatch -or $moduleMatch -or
                    (
                        $process.CommandLine -and
                        (
                            $ManagedPythonPaths |
                                Where-Object {
                                    $path = $_
                                    $process.CommandLine -match [regex]::Escape($path)
                                }
                        )
                    )
                }
        )
    } catch {
        return @()
    }
}

function Assert-NoManagedMcpProcess {
    $processes = @(Get-ManagedMcpProcesses)
    if ($processes.Count -gt 0) {
        $ids = ($processes | ForEach-Object { $_.ProcessId }) -join ", "
        throw (
            "A managed MCP process is still running (PID: $ids). " +
            "Close the MCP client completely before reinstalling or uninstalling."
        )
    }
}

function Write-Status {
    $packagePath = ""
    if (Test-Path -LiteralPath $PythonExe) {
        $packagePath = (
            & $PythonExe -c "import hy3_dev_mcp; print(hy3_dev_mcp.__file__)" 2>$null |
                Select-Object -First 1
        )
    }
    $processes = @(Get-ManagedMcpProcesses)

    Write-Host "Hy3 Developer MCP Server status"
    Write-Host "  source:  $ServerDir"
    Write-Host "  runtime: $RuntimeDir"
    Write-Host "  python:  $PythonExe"
    Write-Host "  legacy runtime: $LegacyRuntimeDir"
    Write-Host "  venv:    $(Test-Path -LiteralPath $PythonExe)"
    Write-Host "  env:     $(Test-Path -LiteralPath $EnvPath)"
    $hy3Configured = $false
    if (Test-Path -LiteralPath $EnvPath) {
        $hy3Configured = [bool](
            Get-Content -LiteralPath $EnvPath |
                Where-Object { $_ -match '^HY3_API_KEY=.+' } |
                Select-Object -First 1
        )
    }
    Write-Host "  Hy3 configured: $hy3Configured"
    Write-Host "  package: $packagePath"
    Write-Host "  active managed processes: $($processes.Count)"
    if ($processes.Count -gt 0) {
        Write-Host "  process ids: $(($processes | ForEach-Object { $_.ProcessId }) -join ', ')"
    }
    if (
        $LegacyRuntimeDir -ne $RuntimeDir -and
        (Test-Path -LiteralPath $LegacyRuntimeDir)
    ) {
        Write-Warning (
            "A legacy runtime also exists at $LegacyRuntimeDir. " +
            "Do not use its Python path in the MCP client configuration."
        )
    }
}

if ($Status) {
    Write-Status
    exit 0
}

if ($Uninstall) {
    Assert-NoManagedMcpProcess
    Remove-ManagedRuntime
    if (Test-Path -LiteralPath $EnvPath) {
        Remove-Item -LiteralPath $EnvPath -Force
    }
    Write-Host "Hy3 Developer MCP Server runtime removed."
    Write-Host "Source files were not removed: $ServerDir"
    exit 0
}

if ($Reinstall) {
    Assert-NoManagedMcpProcess
    Remove-ManagedRuntime
}

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python was not found in PATH. Install Python 3.10+ first."
}

New-Item -ItemType Directory -Force -Path $RuntimeDir | Out-Null
if (-not (Test-Path -LiteralPath $PythonExe)) {
    python -m venv $VenvDir
}

& $PythonExe -m pip install --upgrade -e $ServerDir

Write-Host ""
Write-Host "Hy3 Developer MCP Server installed."
Write-Host ""
Write-Host "Set or replace Hy3 credentials when ready:"
Write-Host "  .\api_key.ps1"
Write-Host ""
Write-Host "MCP client stdio config:"
Write-Host "{"
Write-Host '  "mcpServers": {'
Write-Host '    "hy3-dev-mcp": {'
Write-Host "      `"command`": `"$($PythonExe -replace '\\', '\\')`","
Write-Host '      "args": ["-m", "hy3_dev_mcp"],'
Write-Host "      `"cwd`": `"$($ServerDir -replace '\\', '\\')`""
Write-Host '    }'
Write-Host '  }'
Write-Host "}"
