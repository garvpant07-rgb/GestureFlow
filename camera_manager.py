"""Opens, reads and releases the webcam."""
import sys

import cv2

import config


class CameraManager:
    def __init__(self, index=config.CAMERA_INDEX):
        backend = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY
        self.capture = cv2.VideoCapture(index, backend)
        if not self.capture.isOpened():
            self.capture.release()
            raise RuntimeError(
                f"Cannot open camera {index}. Close other camera apps and check "
                "Windows Settings > Privacy & security > Camera.")
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)

    def read(self):
        """Return a mirrored BGR frame, or None if the read failed."""
        ok, frame = self.capture.read()
        return cv2.flip(frame, 1) if ok else None

    def release(self):
        self.capture.release()
