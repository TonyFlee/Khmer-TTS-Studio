# Checks the tools required by Khmer TTS Studio.
# Run from anywhere: powershell -ExecutionPolicy Bypass -File .\scripts\check-prerequisites.ps1

[CmdletBinding()]
param(
    [switch]$Quiet
)

$ErrorActionPreference = "Continue"
$failures = 0
$warnings = 0

function Write-Check {
    param([string]$Name, [string]$Status, [string]$Detail, [string]$Level = "ok")
    if ($Quiet -and $Level -eq "ok") { return }
    $color = switch ($Level) {
        "error" { "Red" }
        "warn" { "Yellow" }
        default { "Green" }
    }
    $label = "[$($Level.ToUpper().PadRight(5))]"
    Write-Host "$label $Name" -ForegroundColor $color -NoNewline
    if ($Detail) { Write-Host " - $Detail" } else { Write-Host "" }
}

Write-Host "Khmer TTS Studio - prerequisite check" -ForegroundColor Cyan
Write-Host ""

# Python 3.11-3.13 (3.12 recommended)
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    Write-Check "Python" "missing" "Install Python 3.12 from https://www.python.org/downloads/" "error"
    $failures++
} else {
    $pyVersion = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')" 2>$null
    $pyOk = $false
    try {
        $parts = $pyVersion.Split(".")
        $major = [int]$parts[0]; $minor = [int]$parts[1]
        $pyOk = ($major -eq 3 -and $minor -ge 11 -and $minor -le 13)
    } catch { $pyOk = $false }
    if ($pyOk) {
        $detail = "$pyVersion at $($python.Source)"
        if ($pyVersion -like "3.13*") { $detail += " (3.12 is recommended)" }
        Write-Check "Python" "ok" $detail
    } else {
        Write-Check "Python" "unsupported" "Found $pyVersion. Use Python 3.12." "error"
        $failures++
    }
}

# Node.js >= 20
$node = Get-Command node -ErrorAction SilentlyContinue
if (-not $node) {
    Write-Check "Node.js" "missing" "Install Node.js 20+ from https://nodejs.org/" "error"
    $failures++
} else {
    $nodeVersion = (& node --version 2>$null).Trim()
    $major = 0
    try { $major = [int](($nodeVersion.TrimStart("v").Split("."))[0]) } catch { $major = 0 }
    if ($major -ge 20) {
        Write-Check "Node.js" "ok" "$nodeVersion at $($node.Source)"
    } else {
        Write-Check "Node.js" "unsupported" "Found $nodeVersion. Install Node.js 20 or newer." "error"
        $failures++
    }
    $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if (-not $npm) { $npm = Get-Command npm -ErrorAction SilentlyContinue }
    if ($npm) { Write-Check "npm" "ok" $npm.Source } else { Write-Check "npm" "missing" "Reinstall Node.js." "error"; $failures++ }
}

# Git (recommended, not required to run)
$git = Get-Command git -ErrorAction SilentlyContinue
if ($git) {
    $gitVersion = (& git --version 2>$null).Trim()
    Write-Check "Git" "ok" $gitVersion
} else {
    Write-Check "Git" "missing" "Optional, but useful for version control." "warn"
    $warnings++
}

# FFmpeg (required for speed/pitch/volume and MP3)
$ffmpeg = Get-Command ffmpeg -ErrorAction SilentlyContinue
if ($ffmpeg) {
    $ffmpegVersion = ((& ffmpeg -version 2>$null) | Select-Object -First 1)
    Write-Check "FFmpeg" "ok" "$ffmpegVersion at $($ffmpeg.Source)"
} else {
    Write-Check "FFmpeg" "missing" "Required for audio effects/MP3. Install with: winget install Gyan.FFmpeg" "error"
    $failures++
}

# NVIDIA GPU (optional; CPU fallback is supported)
$nvidia = Get-Command nvidia-smi -ErrorAction SilentlyContinue
if ($nvidia) {
    $gpu = & nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader 2>$null
    if ($LASTEXITCODE -eq 0 -and $gpu) {
        Write-Check "NVIDIA GPU" "ok" (($gpu | Select-Object -First 1).Trim())
        Write-Host "         The default install uses CPU. The 110 MB local model fits comfortably in 4 GB VRAM if you later add onnxruntime-gpu." -ForegroundColor DarkGray
    } else {
        Write-Check "NVIDIA GPU" "unknown" "nvidia-smi exists but did not report a GPU." "warn"
        $warnings++
    }
} else {
    Write-Check "NVIDIA GPU" "not found" "Optional. The local engine runs on CPU." "warn"
    $warnings++
}

Write-Host ""
if ($failures -gt 0) {
    Write-Host "Prerequisites missing: $failures required tool(s)." -ForegroundColor Red
    exit 1
}
Write-Host "All required tools are available." -ForegroundColor Green
if ($warnings -gt 0) { Write-Host "$warnings optional warning(s)." -ForegroundColor Yellow }
Write-Host "Next: .\scripts\setup.ps1" -ForegroundColor Cyan
exit 0
