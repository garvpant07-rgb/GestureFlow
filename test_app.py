"""Unit and PySide6 UI integration tests for the GestureFlow desktop application."""
from __future__ import annotations

import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as P

from PySide6.QtCore import QCoreApplication, QEvent, QSettings, Qt
from PySide6.QtGui import QCloseEvent, QImage
from PySide6.QtWidgets import QApplication

import prototype
import scroll_controller
from gestureflow.engine import EngineWorker
from gestureflow.main_window import MainWindow
from gestureflow.settings import (
    BASE_SCROLL_RATE,
    DEFAULT_SPEED_LEVEL,
    AppSettings,
    SettingsStore,
    level_to_speed,
    level_to_ticks_per_second,
    speed_to_level,
)

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def _get_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def _pump_events(duration: float = 0.08) -> None:
    app = _get_app()
    deadline = time.monotonic() + duration
    while time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.005)


def _wait_until(predicate, timeout: float = 2.0) -> bool:
    app = _get_app()
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        app.processEvents()
        if predicate():
            return True
        time.sleep(0.01)
    return predicate()


def _make_hand(index: bool = False, thumb: bool = False):
    pts = [(0.0, 0.0)] * 21
    pts[0] = (0.0, 0.4)
    for j, i in enumerate((5, 9, 13, 17)):
        x = (j - 1.5) * 0.055
        pts[i] = (x, 0.2)
        pts[i + 1] = (x, 0.13)
        pts[i + 2] = (x, 0.06) if (j == 0 and index) else (x + 0.025, 0.17)
        pts[i + 3] = (x, -0.01) if (j == 0 and index) else (x + 0.025, 0.23)
    pts[1] = (-0.06, 0.34)
    pts[2] = (-0.12, 0.30)
    pts[3] = (-0.18, 0.26) if thumb else (-0.09, 0.24)
    pts[4] = (-0.24, 0.22) if thumb else (-0.08, 0.21)
    return [P(x=0.5 + x, y=y + 0.3, z=0.0) for x, y in pts]


class FakeFrame:
    shape = (480, 640, 3)

    def copy(self):
        return self


class FakeCamera:
    def __init__(self, index: int, *, fail_open: bool = False):
        if fail_open:
            raise RuntimeError("Simulated camera unavailable")
        self.index = index
        self.released = False
        self.reads = 0

    def read(self):
        self.reads += 1
        time.sleep(0.005)
        return FakeFrame()

    def release(self):
        self.released = True


class FakeTracker:
    def __init__(self):
        self.hand = None
        self.closed = False
        self.lock = threading.Lock()

    def set_hand(self, hand):
        with self.lock:
            self.hand = hand

    def detect(self, frame):
        with self.lock:
            return self.hand

    def close(self):
        self.closed = True


class FakeHotkeys:
    def __init__(self):
        self.queue = []
        self.closed = False
        self.owner_thread = threading.get_ident()
        self.poll_threads = set()
        self.lock = threading.Lock()

    def push(self, ident: int):
        with self.lock:
            self.queue.append(ident)

    def poll(self):
        self.poll_threads.add(threading.get_ident())
        with self.lock:
            events = list(self.queue)
            self.queue.clear()
        return events

    def close(self):
        self.closed = True


class FakeFailSafe(Exception):
    pass


class SettingsTests(unittest.TestCase):
    def test_speed_mapping_matches_prototype(self):
        self.assertEqual(BASE_SCROLL_RATE, scroll_controller.SCROLL_SPEED)
        for lvl in range(1, 11):
            self.assertEqual(level_to_speed(lvl), prototype.level_to_speed(lvl))
            self.assertEqual(speed_to_level(level_to_speed(lvl)), lvl)
        self.assertAlmostEqual(level_to_ticks_per_second(2), 12.0)

    def test_settings_roundtrip_and_clamping(self):
        with tempfile.TemporaryDirectory() as tmp:
            ini = str(Path(tmp) / "test.ini")
            qs = QSettings(ini, QSettings.Format.IniFormat)
            store = SettingsStore(qs)

            defaults = store.load()
            self.assertEqual(defaults.speed_level, DEFAULT_SPEED_LEVEL)
            self.assertFalse(defaults.show_preview_on_launch)
            self.assertTrue(defaults.minimize_to_tray)

            store.save(
                AppSettings(
                    speed_level=7,
                    camera_index=2,
                    minimize_to_tray=False,
                    start_minimized=True,
                    show_preview_on_launch=True,
                    tray_hint_shown=True,
                    window_x=120,
                    window_y=80,
                )
            )
            reloaded = SettingsStore(QSettings(ini, QSettings.Format.IniFormat)).load()
            self.assertEqual(reloaded.speed_level, 7)
            self.assertEqual(reloaded.camera_index, 2)
            self.assertFalse(reloaded.minimize_to_tray)
            self.assertTrue(reloaded.start_minimized)
            self.assertTrue(reloaded.show_preview_on_launch)
            self.assertTrue(reloaded.tray_hint_shown)
            self.assertEqual((reloaded.window_x, reloaded.window_y), (120, 80))

            # Corrupted values clamp safely
            corrupt = QSettings(ini, QSettings.Format.IniFormat)
            corrupt.setValue("engine/speed_level", 999)
            corrupt.setValue("engine/camera_index", -5)
            corrupt.sync()
            fixed = SettingsStore(QSettings(ini, QSettings.Format.IniFormat)).load()
            self.assertEqual(fixed.speed_level, 10)
            self.assertEqual(fixed.camera_index, 0)


class EngineWorkerTests(unittest.TestCase):
    def _make_worker(self, **kwargs):
        cameras: list[FakeCamera] = []
        tracker = FakeTracker()
        hotkeys = FakeHotkeys()
        scroll_events: list[int] = []
        fail_on_scroll = kwargs.pop("fail_on_scroll", False)
        fail_open = kwargs.pop("fail_open", False)

        def cam_factory(idx):
            cam = FakeCamera(idx, fail_open=fail_open)
            cameras.append(cam)
            return cam

        def scroll_fn(steps):
            if fail_on_scroll:
                raise FakeFailSafe("corner")
            scroll_events.append(steps)

        now_val = [0.0]

        def clock_fn():
            now_val[0] += 0.05
            return now_val[0]

        def hk_factory():
            hotkeys.owner_thread = threading.get_ident()
            return hotkeys

        worker = EngineWorker(
            initial_speed_level=2,
            camera_index=0,
            camera_factory=cam_factory,
            tracker_factory=lambda: tracker,
            hotkey_factory=hk_factory,
            scroll_fn=scroll_fn,
            failsafe_exception=FakeFailSafe,
            clock_fn=clock_fn,
            frame_renderer=lambda _f, _h: QImage(16, 12, QImage.Format.Format_RGB888),
            **kwargs,
        )
        return worker, cameras, tracker, hotkeys, scroll_events

    def test_paused_keeps_camera_off_and_cleanup_on_stop(self):
        worker, cameras, tracker, hotkeys, _ = self._make_worker()
        worker.start()
        try:
            self.assertTrue(_wait_until(lambda: len(hotkeys.poll_threads) > 0))
            self.assertEqual(len(cameras), 0)
            self.assertFalse(worker.is_camera_active)
            # Hotkeys must be polled on the owning worker thread.
            self.assertEqual(hotkeys.poll_threads, {hotkeys.owner_thread})
        finally:
            worker.request_stop()
            self.assertTrue(worker.wait(3000))
        self.assertTrue(hotkeys.closed)

    def test_gesture_scroll_up_down_tracking_loss_and_camera_release(self):
        worker, cameras, tracker, hotkeys, scroll_events = self._make_worker()
        states = []
        worker.state_changed.connect(lambda code, label, en: states.append((code, en)))
        worker.start()
        try:
            # Index finger -> scroll up
            tracker.set_hand(_make_hand(index=True))
            worker.set_enabled(True)
            self.assertTrue(_wait_until(lambda: any(s > 0 for s in scroll_events), timeout=2.5))
            self.assertTrue(worker.is_camera_active)
            self.assertEqual(len(cameras), 1)

            # Tracking loss -> stops scrolling immediately
            tracker.set_hand(None)
            self.assertTrue(_wait_until(lambda: any(c == "NO HAND" for c, _ in states)))
            count_after_loss = len(scroll_events)
            _pump_events(0.12)
            self.assertEqual(len(scroll_events), count_after_loss)

            # Thumb -> scroll down
            tracker.set_hand(_make_hand(thumb=True))
            self.assertTrue(_wait_until(lambda: any(s < 0 for s in scroll_events), timeout=2.5))

            # Pause releases camera immediately
            worker.set_enabled(False)
            self.assertTrue(_wait_until(lambda: not worker.is_camera_active))
            self.assertTrue(cameras[0].released)
        finally:
            worker.request_stop()
            self.assertTrue(worker.wait(3000))
        self.assertTrue(tracker.closed)
        self.assertTrue(hotkeys.closed)

    def test_preview_only_opens_camera_without_scrolling(self):
        worker, cameras, tracker, _, scroll_events = self._make_worker()
        frames = []
        worker.frame_ready.connect(frames.append)
        tracker.set_hand(_make_hand(index=True))
        worker.start()
        try:
            worker.set_preview_enabled(True)
            self.assertTrue(_wait_until(lambda: len(frames) >= 2))
            self.assertTrue(worker.is_camera_active)
            self.assertEqual(scroll_events, [])

            # Hiding preview releases camera immediately
            worker.set_preview_enabled(False)
            self.assertTrue(_wait_until(lambda: not worker.is_camera_active))
            self.assertTrue(cameras[0].released)
        finally:
            worker.request_stop()
            self.assertTrue(worker.wait(3000))

    def test_global_hotkeys_toggle_and_quit(self):
        worker, cameras, _, hotkeys, _ = self._make_worker()
        quit_called = []
        worker.quit_requested.connect(lambda: quit_called.append(True))
        worker.start()
        try:
            self.assertTrue(_wait_until(lambda: len(hotkeys.poll_threads) > 0))
            hotkeys.push(1)  # Ctrl+Alt+G -> enable
            self.assertTrue(_wait_until(lambda: worker.is_camera_active))
            hotkeys.push(1)  # Ctrl+Alt+G -> pause
            self.assertTrue(_wait_until(lambda: not worker.is_camera_active))
            hotkeys.push(2)  # Ctrl+Alt+Q -> quit
            self.assertTrue(_wait_until(lambda: len(quit_called) == 1))
            self.assertTrue(worker.wait(3000))
        finally:
            if worker.isRunning():
                worker.request_stop()
                worker.wait(3000)
        self.assertTrue(hotkeys.closed)

    def test_failsafe_stops_and_releases_camera(self):
        worker, cameras, tracker, _, _ = self._make_worker(fail_on_scroll=True)
        failsafe_hits = []
        states = []
        worker.failsafe_triggered.connect(lambda: failsafe_hits.append(True))
        worker.state_changed.connect(lambda code, _lbl, _en: states.append(code))
        tracker.set_hand(_make_hand(index=True))
        worker.start()
        try:
            worker.set_enabled(True)
            self.assertTrue(_wait_until(lambda: len(failsafe_hits) == 1, timeout=2.5))
            self.assertFalse(worker.is_enabled)
            self.assertFalse(worker.is_camera_active)
            self.assertTrue(cameras[0].released)
            self.assertIn("FAILSAFE", states)
        finally:
            worker.request_stop()
            self.assertTrue(worker.wait(3000))

    def test_camera_open_failure_is_graceful(self):
        worker, _, _, _, _ = self._make_worker(fail_open=True)
        errors = []
        worker.error_occurred.connect(lambda kind, msg: errors.append((kind, msg)))
        worker.start()
        try:
            worker.set_enabled(True)
            self.assertTrue(_wait_until(lambda: len(errors) == 1))
            self.assertEqual(errors[0][0], "camera")
            self.assertFalse(worker.is_enabled)
            self.assertFalse(worker.is_camera_active)
        finally:
            worker.request_stop()
            self.assertTrue(worker.wait(3000))


class MainWindowUITests(unittest.TestCase):
    def setUp(self):
        _get_app()
        self._tmp = tempfile.TemporaryDirectory()
        ini = str(Path(self._tmp.name) / "ui.ini")
        self.store = SettingsStore(QSettings(ini, QSettings.Format.IniFormat))
        self.tracker = FakeTracker()
        self.hotkeys = FakeHotkeys()
        self.cameras = []
        self.worker = EngineWorker(
            initial_speed_level=2,
            camera_index=0,
            camera_factory=lambda idx: (c := FakeCamera(idx), self.cameras.append(c))[0],
            tracker_factory=lambda: self.tracker,
            hotkey_factory=lambda: self.hotkeys,
            scroll_fn=lambda _steps: None,
            failsafe_exception=FakeFailSafe,
            frame_renderer=lambda _f, _h: QImage(64, 48, QImage.Format.Format_RGB888),
        )
        self.window = MainWindow(
            settings_store=self.store,
            worker=self.worker,
            auto_start_worker=True,
            enable_tray=False,
        )

    def tearDown(self):
        self.window.quit_application()
        self.worker.wait(3000)
        self.window.deleteLater()
        _pump_events(0.02)
        self._tmp.cleanup()

    def test_initial_state_preview_hidden_and_camera_off(self):
        self.assertFalse(self.window.preview_toggle_btn.isChecked())
        self.assertFalse(self.window.preview_drawer.isVisible())
        self.assertFalse(self.window.camera_badge.active)
        self.assertEqual(self.window.speed_card.level(), 2)
        self.assertIn("2 / 10", self.window.speed_card.readout.text())

    def test_start_pause_toggle_and_camera_indicator(self):
        self.window.action_btn.click()
        self.assertTrue(_wait_until(lambda: self.window.camera_badge.active))
        self.assertIn("Pause", self.window.action_btn.text())

        self.window.action_btn.click()
        self.assertTrue(_wait_until(lambda: not self.window.camera_badge.active))
        self.assertIn("Resume", self.window.action_btn.text())

    def test_speed_slider_updates_and_persists(self):
        self.window.speed_card.slider.setValue(8)
        _pump_events(0.03)
        self.assertIn("8 / 10", self.window.speed_card.readout.text())
        reloaded = SettingsStore(QSettings(str(Path(self._tmp.name) / "ui.ini"), QSettings.Format.IniFormat)).load()
        self.assertEqual(reloaded.speed_level, 8)

    def test_preview_toggle_expands_and_releases_camera(self):
        self.window.preview_toggle_btn.setChecked(True)
        self.assertTrue(_wait_until(lambda: self.window.camera_badge.active))
        self.assertEqual(self.window.preview_state_lbl.text(), "Visible")
        self.assertFalse(self.window.preview_drawer.isHidden())

        self.window.preview_toggle_btn.setChecked(False)
        self.assertTrue(_wait_until(lambda: not self.window.camera_badge.active))
        self.assertEqual(self.window.preview_state_lbl.text(), "Hidden")

    def test_settings_page_and_preferences_persistence(self):
        self.window.settings_btn.setChecked(True)
        self.assertEqual(self.window.stack.currentIndex(), 1)
        self.window.min_tray_toggle.setChecked(False)
        self.window.start_min_toggle.setChecked(True)
        self.window.preview_launch_toggle.setChecked(True)
        self.window.camera_combo.setCurrentIndex(2)
        _pump_events(0.02)

        reloaded = SettingsStore(QSettings(str(Path(self._tmp.name) / "ui.ini"), QSettings.Format.IniFormat)).load()
        self.assertFalse(reloaded.minimize_to_tray)
        self.assertTrue(reloaded.start_minimized)
        self.assertTrue(reloaded.show_preview_on_launch)
        self.assertEqual(reloaded.camera_index, 2)

        # Back to main page
        self.window.settings_btn.setChecked(False)
        self.assertEqual(self.window.stack.currentIndex(), 0)

    def test_failsafe_banner_displayed(self):
        self.window._on_error("failsafe", "Emergency stop triggered.")
        self.assertFalse(self.window.banner.isHidden())


class AssetsTests(unittest.TestCase):
    def test_icon_assets_exist(self):
        assets = Path(__file__).parent / "assets"
        ico = assets / "gestureflow.ico"
        png = assets / "gestureflow.png"
        self.assertTrue(ico.exists() and ico.stat().st_size > 1000)
        self.assertTrue(png.exists() and png.stat().st_size > 1000)
        # Valid ICO header: reserved=0, type=1
        self.assertEqual(ico.read_bytes()[:4], b"\x00\x00\x01\x00")
        # Valid PNG signature
        self.assertEqual(png.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")


if __name__ == "__main__":
    unittest.main()
