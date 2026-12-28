"""Verifies Python, packages and the MediaPipe model. Does not use the camera."""
import platform
import sys
from importlib.metadata import version

import numpy as np

print("Python", sys.version.split()[0], platform.architecture()[0])
print("In virtual environment:", sys.prefix != sys.base_prefix)
for name in ("mediapipe", "opencv-contrib-python", "numpy", "PyAutoGUI", "PySide6"):
    print(f"{name}: {version(name)}")

from hand_tracking import HandTracker

tracker = HandTracker()
tracker.detect(np.zeros((480, 640, 3), dtype=np.uint8))
tracker.close()
print("MediaPipe model loaded and ran. OK")
