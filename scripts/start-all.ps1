# Start backend and frontend together with one command.
# Usage: powershell -ExecutionPolicy Bypass -File .\scripts\start-all.ps1 [-BackendPort 8000] [-FrontendPort 3000] [-NoBrowser]

[CmdletBinding()]
param(
    [int]$BackendPort = 8000,
    [int]$FrontendPort = 3000,
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "The virtual environment is missing. Run scripts\setup.ps1 first."
}
if (-not (Test-Path "$root\frontend\node_modules")) {
    throw "Frontend dependencies are missing. Run scripts\setup.ps1 first."
}

$logDir = Join-Path $root "logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$stdoutLog = Join-Path $logDir "backend.out.log"
$stderrLog = Join-Path $logDir "backend.err.log"

Write-Host "Starting backend on port $BackendPort..." -ForegroundColor Cyan
$backend = Start-Process -FilePath $python `
    -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$BackendPort") `
    -WorkingDirectory "$root\backend" `
    -PassThru `
    -WindowStyle Hidden `
    -RedirectStandardOutput $stdoutLog `
    -RedirectStandardError $stderrLog

$backendReady = $false
try {
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        if ($backend.HasExited) { break }
        try {
            $health = Invoke-RestMethod -Uri "http://127.0.0.1:$BackendPort/health" -TimeoutSec 2
            if ($health.status) {
                $backendReady = $true
                break
            }
        } catch {
            Start-Sleep -Milliseconds 500
        }
    }

    if (-not $backendReady) {
        Write-Host "Backend did not become healthy. Recent error output:" -ForegroundColor Red
        if (Test-Path $stderrLog) { Get-Content $stderrLog -Tail 30 }
        throw "Backend failed to start."
    }

    Write-Host "Backend ready: http://127.0.0.1:$BackendPort/docs" -ForegroundColor Green
    if ($health.offline_ready) {
        Write-Host "Local model and FFmpeg are ready for offline generation." -ForegroundColor Green
    } else {
        Write-Host "Warning: local model or FFmpeg is not ready. Run scripts\download-model.ps1 and check FFmpeg." -ForegroundColor Yellow
    }

    if (-not $NoBrowser) {
        Start-Process "http://localhost:$FrontendPort" | Out-Null
    }

    Write-Host "Starting frontend on port $FrontendPort..." -ForegroundColor Cyan
    & "$PSScriptRoot\start-frontend.ps1" -Port $FrontendPort
}
finally {
    if ($backend -and -not $backend.HasExited) {
        Write-Host "Stopping backend..." -ForegroundColor DarkGray
        Stop-Process -Id $backend.Id -Force -ErrorAction SilentlyContinue
    }
}
