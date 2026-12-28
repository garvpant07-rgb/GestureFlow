# GestureFlow

Windows desktop gesture-controlled scrolling prototype. Uses MediaPipe and OpenCV locally, with no video recording in the existing code.

## Run on Windows (PowerShell)

Open this folder in VS Code or Antigravity. Python 3.13 was used in the original setup. Reuse the existing working virtual environment if available:

```powershell
& "$HOME\Downloads\GestureFlow-milestone1\GestureFlow\.venv\Scripts\Activate.ps1"
```

For a fresh setup instead:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copy the existing `assets/hand_landmarker.task` into this project's `assets` folder, or run `python download_model.py` once. Then:

```powershell
python -m unittest -v test_scroll
python prototype.py
```

Starts paused. Ctrl+Alt+G toggles tracking-based scrolling; Ctrl+Alt+Q exits. Move the mouse to a screen corner for PyAutoGUI's emergency fail-safe. Index only scrolls up; thumb only scrolls down; other poses or missing hand stop scrolling. Camera preview includes a live speed slider (1–10, up to 120 wheel notches/sec configured). Actual speed varies by application and frame rate.

## Project structure

- `prototype.py`: current OpenCV preview and runtime loop
- `scroll_controller.py`: pose classification and wheel scheduling
- `hand_tracking.py`: MediaPipe hand tracking
- `camera_manager.py`: camera capture
- `hotkeys.py`: Windows global shortcuts
- `config.py`: camera and model settings
- `download_model.py`: model setup
- `test_scroll.py`: simulated pose and speed tests
- `check_env.py`: environment diagnostic
- `UI_BRIEF.md`: handoff for a future desktop UI

The current app is a Python prototype, not a packaged EXE. Windows webcam and hotkeys require live testing. Virtual environments and model binaries are excluded from Git; the model can be downloaded using the included script. Review third-party licenses before distributing binaries.
