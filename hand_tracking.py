"""MediaPipe Tasks Hand Landmarker wrapper."""
import time

import cv2
import mediapipe as mp

import config

WRIST, INDEX_TIP = 0, 8
CONNECTIONS = (
    (0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12), (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (0, 17), (17, 18), (18, 19), (19, 20))


class HandTracker:
    def __init__(self):
        if not config.MODEL_PATH.exists():
            raise RuntimeError("Model missing. Run: python download_model.py")
        vision = mp.tasks.vision
        options = vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(
                model_asset_buffer=config.MODEL_PATH.read_bytes()),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=config.DETECTION_CONFIDENCE,
            min_hand_presence_confidence=config.PRESENCE_CONFIDENCE,
            min_tracking_confidence=config.TRACKING_CONFIDENCE)
        self.landmarker = vision.HandLandmarker.create_from_options(options)
        self.last_timestamp = -1

    def detect(self, frame):
        """Return 21 normalised landmarks, or None when no hand is visible."""
        image = mp.Image(image_format=mp.ImageFormat.SRGB,
                         data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        # VIDEO mode requires strictly increasing timestamps.
        timestamp = max(int(time.monotonic() * 1000), self.last_timestamp + 1)
        self.last_timestamp = timestamp
        result = self.landmarker.detect_for_video(image, timestamp)
        return result.hand_landmarks[0] if result.hand_landmarks else None

    @staticmethod
    def draw(frame, landmarks):
        height, width = frame.shape[:2]
        points = [(int(p.x * width), int(p.y * height)) for p in landmarks]
        for a, b in CONNECTIONS:
            cv2.line(frame, points[a], points[b], (200, 200, 200), 2)
        for i, point in enumerate(points):
            key = i in (WRIST, INDEX_TIP)
            cv2.circle(frame, point, 8 if key else 4,
                       (0, 200, 255) if key else (0, 255, 0), -1)

    def close(self):
        self.landmarker.close()
