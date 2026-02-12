# Wispr Local - Windows Installation Script
# Run as Administrator: Right-click PowerShell -> Run as Administrator
# Then: Set-ExecutionPolicy Bypass -Scope Process; .\install.ps1

$ErrorActionPreference = "Stop"
$WisprDir = Split-Path -Parent $PSScriptRoot
$VenvDir = Join-Path $WisprDir ".venv"
$StartMenuDir = [Environment]::GetFolderPath("StartMenu") + "\Programs"

Write-Host "Installing Wispr Local..." -ForegroundColor Cyan

# Check Python
$Python = Get-Command python -ErrorAction SilentlyContinue
if (-not $Python) {
    Write-Host "ERROR: Python not found. Please install Python 3.10+ from python.org" -ForegroundColor Red
    exit 1
}

$PythonVersion = python --version 2>&1
Write-Host "Found: $PythonVersion"

# Create virtual environment
if (-not (Test-Path $VenvDir)) {
    Write-Host "Creating virtual environment..."
    python -m venv $VenvDir
}

# Activate and install dependencies
Write-Host "Installing dependencies..."
& "$VenvDir\Scripts\pip.exe" install --upgrade pip
& "$VenvDir\Scripts\pip.exe" install faster-whisper sounddevice numpy scipy keyboard pystray pillow

# Create start script
$RunScript = @"
@echo off
cd /d "%~dp0"
set PATH=%~dp0cuda-libs;%PATH%
call .venv\Scripts\activate.bat
python wispr_windows.py %*
"@
$RunScript | Out-File -FilePath (Join-Path $WisprDir "wispr.bat") -Encoding ASCII

# Create shortcut in Start Menu
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("$StartMenuDir\Wispr.lnk")
$Shortcut.TargetPath = Join-Path $WisprDir "wispr.bat"
$Shortcut.WorkingDirectory = $WisprDir
$Shortcut.IconLocation = Join-Path $WisprDir "icons\wispr-256.png"
$Shortcut.Description = "Voice transcription with Whisper"
$Shortcut.Save()

Write-Host ""
Write-Host "Installation complete!" -ForegroundColor Green
Write-Host ""
Write-Host "To start Wispr:"
Write-Host "  - Search 'Wispr' in Start Menu, or"
Write-Host "  - Run: .\wispr.bat"
Write-Host ""
Write-Host "Hotkey: Ctrl+Alt+Space (Windows version)"
Write-Host ""

# CUDA note
Write-Host "NOTE: For GPU acceleration, install CUDA Toolkit from nvidia.com" -ForegroundColor Yellow
Write-Host "      and copy cublas64_*.dll, cudart64_*.dll to cuda-libs\" -ForegroundColor Yellow
