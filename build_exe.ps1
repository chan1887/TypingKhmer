# Build a single portable Windows executable: dist\TypingKhmer.exe
$ErrorActionPreference = "Stop"

$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    throw "Virtual environment Python not found at $py"
}

& $py -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name "TypingKhmer" `
    --icon "assets\app_icon.ico" `
    --add-data "assets;assets" `
    --exclude-module "tkinter" `
    --exclude-module "unittest" `
    main.py

if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed with exit code $LASTEXITCODE"
}

Write-Host ""
Write-Host "Build complete! Portable exe:" -ForegroundColor Green
Get-Item "dist\TypingKhmer.exe" | Select-Object FullName, @{Name="SizeMB";Expression={[math]::Round($_.Length/1MB,1)}}
