"""Off-UI-thread gesture recognition engine wrapping the existing GestureFlow modules."""
from __future__ import annotations

import threading
import time
from typing import Any, Callable

from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage

from gestureflow.settings import clamp_speed_level, level_to_speed
from scroll_controller import ScrollController

# Landmark skeleton connections matching hand_tracking.CONNECTIONS.
HAND_CONNECTIONS = (
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (0, 17), (17, 18), (18, 19), (19, 20),
)

KEY_LANDMARKS = (0, 4, 8)
MAX_FRAME_FAILURES = 30
IDLE_POLL_SECONDS = 0.04


def _default_camera_factory(index: int):
    from camera_manager import CameraManager

    return CameraManager(index=index)


def _default_tracker_factory():
    from hand_tracking import HandTracker

    return HandTracker()


def _default_hotkey_factory():
    from hotkeys import Hotkeys

    return Hotkeys()


def _default_scroll_fn(steps: int) -> None:
    import pyautogui

    pyautogui.scroll(steps)


def _configure_pyautogui() -> type[BaseException] | None:
    """Configure PyAutoGUI fail-safe and zero pause, returning FailSafeException class."""
    try:
        import pyautogui

        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0
        return pyautogui.FailSafeException
    except Exception:
        return None


def _draw_styled_landmarks(frame_bgr: Any, landmarks: Any) -> None:
    """Render restrained violet/white hand landmarks onto the preview copy only."""
    import cv2

    height, width = frame_bgr.shape[:2]
    points = [(int(p.x * width), int(p.y * height)) for p in landmarks]
    for a, b in HAND_CONNECTIONS:
        cv2.line(frame_bgr, points[a], points[b], (218, 142, 138), 2, cv2.LINE_AA)
    for idx, point in enumerate(points):
        if idx in KEY_LANDMARKS:
            cv2.circle(frame_bgr, point, 6, (246, 111, 124), -1, cv2.LINE_AA)
            cv2.circle(frame_bgr, point, 6, (244, 238, 236), 1, cv2.LINE_AA)
        else:
            cv2.circle(frame_bgr, point, 3, (238, 234, 230), -1, cv2.LINE_AA)


def _bgr_to_qimage(frame_bgr: Any) -> QImage:
    import cv2

    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    h, w, ch = rgb.shape
    bytes_per_line = ch * w
    return QImage(rgb.data, w, h, bytes_per_line, QImage.Format.Format_RGB888).copy()


def _status_to_label(status: str, enabled: bool) -> str:
    if status == "SCROLL UP":
        return "Index finger · Scrolling up"
    if status == "SCROLL DOWN":
        return "Thumb · Scrolling down"
    if status == "CONFIRMING":
        return "Confirming gesture"
    if status == "NO HAND":
        return "No hand detected"
    if status == "IDLE":
        return "Tracking active · Neutral" if enabled else "Preview only · Paused"
    if status == "PAUSED":
        return "Paused"
    if status == "FAILSAFE":
        return "Emergency stop triggered"
    if status == "ERROR":
        return "Attention required"
    return status.title()


class EngineWorker(QThread):
    """Background worker owning camera, MediaPipe tracker, ScrollController, and Windows hotkeys."""

    # (status_code, gesture_label, enabled)
    state_changed = Signal(str, str, bool)
    camera_active_changed = Signal(bool)
    # (fps, ticks_per_second)
    metrics_updated = Signal(float, float)
    frame_ready = Signal(QImage)
    # (kind, message) where kind in {"camera", "model", "hotkey", "failsafe", "runtime"}
    error_occurred = Signal(str, str)
    failsafe_triggered = Signal()
    quit_requested = Signal()

    def __init__(
        self,
        initial_speed_level: int = 2,
        camera_index: int = 0,
        *,
        camera_factory: Callable[[int], Any] | None = None,
        tracker_factory: Callable[[], Any] | None = None,
        hotkey_factory: Callable[[], Any] | None = None,
        scroll_fn: Callable[[int], None] | None = None,
        failsafe_exception: type[BaseException] | None = None,
        clock_fn: Callable[[], float] = time.monotonic,
        enable_hotkeys: bool = True,
        frame_renderer: Callable[[Any, Any | None], QImage] | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._lock = threading.Lock()
        self._wakeup = threading.Event()
        self._stop_flag = False

        self._speed_level = clamp_speed_level(initial_speed_level)
        self._camera_index = max(0, int(camera_index))
        self._enabled = False
        self._preview_enabled = False
        self._camera_reload_needed = False

        self._camera_factory = camera_factory or _default_camera_factory
        self._tracker_factory = tracker_factory or _default_tracker_factory
        self._hotkey_factory = hotkey_factory or _default_hotkey_factory
        self._scroll_fn = scroll_fn or _default_scroll_fn
        self._failsafe_exception = failsafe_exception
        self._clock = clock_fn
        self._enable_hotkeys = enable_hotkeys
        self._frame_renderer = frame_renderer

        self._controller = ScrollController(level_to_speed(self._speed_level))
        self._camera: Any = None
        self._tracker: Any = None
        self._hotkeys: Any = None
        self._camera_active = False
        self._last_state: tuple[str, str, bool] | None = None
        self._last_metrics_emit = 0.0

    # --- Thread-safe public controls (callable from UI thread) ---

    @property
    def is_enabled(self) -> bool:
        with self._lock:
            return self._enabled

    @property
    def is_camera_active(self) -> bool:
        return self._camera_active

    def set_enabled(self, enabled: bool) -> None:
        with self._lock:
            self._enabled = bool(enabled)
        self._wakeup.set()

    def toggle_enabled(self) -> None:
        with self._lock:
            self._enabled = not self._enabled
        self._wakeup.set()

    def set_speed_level(self, level: int) -> None:
        clamped = clamp_speed_level(level)
        with self._lock:
            self._speed_level = clamped
        self._wakeup.set()

    def set_preview_enabled(self, enabled: bool) -> None:
        with self._lock:
            self._preview_enabled = bool(enabled)
        self._wakeup.set()

    def set_camera_index(self, index: int) -> None:
        idx = max(0, int(index))
        with self._lock:
            if idx != self._camera_index:
                self._camera_index = idx
                self._camera_reload_needed = True
        self._wakeup.set()

    def request_stop(self) -> None:
        with self._lock:
            self._stop_flag = True
        self._wakeup.set()

    # --- Internal emission helpers ---

    def _emit_state(self, code: str, enabled: bool, label: str | None = None) -> None:
        text = label if label is not None else _status_to_label(code, enabled)
        state = (code, text, enabled)
        if state != self._last_state:
            self._last_state = state
            self.state_changed.emit(code, text, enabled)

    def _set_camera_active(self, active: bool) -> None:
        if active != self._camera_active:
            self._camera_active = active
            self.camera_active_changed.emit(active)

    def _release_camera(self) -> None:
        cam = self._camera
        self._camera = None
        if cam is not None:
            try:
                cam.release()
            except Exception:
                pass
        self._set_camera_active(False)

    def _close_tracker(self) -> None:
        tracker = self._tracker
        self._tracker = None
        if tracker is not None:
            try:
                tracker.close()
            except Exception:
                pass

    def _close_hotkeys(self) -> None:
        keys = self._hotkeys
        self._hotkeys = None
        if keys is not None:
            try:
                keys.close()
            except Exception:
                pass

    def _render_preview(self, frame: Any, hand: Any | None) -> QImage:
        if self._frame_renderer is not None:
            return self._frame_renderer(frame, hand)
        preview = frame.copy()
        if hand is not None:
            _draw_styled_landmarks(preview, hand)
        return _bgr_to_qimage(preview)

    def _poll_hotkeys(self) -> tuple[bool, bool]:
        """Return (toggle_pressed, quit_pressed). Runs strictly on the worker thread."""
        if self._hotkeys is None:
            return False, False
        try:
            events = self._hotkeys.poll()
        except Exception:
            return False, False
        return (1 in events, 2 in events)

    # --- Main worker loop ---

    def run(self) -> None:
        failsafe_exc = self._failsafe_exception
        if failsafe_exc is None and self._scroll_fn is _default_scroll_fn:
            failsafe_exc = _configure_pyautogui()

        if self._enable_hotkeys:
            try:
                self._hotkeys = self._hotkey_factory()
            except Exception as exc:
                self.error_occurred.emit(
                    "hotkey",
                    str(exc) or "Global shortcuts unavailable. Close conflicting apps or use the app window/tray.",
                )

        applied_speed_level = -1
        prev_enabled = False
        failures = 0
        fps = 0.0
        last_frame_time = self._clock()
        self._emit_state("PAUSED", False)

        try:
            while True:
                toggle_hk, quit_hk = self._poll_hotkeys()
                if quit_hk:
                    self.quit_requested.emit()
                    break

                with self._lock:
                    if self._stop_flag:
                        break
                    if toggle_hk:
                        self._enabled = not self._enabled
                    enabled = self._enabled
                    preview = self._preview_enabled
                    speed_level = self._speed_level
                    cam_index = self._camera_index
                    reload_cam = self._camera_reload_needed
                    self._camera_reload_needed = False

                if speed_level != applied_speed_level:
                    self._controller.set_speed(level_to_speed(speed_level))
                    applied_speed_level = speed_level
                    self.metrics_updated.emit(fps, self._controller.rate)

                if enabled != prev_enabled:
                    self._controller.reset()
                    prev_enabled = enabled
                    if not enabled:
                        fps = 0.0
                        self.metrics_updated.emit(0.0, self._controller.rate)

                if reload_cam and self._camera is not None:
                    self._release_camera()
                    self._controller.reset()
                    failures = 0

                need_camera = enabled or preview

                if not need_camera:
                    if self._camera is not None:
                        self._release_camera()
                        self._controller.reset()
                        failures = 0
                        fps = 0.0
                        self.metrics_updated.emit(0.0, self._controller.rate)
                    # Do not overwrite FAILSAFE / ERROR banners until user actively resumes.
                    if self._last_state is None or self._last_state[0] not in ("FAILSAFE", "ERROR"):
                        self._emit_state("PAUSED", False)
                    self._wakeup.wait(IDLE_POLL_SECONDS)
                    self._wakeup.clear()
                    continue

                # Ensure tracker is ready before opening camera.
                if self._tracker is None:
                    self._emit_state("STARTING", enabled, "Loading hand tracker…")
                    try:
                        self._tracker = self._tracker_factory()
                    except Exception as exc:
                        with self._lock:
                            self._enabled = False
                            self._preview_enabled = False
                        prev_enabled = False
                        self._controller.reset()
                        self._emit_state("ERROR", False, "Hand tracking model unavailable")
                        self.error_occurred.emit("model", str(exc) or "Could not initialize MediaPipe hand tracker.")
                        continue

                # Ensure camera is open.
                if self._camera is None:
                    self._emit_state("STARTING", enabled, "Opening camera…")
                    try:
                        self._camera = self._camera_factory(cam_index)
                    except Exception as exc:
                        with self._lock:
                            self._enabled = False
                            self._preview_enabled = False
                        prev_enabled = False
                        self._set_camera_active(False)
                        self._controller.reset()
                        self._emit_state("ERROR", False, "Camera unavailable")
                        self.error_occurred.emit("camera", str(exc) or f"Could not open camera {cam_index}.")
                        continue
                    self._set_camera_active(True)
                    last_frame_time = self._clock()
                    failures = 0

                frame = self._camera.read()
                now = self._clock()

                if frame is None:
                    self._controller.reset()
                    failures += 1
                    if failures > MAX_FRAME_FAILURES:
                        self._release_camera()
                        with self._lock:
                            self._enabled = False
                            self._preview_enabled = False
                        prev_enabled = False
                        self._emit_state("ERROR", False, "Camera stopped responding")
                        self.error_occurred.emit("camera", "Camera stopped sending frames. Check the connection and try again.")
                        continue
                    self._wakeup.wait(0.03)
                    self._wakeup.clear()
                    continue

                failures = 0
                dt = max(now - last_frame_time, 0.001)
                last_frame_time = now
                fps = (0.85 * fps + 0.15 / dt) if fps > 0 else min(60.0, 1.0 / dt)

                try:
                    hand = self._tracker.detect(frame)
                except Exception as exc:
                    self._release_camera()
                    with self._lock:
                        self._enabled = False
                        self._preview_enabled = False
                    prev_enabled = False
                    self._controller.reset()
                    self._emit_state("ERROR", False, "Tracking error")
                    self.error_occurred.emit("runtime", str(exc) or "Hand detection encountered an unexpected error.")
                    continue

                height, width = frame.shape[:2]
                aspect = width / max(height, 1)
                steps = self._controller.update(hand, now, aspect=aspect, enabled=enabled)

                if steps and enabled:
                    try:
                        self._scroll_fn(steps)
                    except BaseException as exc:
                        if failsafe_exc is not None and isinstance(exc, failsafe_exc):
                            self._controller.reset()
                            with self._lock:
                                self._enabled = False
                                self._preview_enabled = False
                            prev_enabled = False
                            self._release_camera()
                            self._emit_state("FAILSAFE", False, "Emergency stop triggered")
                            self.failsafe_triggered.emit()
                            self.error_occurred.emit(
                                "failsafe",
                                "Emergency stop triggered because the cursor reached a screen corner. Resume when ready.",
                            )
                            continue
                        if isinstance(exc, Exception):
                            self._controller.reset()
                            with self._lock:
                                self._enabled = False
                            prev_enabled = False
                            self._release_camera()
                            self._emit_state("ERROR", False, "Scroll output error")
                            self.error_occurred.emit("runtime", str(exc) or "Failed to send scroll command.")
                            continue
                        raise

                if preview:
                    try:
                        self.frame_ready.emit(self._render_preview(frame, hand))
                    except Exception:
                        pass

                status_code = self._controller.status if enabled else ("IDLE" if hand is not None else "PAUSED")
                self._emit_state(status_code, enabled)

                if now - self._last_metrics_emit >= 0.25:
                    self._last_metrics_emit = now
                    self.metrics_updated.emit(fps, self._controller.rate)

                # Yield gently without spinning a CPU core when camera delivers cached frames.
                self._wakeup.wait(0.001)
                self._wakeup.clear()
        finally:
            self._controller.reset()
            self._release_camera()
            self._close_tracker()
            self._close_hotkeys()
