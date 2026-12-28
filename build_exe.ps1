# Build the standalone Windows desktop executable for GestureFlow using PyInstaller.
# Usage: .\build_exe.ps1
param(
    [switch]$Clean
)

$ErrorActionPreference = "Stop"

$Python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    throw "Virtual environment not found at $Python. Create it and run: pip install -r requirements-build.txt"
}

if (-not (Test-Path (Join-Path $PSScriptRoot "assets\hand_landmarker.task"))) {
    throw "MediaPipe model missing at assets\hand_landmarker.task. Run: .\.venv\Scripts\python.exe download_model.py"
}

if (-not (Test-Path (Join-Path $PSScriptRoot "assets\gestureflow.ico"))) {
    Write-Host "Generating custom GestureFlow icon assets..." -ForegroundColor Cyan
    & $Python -c "from pathlib import Path; from PySide6.QtGui import QGuiApplication; import sys; app = QGuiApplication(sys.argv); from gestureflow.icons import export_icon_assets; export_icon_assets(Path('assets'))"
}

$Args = @(
    "-m", "PyInstaller",
    "--noconfirm",
    "--windowed",
    "--onedir",
    "--name", "GestureFlow",
    "--icon", "assets\gestureflow.ico",
    "--add-data", "assets\hand_landmarker.task;assets",
    "--add-data", "assets\gestureflow.ico;assets",
    "--add-data", "assets\gestureflow.png;assets",
    "--collect-all", "mediapipe",
    "--hidden-import", "cv2",
    "--hidden-import", "pyautogui",
    "--exclude-module", "PySide6.QtWebEngineCore",
    "--exclude-module", "PySide6.QtWebEngineWidgets",
    "--exclude-module", "PySide6.QtWebEngineQuick",
    "--exclude-module", "PySide6.QtPdf",
    "--exclude-module", "PySide6.QtPdfWidgets",
    "--exclude-module", "PySide6.Qt3DCore",
    "--exclude-module", "PySide6.Qt3DRender",
    "--exclude-module", "PySide6.QtVirtualKeyboard",
    "--exclude-module", "PySide6.QtQuick",
    "--exclude-module", "PySide6.QtQml",
    "app.py"
)

if ($Clean) {
    $Args = @("-m", "PyInstaller", "--clean") + $Args[2..($Args.Length - 1)]
}

Write-Host "Building GestureFlow Windows executable..." -ForegroundColor Cyan
& $Python @Args
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed with exit code $LASTEXITCODE"
}

$ExePath = Join-Path $PSScriptRoot "dist\GestureFlow\GestureFlow.exe"
if (-not (Test-Path $ExePath)) {
    throw "Expected executable not found at $ExePath"
}

# Remove unused Qt Virtual Keyboard binaries/plugins pulled in transitively by PySide6 hooks.
$InternalPySide = Join-Path $PSScriptRoot "dist\GestureFlow\_internal\PySide6"
if (Test-Path $InternalPySide) {
    $VkItems = Get-ChildItem -Path $InternalPySide -Recurse -ErrorAction SilentlyContinue | Where-Object {
        $_.Name -match "VirtualKeyboard|qtvirtualkeyboard"
    }
    foreach ($item in $VkItems) {
        Remove-Item -Path $item.FullName -Recurse -Force -ErrorAction SilentlyContinue
        Write-Host "Removed unused Qt Virtual Keyboard component: $($item.Name)" -ForegroundColor Yellow
    }
}

Write-Host "Build complete: $ExePath" -ForegroundColor Green
