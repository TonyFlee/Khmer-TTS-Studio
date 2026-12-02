# Download and validate the offline Khmer TTS model.
# Usage: powershell -ExecutionPolicy Bypass -File .\scripts\download-model.ps1 [-Force]

[CmdletBinding()]
param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $root ".venv\Scripts\python.exe"
if (Test-Path $venvPython) {
    $python = $venvPython
} else {
    $python = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (-not $python) { throw "Python was not found. Run scripts\setup.ps1 first." }
    Write-Host "Warning: .venv not found; using system Python." -ForegroundColor Yellow
}

$arguments = @((Join-Path $root "scripts\download_model.py"))
if ($Force) { $arguments += "--force" }
& $python @arguments
exit $LASTEXITCODE
