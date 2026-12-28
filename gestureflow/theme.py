"""Design tokens, typography helpers, DWM dark title bar, and QSS stylesheet."""
from __future__ import annotations

import ctypes
import sys

from PySide6.QtGui import QFont, QFontDatabase


class Palette:
    # Graphite dark surfaces
    BG = "#0E0F13"
    SURFACE = "#14161C"
    SURFACE_ELEVATED = "#191C24"
    SURFACE_HOVER = "#1F222C"
    WELL = "#0B0C10"
    BORDER = "#222631"
    BORDER_SUBTLE = "#1A1D26"
    BORDER_STRONG = "#303545"

    # Text hierarchy (high accessible contrast)
    TEXT = "#ECEEF4"
    TEXT_SECONDARY = "#9CA3B4"
    TEXT_MUTED = "#6D7486"

    # Restrained violet accent
    ACCENT = "#7C6FF6"
    ACCENT_HOVER = "#8D82F9"
    ACCENT_PRESSED = "#6B5EE5"
    ACCENT_SOFT = "#1C1933"
    ACCENT_BORDER = "#3B3472"
    ACCENT_GLOW = "#9D93FC"

    # Semantic states
    GREEN = "#22C55E"
    GREEN_SOFT = "#102418"
    GREEN_BORDER = "#1F4B30"
    AMBER = "#E5A93B"
    AMBER_SOFT = "#261E11"
    AMBER_BORDER = "#513E1B"
    RED = "#EF5350"
    RED_SOFT = "#281416"
    RED_BORDER = "#562528"


def preferred_font_family() -> str:
    """Choose the sharpest available Windows/system UI font."""
    families = set(QFontDatabase.families())
    for candidate in ("Segoe UI Variable Text", "Segoe UI Variable", "Segoe UI", "Inter"):
        if candidate in families:
            return candidate
    return QFont().defaultFamily()


def make_font(size: int, weight: QFont.Weight = QFont.Weight.Normal, letter_spacing: float = 0.0) -> QFont:
    font = QFont(preferred_font_family(), size)
    font.setWeight(weight)
    if letter_spacing:
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, letter_spacing)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    return font


def _hex_to_colorref(hex_color: str) -> int:
    value = hex_color.lstrip("#")
    r = int(value[0:2], 16)
    g = int(value[2:4], 16)
    b = int(value[4:6], 16)
    return r | (g << 8) | (b << 16)


def apply_windows_dark_titlebar(hwnd: int) -> None:
    """Apply native Windows 10/11 immersive dark title bar and matching caption color."""
    if sys.platform != "win32" or not hwnd:
        return
    try:
        dwmapi = ctypes.windll.dwmapi
        use_dark = ctypes.c_int(1)
        # DWMWA_USE_IMMERSIVE_DARK_MODE (20 on Win10 2004+/Win11, 19 on older Win10)
        for attr in (20, 19):
            result = dwmapi.DwmSetWindowAttribute(
                ctypes.c_void_p(hwnd),
                ctypes.c_uint(attr),
                ctypes.byref(use_dark),
                ctypes.sizeof(use_dark),
            )
            if result == 0:
                break
        # Windows 11 seamless caption / border / text coloring
        caption = ctypes.c_int(_hex_to_colorref(Palette.BG))
        text = ctypes.c_int(_hex_to_colorref(Palette.TEXT))
        border = ctypes.c_int(_hex_to_colorref(Palette.BORDER_SUBTLE))
        dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), ctypes.c_uint(35), ctypes.byref(caption), ctypes.sizeof(caption))
        dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), ctypes.c_uint(36), ctypes.byref(text), ctypes.sizeof(text))
        dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), ctypes.c_uint(34), ctypes.byref(border), ctypes.sizeof(border))
    except Exception:
        # Silently degrade on unsupported Windows builds.
        pass


def build_stylesheet() -> str:
    family = preferred_font_family()
    p = Palette
    return f"""
    QWidget {{
        font-family: "{family}", "Segoe UI", sans-serif;
        color: {p.TEXT};
        background: transparent;
    }}

    QMainWindow, #RootSurface {{
        background-color: {p.BG};
    }}

    #Card {{
        background-color: {p.SURFACE};
        border: 1px solid {p.BORDER};
        border-radius: 14px;
    }}

    #SubtleCard {{
        background-color: {p.SURFACE};
        border: 1px solid {p.BORDER_SUBTLE};
        border-radius: 12px;
    }}

    #IconButton {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 8px;
        padding: 5px;
    }}
    #IconButton:hover {{
        background-color: {p.SURFACE_HOVER};
        border: 1px solid {p.BORDER};
    }}
    #IconButton:pressed {{
        background-color: {p.SURFACE_ELEVATED};
    }}
    #IconButton:checked {{
        background-color: {p.ACCENT_SOFT};
        border: 1px solid {p.ACCENT_BORDER};
    }}

    #PreviewToggle {{
        background-color: {p.SURFACE};
        border: 1px solid {p.BORDER};
        border-radius: 11px;
        padding: 0px 14px;
        text-align: left;
    }}
    #PreviewToggle:hover {{
        background-color: {p.SURFACE_ELEVATED};
        border: 1px solid {p.BORDER_STRONG};
    }}
    #PreviewToggle:checked {{
        border: 1px solid {p.ACCENT_BORDER};
    }}

    #QuitButton {{
        background-color: transparent;
        border: none;
        border-radius: 6px;
        color: {p.TEXT_MUTED};
        padding: 4px 8px;
        font-size: 11px;
        font-weight: 500;
    }}
    #QuitButton:hover {{
        color: {p.RED};
        background-color: {p.RED_SOFT};
    }}

    #Keycap {{
        background-color: {p.SURFACE_ELEVATED};
        border: 1px solid {p.BORDER};
        border-radius: 5px;
        color: {p.TEXT_SECONDARY};
        padding: 2px 5px;
        font-size: 10px;
        font-weight: 600;
    }}

    QComboBox {{
        background-color: {p.WELL};
        border: 1px solid {p.BORDER};
        border-radius: 8px;
        padding: 5px 26px 5px 10px;
        color: {p.TEXT};
        font-size: 12px;
        min-height: 20px;
    }}
    QComboBox:hover {{
        border: 1px solid {p.BORDER_STRONG};
    }}
    QComboBox:focus {{
        border: 1px solid {p.ACCENT};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 22px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {p.SURFACE_ELEVATED};
        border: 1px solid {p.BORDER_STRONG};
        border-radius: 8px;
        selection-background-color: {p.ACCENT_SOFT};
        selection-color: {p.TEXT};
        outline: none;
        padding: 4px;
    }}

    QMenu {{
        background-color: {p.SURFACE_ELEVATED};
        border: 1px solid {p.BORDER_STRONG};
        border-radius: 10px;
        padding: 5px;
        color: {p.TEXT};
        font-size: 12px;
    }}
    QMenu::item {{
        padding: 6px 14px;
        border-radius: 6px;
        margin: 1px 0px;
    }}
    QMenu::item:selected {{
        background-color: {p.ACCENT_SOFT};
        color: {p.TEXT};
    }}
    QMenu::item:disabled {{
        color: {p.TEXT_MUTED};
        background-color: transparent;
    }}
    QMenu::separator {{
        height: 1px;
        background-color: {p.BORDER};
        margin: 5px 8px;
    }}

    QToolTip {{
        background-color: {p.SURFACE_ELEVATED};
        color: {p.TEXT};
        border: 1px solid {p.BORDER_STRONG};
        border-radius: 6px;
        padding: 5px 8px;
        font-size: 11px;
    }}
    """
