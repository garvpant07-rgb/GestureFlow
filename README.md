# GestureFlow

![GestureFlow](https://capsule-render.vercel.app/api?type=waving&color=0:101218,100:635BFF&height=220&section=header&text=GestureFlow&fontSize=65&fontColor=FFFFFF&animation=fadeIn&fontAlignY=38&desc=Control%20Without%20Contact&descAlignY=60&descSize=20)

**An intelligent, touchless scrolling system powered by real-time computer vision.**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-27338e?style=for-the-badge&logo=opencv&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0097A7?style=for-the-badge)
![Windows](https://img.shields.io/badge/Windows-0078D4?style=for-the-badge&logo=windows&logoColor=white)
![License](https://img.shields.io/badge/License-GPL--3.0--or--later-635BFF?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Desktop_App-22C55E?style=for-the-badge)

<p align="center">
  <a href="https://github.com/garvpant07-rgb/GestureFlow/releases/latest">
    <img src="https://img.shields.io/badge/Download%20for%20Windows-v1.0.0%20Installer%20(.exe)-7C6FF6?style=for-the-badge&logo=windows&logoColor=white" alt="Download GestureFlow for Windows" height="42" />
  </a>
  &nbsp;
  <a href="https://github.com/garvpant07-rgb/GestureFlow/releases/latest">
    <img src="https://img.shields.io/badge/Portable%20ZIP-win64-1F222C?style=for-the-badge&logo=windows&logoColor=white" alt="Download Portable ZIP" height="42" />
  </a>
</p>

<p align="center">
  <sub>Windows 10/11 x64 · No Python installation required · Free &amp; Open Source (GPL-3.0-or-later) · 100% local processing</sub>
</p>

---

## Overview

GestureFlow is a computer vision-powered desktop utility that transforms natural hand gestures into system-wide scrolling commands.

Using an ordinary webcam, GestureFlow detects and interprets hand landmarks in real time, allowing users to navigate documents, websites, digital textbooks and other scrollable applications without physically interacting with a mouse or touchpad.

The project combines computer vision, human-computer interaction and intelligent gesture recognition to explore a more natural way of interacting with computers.

## Why GestureFlow?

Traditional computer interaction relies heavily on physical input devices. While effective, these devices are not always convenient during prolonged reading sessions, presentations or hands-free activities.

GestureFlow was developed to explore a simple question:

**Can everyday computer navigation become more intuitive using nothing more than natural hand gestures?**

The project aims to:

- Reduce repetitive physical scrolling during extended reading sessions.
- Enable hands-free navigation using existing hardware.
- Explore alternative interaction methods for users with different accessibility needs.
- Demonstrate practical applications of real-time computer vision.
- Make gesture-based interaction accessible without expensive external sensors.

GestureFlow is an experimental interaction tool, not a medical or certified assistive device.

## Gesture Controls

| Gesture | Action | Behaviour |
|:---:|:---|:---|
| ☝️ | Scroll Up | Continuous upward scrolling |
| 👍 | Scroll Down | Continuous downward scrolling |
| ✊ | Stop | Immediately stops scrolling |
| ✋ | Neutral | No scrolling |
| No hand detected | Safety Stop | Automatically stops scrolling |

No repeated swiping or physical hand movement is required. Simply hold the appropriate gesture.

## Key Features

### Real-Time Hand Tracking

Uses MediaPipe's 21-point hand landmark detection system to identify finger positions and recognize intentional gestures.

### Continuous Gesture-Based Scrolling

Converts finger poses into continuous mouse-wheel commands, eliminating the need for repeated hand movements.

### Adjustable Scrolling Speed

A live 10-level speed control allows users to switch between precise document navigation and rapid scrolling.

### Intelligent Gesture Filtering

Gesture confirmation and ambiguous-pose rejection help reduce unintended scrolling and accidental direction changes.

### Global Keyboard Controls

GestureFlow can be paused or resumed without switching away from the current application.

| Shortcut | Function |
|:---|:---|
| Ctrl + Alt + G | Pause / Resume |
| Ctrl + Alt + Q | Exit application |

### Privacy-Focused Processing

Hand tracking is performed completely locally on your device. No video frames are recorded, saved, or uploaded. The webcam is released automatically whenever recognition and camera preview are off, and an always-visible privacy indicator shows when the camera is actively capturing.

### Native Windows Desktop Experience

- **Minimal Graphite Interface**: Dark graphite PySide6 UI with subtle violet accents, smooth animations, native Windows dark title bar, and custom GestureFlow icon.
- **Live Status & Animated Orb**: Real-time feedback for idle, confirming, scrolling up/down, tracking loss, and emergency stop states.
- **Optional Camera Preview**: Hidden by default; expandable drawer renders mirrored local hand landmarks with no scrolling when paused.
- **System Tray Integration**: Minimize to tray, check live status and camera activity from the tray icon badge, toggle recognition, switch scroll speed, or explicitly quit.
- **Persistent Settings**: Preferences (scroll speed, camera device index, close-to-tray behavior, launch minimized, preview on launch) persist automatically across restarts via `QSettings`.
- **Emergency Fail-Safe**: Flicking the cursor to any screen corner immediately triggers `PyAutoGUI` fail-safe stop, releases the camera, and displays an inline safety banner.

## System Architecture

```mermaid
flowchart TD
    UI[PySide6 Desktop UI & System Tray] -->|Controls / Settings| W[EngineWorker QThread]
    W -->|Owning Thread| HK[Global Hotkeys Ctrl+Alt+G / Q]
    W --> A[Webcam Input]
    A --> B[OpenCV Frame Processing]
    B --> C[MediaPipe Hand Tracking]
    C --> D[21 Hand Landmarks]
    D --> E[Gesture Recognition Engine]
    E --> F{Valid Gesture?}
    F -->|Index Finger| G[Scroll Up]
    F -->|Thumb| H[Scroll Down]
    F -->|Neutral or Tracking Lost| I[Stop Scrolling]
    J[Live Speed Controller 1-10] --> K[Mouse Wheel Engine]
    G --> K
    H --> K
    K --> L[Windows Applications]
```

## Technology Stack

| Technology | Purpose |
|:---|:---|
| Python | Core application logic |
| PySide6 | Native dark-themed desktop interface & system tray |
| OpenCV | Webcam capture and frame processing |
| MediaPipe | Real-time hand landmark detection |
| PyAutoGUI | System-wide scrolling automation & emergency fail-safe |
| PyInstaller | Standalone Windows executable packaging |
| Windows | Target operating system |
| Git & GitHub | Version control and collaboration |

## Practical Applications

| Use Case | Benefit |
|:---|:---|
| Digital textbooks | Hands-free reading and revision |
| Web browsing | Navigate long webpages naturally |
| Technical documentation | Scroll while working on other tasks |
| Presentations | Touchless document navigation |
| Accessibility exploration | Alternative computer interaction |
| Computer vision research | Experimentation with gesture-based interfaces |

## Installation

### Option 1: Windows Installer (Recommended)

Download `GestureFlow-Setup-v1.0.0.exe` from the [Releases](https://github.com/garvpant07-rgb/GestureFlow/releases) page and run it.

- Installs per-user in `%LOCALAPPDATA%\Programs\GestureFlow` (no administrator privileges required).
- Includes all dependencies and the local MediaPipe model — **no Python installation required**.
- Adds Start Menu integration, an optional Desktop shortcut, and a clean uninstaller.
- Supports in-place upgrades: running a newer installer preserves your saved settings.

> **SmartScreen note:** The v1.0.0 build is unsigned. Windows SmartScreen may show an *"Unknown publisher"* prompt on first run. Verify the checksum against `SHA256SUMS.txt` first.

### Option 2: Portable ZIP

Download `GestureFlow-v1.0.0-win64-portable.zip`, extract the entire folder to any writable location, and run `GestureFlow.exe`. Keep the `_internal` folder alongside the executable.

### Verify Download Integrity (SHA-256)

```powershell
Get-FileHash .\GestureFlow-Setup-v1.0.0.exe -Algorithm SHA256
Get-FileHash .\GestureFlow-v1.0.0-win64-portable.zip -Algorithm SHA256
```

Compare the hash against `SHA256SUMS.txt` included with the release.

### Supported Platforms

| Platform | Status |
|:---|:---|
| Windows 11 x64 | Verified (build, install, launch, uninstall, automated tests) |
| Windows 10 x64 (2004+) | Expected compatible (not yet tested on physical hardware) |
| macOS / Linux | Not yet supported (uses Windows global hotkeys) |

### Upgrading & Uninstalling

- **Upgrade:** Run a newer `GestureFlow-Setup-v*.exe` over your existing install.
- **Uninstall:** **Windows Settings → Apps → Installed apps → GestureFlow → Uninstall**.

---

## Development Setup (Run from Source)

### Prerequisites

- Windows 10/11 x64
- Python 3.13 or a compatible Python version
- Integrated or external webcam
- Git

### Clone the repository

```bash
git clone https://github.com/garvpant07-rgb/GestureFlow.git
cd GestureFlow
```

### Create a virtual environment

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Download the hand tracking model

```bash
python download_model.py
```

### Launch GestureFlow Desktop App

```bash
python app.py
```

### Launch Legacy Prototype (CLI / OpenCV fallback)

```bash
python prototype.py
```

Press `Ctrl + Alt + G` to start, pause, or resume gesture-controlled scrolling, or `Ctrl + Alt + Q` to quit cleanly.

## Building the Windows Release (PyInstaller + Inno Setup)

Install runtime and packaging dependencies:

```bash
python -m pip install -r requirements-build.txt
```

Build the PyInstaller executable (`dist\GestureFlow\GestureFlow.exe`):

```powershell
.\build_exe.ps1 -Clean
```

Build the full v1.0.0 release suite (Inno Setup installer, portable ZIP, third-party notices, and SHA-256 checksums) into `release\`:

```powershell
.\build_release.ps1
```

Requires [Inno Setup 6](https://jrsoftware.org/isinfo.php) (`winget install --id JRSoftware.InnoSetup`). See [RELEASE_NOTES_v1.0.0.md](RELEASE_NOTES_v1.0.0.md) for the release summary and [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt) for open-source and model license notices.

## Project Structure

```text
GestureFlow/
├── app.py                    # Desktop application entry point
├── gestureflow/              # PySide6 desktop app package
│   ├── __init__.py
│   ├── engine.py             # Off-UI-thread worker & hotkey ownership
│   ├── icons.py              # Custom vector app/tray/UI icons
│   ├── main_window.py        # Main window, preferences, tray integration
│   ├── settings.py           # Persistent QSettings store & speed levels
│   ├── theme.py              # Graphite/violet tokens, QSS, DWM dark bar
│   └── widgets.py            # Animated status orb, slider, switches, preview
├── assets/
│   ├── gestureflow.ico       # Custom multi-size Windows icon
│   ├── gestureflow.png       # Custom high-resolution app icon
│   └── hand_landmarker.task  # Local MediaPipe model (downloaded once)
├── prototype.py              # Preserved OpenCV fallback
├── camera_manager.py         # Webcam capture & cleanup
├── hand_tracking.py          # MediaPipe Tasks wrapper
├── scroll_controller.py      # Gesture classification & wheel controller
├── hotkeys.py                # Windows RegisterHotKey handler
├── config.py                 # Shared settings & PyInstaller path support
├── download_model.py         # One-time local model downloader
├── check_env.py              # Environment & MediaPipe verification
├── test_scroll.py            # Engine unit tests
├── test_app.py               # Desktop settings, worker & UI integration tests
├── build_exe.ps1             # PyInstaller Windows build script
├── requirements.txt          # Runtime dependencies
├── requirements-build.txt    # Runtime + PyInstaller build dependencies
├── UI_BRIEF.md
├── README.md
└── .gitignore
```

## Testing

Verify the Python environment and local MediaPipe model (does not open the camera):

```bash
python check_env.py
```

Run both the gesture engine tests and the desktop UI/worker integration tests:

```bash
python -m unittest -v test_scroll test_app
```

The testing workflow includes simulated gesture inputs, live speed control, ambiguous gesture rejection, tracking-loss termination, hotkey ownership, camera release, fail-safe handling, settings persistence, preview toggling, and icon asset verification.

Actual performance may vary depending on webcam quality, lighting conditions, processing speed and operating system settings.

## Development Roadmap

- [x] Real-time webcam integration
- [x] MediaPipe hand landmark tracking
- [x] Continuous finger-pose scrolling
- [x] Adjustable scrolling speed (1–10)
- [x] Global keyboard shortcuts
- [x] Automated gesture & UI integration tests
- [x] Premium native PySide6 desktop interface
- [x] Background system tray operation & minimize to tray
- [x] Persistent user preferences
- [x] Custom GestureFlow application icon
- [x] Windows executable packaging via PyInstaller
- [ ] Custom gesture mapping
- [ ] Cross-platform compatibility

## Vision

GestureFlow represents an exploration of the future of human-computer interaction, where technology adapts to natural human behaviour rather than requiring users to adapt to traditional input devices.

The long-term goal is to evolve GestureFlow into a lightweight, reliable and customizable gesture-control utility for everyday computing.

## Contributing

Suggestions, bug reports and contributions are welcome.

If you encounter an issue or have an idea for improving gesture recognition, performance or accessibility, feel free to open an issue in the repository.

## License

GestureFlow is free, open-source software licensed under the **GNU General Public License v3.0 or later (`GPL-3.0-or-later`)**.

- Project license: [LICENSE](LICENSE)
- Third-party & model notices (including Qt/PySide6 LGPL-3.0, MediaPipe/Hand Landmarker Apache-2.0, OpenCV/FFmpeg LGPL-2.1, MouseInfo GPL-3.0-or-later, certifi MPL-2.0, PyInstaller Bootloader Exception, and Inno Setup License): [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt)
- Full upstream license texts: [`licenses/`](licenses/)

Corresponding source code for GestureFlow is hosted in this repository. Upstream source links and the written source offer are documented in [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt).

## Developer

**Garv Pant**

B.Tech Computer Science & Engineering — Artificial Intelligence  
Bennett University

[![GitHub](https://img.shields.io/badge/GitHub-garvpant07--rgb-181717?style=for-the-badge&logo=github)](https://github.com/garvpant07-rgb)

---

**GestureFlow — A more natural way to interact with technology.**

![Footer](https://capsule-render.vercel.app/api?type=waving&color=0:101218,100:635BFF&height=100&section=footer)

