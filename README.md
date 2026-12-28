# GestureFlow

![GestureFlow](https://capsule-render.vercel.app/api?type=waving&color=0:101218,100:635BFF&height=220&section=header&text=GestureFlow&fontSize=65&fontColor=FFFFFF&animation=fadeIn&fontAlignY=38&desc=Control%20Without%20Contact&descAlignY=60&descSize=20)

**An intelligent, touchless scrolling system powered by real-time computer vision.**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-27338e?style=for-the-badge&logo=opencv&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0097A7?style=for-the-badge)
![Windows](https://img.shields.io/badge/Windows-0078D4?style=for-the-badge&logo=windows&logoColor=white)
![Status](https://img.shields.io/badge/Status-Active_Development-22C55E?style=for-the-badge)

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

Hand tracking is performed locally on the device. The application does not require cloud-based video processing during normal operation.

## System Architecture

```mermaid
flowchart TD
    A[Webcam Input] --> B[OpenCV Frame Processing]
    B --> C[MediaPipe Hand Tracking]
    C --> D[21 Hand Landmarks]
    D --> E[Gesture Recognition Engine]
    E --> F{Valid Gesture?}
    F -->|Index Finger| G[Scroll Up]
    F -->|Thumb| H[Scroll Down]
    F -->|Neutral or Tracking Lost| I[Stop Scrolling]
    J[Live Speed Controller] --> K[Mouse Wheel Engine]
    G --> K
    H --> K
    K --> L[Windows Applications]
```

## Technology Stack

| Technology | Purpose |
|:---|:---|
| Python | Core application logic |
| OpenCV | Webcam capture and frame processing |
| MediaPipe | Real-time hand landmark detection |
| PyAutoGUI | System-wide scrolling automation |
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

### Prerequisites

- Windows computer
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

### Launch GestureFlow

```bash
python prototype.py
```

Press `Ctrl + Alt + G` to activate gesture-controlled scrolling.

## Project Structure

```text
GestureFlow/
├── prototype.py
├── camera_manager.py
├── hand_tracking.py
├── scroll_controller.py
├── hotkeys.py
├── config.py
├── download_model.py
├── check_env.py
├── test_scroll.py
├── requirements.txt
├── UI_BRIEF.md
├── README.md
└── .gitignore
```

## Testing

Run the automated gesture recognition and scrolling tests:

```bash
python -m unittest -v test_scroll
```

The testing workflow includes simulated gesture inputs, speed control, ambiguous gesture rejection and scrolling termination.

Actual performance may vary depending on webcam quality, lighting conditions, processing speed and operating system settings.

## Development Roadmap

- [x] Real-time webcam integration
- [x] MediaPipe hand landmark tracking
- [x] Continuous finger-pose scrolling
- [x] Adjustable scrolling speed
- [x] Global keyboard shortcuts
- [x] Automated gesture tests
- [ ] Premium native desktop interface
- [ ] Background system tray operation
- [ ] Persistent user preferences
- [ ] Custom gesture mapping
- [ ] Windows executable and installer
- [ ] Cross-platform compatibility

## Vision

GestureFlow represents an exploration of the future of human-computer interaction, where technology adapts to natural human behaviour rather than requiring users to adapt to traditional input devices.

The long-term goal is to evolve GestureFlow into a lightweight, reliable and customizable gesture-control utility for everyday computing.

## Contributing

Suggestions, bug reports and contributions are welcome.

If you encounter an issue or have an idea for improving gesture recognition, performance or accessibility, feel free to open an issue in the repository.

## Developer

**Garv Pant**

B.Tech Computer Science & Engineering — Artificial Intelligence  
Bennett University

[![GitHub](https://img.shields.io/badge/GitHub-garvpant07--rgb-181717?style=for-the-badge&logo=github)](https://github.com/garvpant07-rgb)

---

**GestureFlow — A more natural way to interact with technology.**

![Footer](https://capsule-render.vercel.app/api?type=waving&color=0:101218,100:635BFF&height=100&section=footer)

