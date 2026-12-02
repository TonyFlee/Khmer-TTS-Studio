# One-time setup: virtualenv, Python deps, frontend deps, model, .env
# Usage: powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1

[CmdletBinding()]
param(
    [switch]$SkipModel,
    [switch]$SkipFrontend
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "=== Khmer TTS Studio setup ===" -ForegroundColor Cyan
& "$PSScriptRoot\check-prerequisites.ps1"
if ($LASTEXITCODE -ne 0) {
    throw "Fix the missing prerequisites above, then run setup again."
}

if (-not (Test-Path "$root\.env")) {
    Copy-Item "$root\.env.example" "$root\.env"
    Write-Host "Created .env from .env.example" -ForegroundColor Green
} else {
    Write-Host ".env already exists; leaving it unchanged." -ForegroundColor DarkGray
}

$venvPython = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    Write-Host "Creating Python virtual environment..." -ForegroundColor Cyan
    & python -m venv "$root\.venv"
    if ($LASTEXITCODE -ne 0) { throw "Could not create the virtual environment." }
} else {
    Write-Host "Virtual environment already exists." -ForegroundColor DarkGray
}

Write-Host "Installing backend dependencies..." -ForegroundColor Cyan
& $venvPython -m pip install --upgrade pip --quiet
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed." }
& $venvPython -m pip install -r "$root\backend\requirements-dev.txt"
if ($LASTEXITCODE -ne 0) { throw "Backend dependency installation failed." }

if ($SkipModel) {
    Write-Host "Skipping model download (-SkipModel)." -ForegroundColor Yellow
} else {
    Write-Host "Downloading and validating the local Khmer model..." -ForegroundColor Cyan
    & $venvPython "$root\scripts\download_model.py"
    if ($LASTEXITCODE -ne 0) { throw "Model download or validation failed." }
}

if (-not $SkipFrontend) {
    if (-not (Test-Path "$root\frontend\package.json")) {
        throw "frontend/package.json is missing."
    }
    Write-Host "Installing frontend dependencies (npm install)..." -ForegroundColor Cyan
    Push-Location "$root\frontend"
    try {
        $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
        if (-not $npm) { $npm = Get-Command npm -ErrorAction SilentlyContinue }
        if (-not $npm) { throw "npm was not found." }
        & $npm.Source install
        if ($LASTEXITCODE -ne 0) { throw "npm install failed." }
    } finally {
        Pop-Location
    }
}

Write-Host ""
Write-Host "Setup complete." -ForegroundColor Green
Write-Host "Run both services:" -ForegroundColor Cyan
Write-Host "  powershell -ExecutionPolicy Bypass -File .\scripts\start-all.ps1"
Write-Host "Or separately:" -ForegroundColor Cyan
Write-Host "  .\scripts\start-backend.ps1"
Write-Host "  .\scripts\start-frontend.ps1"
