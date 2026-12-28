# Build all GestureFlow v1.0.0 Windows release artifacts:
#   - release\GestureFlow-Setup-v1.0.0.exe
#   - release\GestureFlow-v1.0.0-win64-portable.zip
#   - release\SHA256SUMS.txt (plus per-artifact .sha256 files)
#
# Usage:
#   .\build_release.ps1
#   .\build_release.ps1 -RebuildApp
param(
    [switch]$RebuildApp,
    [string]$Version = "1.0.0"
)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$DistDir = Join-Path $Root "dist\GestureFlow"
$ReleaseDir = Join-Path $Root "release"

if (-not (Test-Path $Python)) {
    throw "Virtual environment not found at $Python"
}

if ($RebuildApp -or -not (Test-Path (Join-Path $DistDir "GestureFlow.exe"))) {
    Write-Host "Building PyInstaller distribution..." -ForegroundColor Cyan
    & (Join-Path $Root "build_exe.ps1") -Clean
}

# Locate Inno Setup compiler
$IsccCandidates = @(
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles}\Inno Setup 6\ISCC.exe",
    "${env:LOCALAPPDATA}\Programs\Inno Setup 6\ISCC.exe"
)
$Iscc = $IsccCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Iscc) {
    $cmd = Get-Command "ISCC.exe" -ErrorAction SilentlyContinue
    if ($cmd) { $Iscc = $cmd.Source }
}
if (-not $Iscc) {
    throw "Inno Setup 6 (ISCC.exe) not found. Install it via: winget install --id JRSoftware.InnoSetup"
}

Write-Host "Generating third-party license notices..." -ForegroundColor Cyan
& $Python (Join-Path $Root "scripts\generate_notices.py")
if ($LASTEXITCODE -ne 0) { throw "Failed to generate THIRD_PARTY_NOTICES.txt" }

Write-Host "Generating installer wizard artwork..." -ForegroundColor Cyan
& $Python (Join-Path $Root "scripts\generate_wizard_art.py")
if ($LASTEXITCODE -ne 0) { throw "Failed to generate wizard BMP artwork" }

New-Item -ItemType Directory -Path $ReleaseDir -Force | Out-Null

# 1. Build Inno Setup installer
Write-Host "Compiling Inno Setup installer with $Iscc..." -ForegroundColor Cyan
& $Iscc "/DMyAppVersion=$Version" (Join-Path $Root "installer\GestureFlow.iss")
if ($LASTEXITCODE -ne 0) { throw "Inno Setup compilation failed with exit code $LASTEXITCODE" }

$InstallerExe = Join-Path $ReleaseDir "GestureFlow-Setup-v$Version.exe"
if (-not (Test-Path $InstallerExe)) { throw "Installer missing: $InstallerExe" }

# 2. Build Portable ZIP distribution
Write-Host "Creating portable ZIP distribution..." -ForegroundColor Cyan
$StageRoot = Join-Path $Root "build\portable_stage"
$StageApp = Join-Path $StageRoot "GestureFlow-v$Version-win64-portable"
if (Test-Path $StageRoot) { Remove-Item $StageRoot -Recurse -Force }
New-Item -ItemType Directory -Path $StageApp -Force | Out-Null

Copy-Item (Join-Path $DistDir "*") $StageApp -Recurse -Force
Copy-Item (Join-Path $Root "LICENSE") $StageApp -Force
Copy-Item (Join-Path $Root "THIRD_PARTY_NOTICES.txt") $StageApp -Force
Copy-Item (Join-Path $Root "licenses") (Join-Path $StageApp "licenses") -Recurse -Force
Copy-Item (Join-Path $Root "README.md") $StageApp -Force

$PortableReadme = @"
GestureFlow v$Version — Portable Edition (Windows x64)
======================================================

License: GPL-3.0-or-later (see LICENSE, THIRD_PARTY_NOTICES.txt, and licenses\).

1. Extract this entire folder to any writable location (do NOT run from inside the ZIP).
2. Double-click GestureFlow.exe to launch.
3. No Python installation or administrator privileges required.

Shortcuts:
  Ctrl + Alt + G   Start / Pause / Resume gesture recognition
  Ctrl + Alt + Q   Quit GestureFlow

Emergency Fail-Safe:
  Move your mouse cursor to any screen corner to stop scrolling immediately.

Privacy:
  All video processing runs strictly locally on your computer. No video frames
  are recorded, saved, or uploaded. The camera is released whenever recognition
  and preview are off.

Corresponding Source & Notes:
  - Keep the `_internal` folder alongside `GestureFlow.exe` (required for
    runtime operation and LGPL-3.0 dynamic library replaceability).
  - Source code: https://github.com/garvpant07-rgb/GestureFlow/tree/v$Version
  - User preferences are stored per-user in HKCU\Software\GestureFlow.
  - See THIRD_PARTY_NOTICES.txt and the licenses\ folder for full license texts
    and upstream source links.
"@
Set-Content -Path (Join-Path $StageApp "PORTABLE_README.txt") -Value $PortableReadme -Encoding UTF8

$ZipPath = Join-Path $ReleaseDir "GestureFlow-v$Version-win64-portable.zip"
if (Test-Path $ZipPath) { Remove-Item $ZipPath -Force }
Compress-Archive -Path $StageApp -DestinationPath $ZipPath -CompressionLevel Optimal
Remove-Item $StageRoot -Recurse -Force

# 3. Generate SHA-256 checksums
Write-Host "Generating SHA-256 checksums..." -ForegroundColor Cyan
$SumLines = @()
foreach ($Artifact in @($InstallerExe, $ZipPath)) {
    $Hash = (Get-FileHash -Path $Artifact -Algorithm SHA256).Hash.ToLowerInvariant()
    $Name = Split-Path -Leaf $Artifact
    $Line = "$Hash  $Name"
    Set-Content -Path "$Artifact.sha256" -Value "$Line`n" -NoNewline -Encoding ASCII
    $SumLines += $Line
}
Set-Content -Path (Join-Path $ReleaseDir "SHA256SUMS.txt") -Value (($SumLines -join "`n") + "`n") -NoNewline -Encoding ASCII

Write-Host "`nRelease artifacts ready in ${ReleaseDir}:" -ForegroundColor Green
Get-ChildItem $ReleaseDir | Select-Object Name, @{Name="SizeMB";Expression={[math]::Round($_.Length / 1MB, 2)}} | Format-Table -AutoSize
