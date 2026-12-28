"""Persistent user settings and speed level mapping."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QSettings

from gestureflow import APP_NAME, APP_ORG

# Matches prototype.level_to_speed exactly (1–10 -> 50%–1000%).
SPEED_LEVELS: tuple[int, ...] = (50, 100, 150, 225, 300, 400, 500, 650, 800, 1000)
DEFAULT_SPEED_LEVEL = 2  # 100% (12.0 wheel notches/s)
BASE_SCROLL_RATE = 12.0  # matches scroll_controller.SCROLL_SPEED
MAX_CAMERA_INDEX = 9


def clamp_speed_level(level: int) -> int:
    return max(1, min(10, int(level)))


def level_to_speed(level: int) -> int:
    """Convert UI speed level (1–10) to ScrollController percentage (50–1000)."""
    return SPEED_LEVELS[clamp_speed_level(level) - 1]


def speed_to_level(percent: int) -> int:
    """Find the closest UI speed level (1–10) for a percentage value."""
    return min(range(1, 11), key=lambda n: abs(level_to_speed(n) - int(percent)))


def level_to_ticks_per_second(level: int) -> float:
    return BASE_SCROLL_RATE * level_to_speed(level) / 100.0


def _to_bool(value: Any, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return bool(value)
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ("1", "true", "yes", "on"):
            return True
        if lowered in ("0", "false", "no", "off"):
            return False
    return default


def _to_int(value: Any, default: int, low: int, high: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return max(low, min(high, parsed))


@dataclass
class AppSettings:
    speed_level: int = DEFAULT_SPEED_LEVEL
    camera_index: int = 0
    minimize_to_tray: bool = True
    start_minimized: bool = False
    show_preview_on_launch: bool = False
    tray_hint_shown: bool = False
    window_x: int | None = None
    window_y: int | None = None


class SettingsStore:
    """Typed persistence wrapper around QSettings."""

    def __init__(self, qsettings: QSettings | None = None) -> None:
        self._store = qsettings if qsettings is not None else QSettings(APP_ORG, APP_NAME)

    def load(self) -> AppSettings:
        s = self._store
        raw_x = s.value("window/x", None)
        raw_y = s.value("window/y", None)
        win_x = None
        win_y = None
        try:
            if raw_x is not None and raw_y is not None:
                win_x = int(raw_x)
                win_y = int(raw_y)
        except (TypeError, ValueError):
            win_x = None
            win_y = None

        return AppSettings(
            speed_level=_to_int(s.value("engine/speed_level", DEFAULT_SPEED_LEVEL), DEFAULT_SPEED_LEVEL, 1, 10),
            camera_index=_to_int(s.value("engine/camera_index", 0), 0, 0, MAX_CAMERA_INDEX),
            minimize_to_tray=_to_bool(s.value("window/minimize_to_tray", True), True),
            start_minimized=_to_bool(s.value("window/start_minimized", False), False),
            show_preview_on_launch=_to_bool(s.value("window/show_preview_on_launch", False), False),
            tray_hint_shown=_to_bool(s.value("window/tray_hint_shown", False), False),
            window_x=win_x,
            window_y=win_y,
        )

    def save(self, settings: AppSettings) -> None:
        s = self._store
        s.setValue("engine/speed_level", clamp_speed_level(settings.speed_level))
        s.setValue("engine/camera_index", max(0, min(MAX_CAMERA_INDEX, int(settings.camera_index))))
        s.setValue("window/minimize_to_tray", bool(settings.minimize_to_tray))
        s.setValue("window/start_minimized", bool(settings.start_minimized))
        s.setValue("window/show_preview_on_launch", bool(settings.show_preview_on_launch))
        s.setValue("window/tray_hint_shown", bool(settings.tray_hint_shown))
        if settings.window_x is not None and settings.window_y is not None:
            s.setValue("window/x", int(settings.window_x))
            s.setValue("window/y", int(settings.window_y))
        s.sync()
