# GestureFlow v1.0.0

First public release of **GestureFlow** — a free, open-source (`GPL-3.0-or-later`), privacy-focused Windows desktop utility that turns natural hand gestures into continuous system-wide scrolling using only a standard webcam.

## Downloads

| Artifact | Best for |
|:---|:---|
| `GestureFlow-Setup-v1.0.0.exe` | Standard Windows installation (per-user, no admin required, Start Menu & optional Desktop shortcut, clean uninstaller & upgrades) |
| `GestureFlow-v1.0.0-win64-portable.zip` | Portable use — extract anywhere and run `GestureFlow.exe` (keep `_internal\` alongside the executable) |
| `SHA256SUMS.txt` | Verify integrity of downloaded files |

No separate Python installation is required.

> **Unsigned installer / Windows SmartScreen warning:** This initial release is **unsigned** (no commercial code-signing certificate). Windows SmartScreen may display an *"Unknown publisher"* warning when running the installer or executable. Always verify the SHA-256 checksum against `SHA256SUMS.txt` before clicking **More info → Run anyway**.

## What's Included in v1.0.0

- **Native Dark Desktop UI (PySide6):** Minimal graphite interface with restrained violet accents, native Windows dark title bar, animated live status orb, and custom GestureFlow icon.
- **Preserved Gesture Engine:** Real-time local MediaPipe 21-point hand tracking with continuous wheel scrolling:
  - **Index finger only:** Scroll up
  - **Thumb only:** Scroll down
  - **Any other gesture or tracking loss:** Stop immediately
- **Live Speed Control (1–10):** Precision slider matching the prototype's 50%–1000% speed curve with live ticks/sec readout.
- **Privacy First:** Always-visible camera activity indicator (`Camera on` / `Camera off`). All video processing runs strictly locally on your computer with no recording or uploads, and the camera is released whenever recognition and preview are off.
- **Optional Camera Preview:** Hidden by default; expandable drawer renders mirrored local hand landmarks without scrolling when paused.
- **System Tray & Minimize to Tray:** Live status badge, tray menu controls (start/pause/resume, preview toggle, speed submenu, open, explicit quit), and optional close-to-tray behavior.
- **Global Shortcuts:** `Ctrl+Alt+G` toggles start/pause/resume; `Ctrl+Alt+Q` quits cleanly from any application.
- **Emergency Fail-Safe:** Move your mouse cursor to any screen corner to stop scrolling immediately and release the camera.
- **Persistent Settings:** Preferences survive restarts per-user via Windows Registry (`HKCU\Software\GestureFlow`).
- **Lean Packaging:** Packaged in PyInstaller `--onedir` mode with unused Qt Virtual Keyboard components removed so dynamically linked libraries remain replaceable inside `_internal\`.

## License & Corresponding Source

GestureFlow is licensed under the **GNU General Public License v3.0 or later (`GPL-3.0-or-later`)**.

Both the installer and portable ZIP bundle:
- `LICENSE` (full GPL-3.0-or-later text)
- `THIRD_PARTY_NOTICES.txt` (complete notices, upstream links, and written source offer)
- `licenses\` (full texts for `GPL-3.0`, `LGPL-3.0`, `LGPL-2.1`, `Apache-2.0`, `MPL-2.0`, OpenCV third-party notices incl. FFmpeg, MediaPipe, PyInstaller Bootloader Exception, and Inno Setup License)

Corresponding source code:
- **GestureFlow v1.0.0:** `https://github.com/garvpant07-rgb/GestureFlow/tree/v1.0.0`
- **Qt / PySide6 / shiboken6 `6.12.1`:** `https://download.qt.io/official_releases/QtForPython/pyside6/` and `https://download.qt.io/official_releases/qt/`
- **MediaPipe `1.4.0` & `hand_landmarker.task` (Apache-2.0):** `https://github.com/google-ai-edge/mediapipe`
- **OpenCV (`opencv-contrib-python 5.1.0.95`) & FFmpeg (LGPL-2.1):** `https://github.com/opencv/opencv`, `https://github.com/opencv/opencv-python`, `https://ffmpeg.org/download.html`
- **MouseInfo (`GPL-3.0-or-later`):** `https://github.com/asweigart/mouseinfo`
- **certifi (`MPL-2.0`):** `https://github.com/certifi/python-certifi`

Written offer: corresponding source code for GestureFlow and its copyleft components will remain available for at least three (3) years from distribution via GitHub Issues: `https://github.com/garvpant07-rgb/GestureFlow/issues`.

## Verify Checksums (PowerShell)

```powershell
Get-FileHash .\GestureFlow-Setup-v1.0.0.exe -Algorithm SHA256
Get-FileHash .\GestureFlow-v1.0.0-win64-portable.zip -Algorithm SHA256
```

Compare the output against `SHA256SUMS.txt`.

## Compatibility & Testing Scope

- **Verified on:** Windows 11 x64 (`10.0.26300`) — PyInstaller build, Inno Setup silent install (per-user, no admin), installed app launch, uninstallation, and 22 automated unit/UI integration tests.
- **Not yet tested on physical hardware / clean VMs:**
  - Windows 10 x64 (2004+)
  - Fresh Windows machines without developer tools or VC++ redistributables
  - External USB webcams, varied lighting conditions, and multi-monitor mixed-DPI setups
  - Interactive installer wizard click-through and live in-place upgrade from a prior release

Performance depends on webcam frame rate, lighting, and CPU speed.

## Upgrading & Uninstalling

- **Future upgrades:** Run a newer `GestureFlow-Setup-v*.exe` directly over an existing installation; a stable `AppId` replaces binaries cleanly while preserving your settings.
- **Uninstall:** Use **Windows Settings → Apps → Installed apps → GestureFlow → Uninstall**.

## Feedback & Issues

Report bugs or share feedback at [GitHub Issues](https://github.com/garvpant07-rgb/GestureFlow/issues).
