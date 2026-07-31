param(
    [string]$Hy3ApiKey = "",
    [string]$Hy3BaseUrl = "https://tokenhub.tencentmaas.com/v1",
    [string]$Hy3Model = "hy3",
    [string]$Hy3WebSearchModel = ""
)

$ErrorActionPreference = "Stop"
$ServerDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$EnvPath = Join-Path $ServerDir ".env"

function Read-SecretValue([string]$Prompt) {
    $secureValue = Read-Host $Prompt -AsSecureString
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureValue)
    try {
        return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    }
}

$existing = @{}
if (Test-Path -LiteralPath $EnvPath) {
    foreach ($line in Get-Content -LiteralPath $EnvPath) {
        if ($line -match '^([^#=\s]+)=(.*)$') {
            $existing[$Matches[1]] = $Matches[2]
        }
    }
}

if (-not $Hy3ApiKey) {
    $Hy3ApiKey = Read-SecretValue "Enter HY3_API_KEY from Tencent TokenHub"
}
if (-not $Hy3ApiKey) {
    throw "HY3_API_KEY is required."
}
if (-not $Hy3WebSearchModel) { $Hy3WebSearchModel = $Hy3Model }

$existing["HY3_API_KEY"] = $Hy3ApiKey
$existing["HY3_BASE_URL"] = $Hy3BaseUrl
$existing["HY3_MODEL"] = $Hy3Model
$existing["HY3_WEB_SEARCH_MODEL"] = $Hy3WebSearchModel
$existing.Remove("TAVILY_API_KEY")

$orderedKeys = @(
    "HY3_API_KEY",
    "HY3_BASE_URL",
    "HY3_MODEL",
    "HY3_WEB_SEARCH_MODEL"
)
$lines = foreach ($key in $orderedKeys) {
    if ($existing.ContainsKey($key) -and $existing[$key]) {
        "$key=$($existing[$key])"
    }
}
Set-Content -LiteralPath $EnvPath -Value $lines -Encoding UTF8
Write-Host "Hy3 credentials were written to: $EnvPath"
