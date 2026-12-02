# Start the FastAPI backend.
# Usage: powershell -ExecutionPolicy Bypass -File .\scripts\start-backend.ps1 [-Port 8000] [-Reload]

[CmdletBinding()]
param(
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 8000,
    [switch]$Reload
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "The virtual environment is missing. Run scripts\setup.ps1 first."
}

Set-Location "$root\backend"
$arguments = @("-m", "uvicorn", "app.main:app", "--host", $BindHost, "--port", "$Port")
if ($Reload) { $arguments += "--reload" }

Write-Host "Khmer TTS Studio API: http://${BindHost}:$Port" -ForegroundColor Cyan
Write-Host "Swagger docs:         http://${BindHost}:$Port/docs" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop." -ForegroundColor DarkGray
& $python @arguments
exit $LASTEXITCODE
