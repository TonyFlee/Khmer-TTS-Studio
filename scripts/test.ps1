# Run backend tests and optionally a production frontend build.
# Usage: powershell -ExecutionPolicy Bypass -File .\scripts\test.ps1 [-SkipFrontend]

[CmdletBinding()]
param(
    [switch]$SkipFrontend
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "The virtual environment is missing. Run scripts\setup.ps1 first."
}

Push-Location "$root\backend"
try {
    Write-Host "=== Backend tests ===" -ForegroundColor Cyan
    & $python -m pytest -q
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally {
    Pop-Location
}

if (-not $SkipFrontend) {
    Push-Location "$root\frontend"
    try {
        Write-Host "=== Frontend production build ===" -ForegroundColor Cyan
        $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
        if (-not $npm) { $npm = Get-Command npm -ErrorAction SilentlyContinue }
        & $npm.Source run build
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    } finally {
        Pop-Location
    }
}

Write-Host "All checks passed." -ForegroundColor Green
