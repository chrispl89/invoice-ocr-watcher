# Install Invoice OCR Watcher as Windows Service (NSSM)
# Requires NSSM (Non-Sucking Service Manager)

param(
    [string]$ServiceName = "Invoice-OCR-Watcher",
    [string]$ProjectPath = $PSScriptRoot
)

Write-Host "========================================" -ForegroundColor Cyan
Write-Host " Install Invoice OCR Watcher as Service" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check administrator rights
$currentPrincipal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $currentPrincipal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Host "[ERROR] This script requires administrator rights!" -ForegroundColor Red
    Write-Host "Run PowerShell as Administrator and try again." -ForegroundColor Yellow
    pause
    exit 1
}

# Paths
$PythonExe = Join-Path $ProjectPath ".venv\Scripts\python.exe"
$WatcherScript = Join-Path $ProjectPath "watcher.py"
$NSSMPath = "nssm.exe"

# Check if Python exists
if (-not (Test-Path $PythonExe)) {
    Write-Host "[ERROR] Python not found in: $PythonExe" -ForegroundColor Red
    Write-Host "Make sure virtual environment is installed." -ForegroundColor Yellow
    pause
    exit 1
}

# Check if NSSM is installed
$nssmInstalled = Get-Command nssm -ErrorAction SilentlyContinue
if (-not $nssmInstalled) {
    Write-Host "[INFO] NSSM is not installed." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Download NSSM from: https://nssm.cc/download" -ForegroundColor Cyan
    Write-Host "Or install via chocolatey: choco install nssm" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "After installation, run this script again." -ForegroundColor Yellow
    pause
    exit 1
}

Write-Host "[INFO] Installing service: $ServiceName" -ForegroundColor Green

# Remove service if it already exists
$existingService = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
if ($existingService) {
    Write-Host "[INFO] Removing existing service..." -ForegroundColor Yellow
    nssm stop $ServiceName
    nssm remove $ServiceName confirm
}

# Install service
nssm install $ServiceName $PythonExe $WatcherScript

# Service configuration
nssm set $ServiceName AppDirectory $ProjectPath
nssm set $ServiceName DisplayName "Invoice OCR - Automatic Processing"
nssm set $ServiceName Description "Automatic recognition and data extraction from PDF/JPG invoices"
nssm set $ServiceName Start SERVICE_AUTO_START
nssm set $ServiceName AppStdout (Join-Path $ProjectPath "watcher_service.log")
nssm set $ServiceName AppStderr (Join-Path $ProjectPath "watcher_service_error.log")
nssm set $ServiceName AppRotateFiles 1
nssm set $ServiceName AppRotateBytes 1048576

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "Service installed successfully!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "To start the service:" -ForegroundColor Cyan
Write-Host "  nssm start $ServiceName" -ForegroundColor White
Write-Host ""
Write-Host "To stop the service:" -ForegroundColor Cyan
Write-Host "  nssm stop $ServiceName" -ForegroundColor White
Write-Host ""
Write-Host "To check status:" -ForegroundColor Cyan
Write-Host "  nssm status $ServiceName" -ForegroundColor White
Write-Host ""
Write-Host "Service logs:" -ForegroundColor Cyan
Write-Host "  $ProjectPath\watcher_service.log" -ForegroundColor White
Write-Host ""

pause
