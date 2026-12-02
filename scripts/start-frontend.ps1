# Start the Next.js frontend.
# Usage: powershell -ExecutionPolicy Bypass -File .\scripts\start-frontend.ps1 [-Port 3000] [-Production]

[CmdletBinding()]
param(
    [int]$Port = 3000,
    [switch]$Production
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path "$root\frontend\node_modules")) {
    throw "Frontend dependencies are missing. Run scripts\setup.ps1 first."
}

$npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
if (-not $npm) { $npm = Get-Command npm -ErrorAction SilentlyContinue }
if (-not $npm) { throw "npm was not found. Install Node.js 20+." }

Set-Location "$root\frontend"
Write-Host "Khmer TTS Studio web UI: http://localhost:$Port" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop." -ForegroundColor DarkGray

if ($Production) {
    if (-not (Test-Path "$root\frontend\.next")) {
        Write-Host "No production build found; building now..." -ForegroundColor Yellow
        & $npm.Source run build
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    & $npm.Source run start -- -p $Port
} else {
    & $npm.Source run dev -- -p $Port
}
exit $LASTEXITCODE
