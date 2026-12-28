"""GestureFlow desktop application entry point."""
from __future__ import annotations

import ctypes
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from gestureflow import APP_NAME, APP_ORG
from gestureflow.icons import create_app_icon
from gestureflow.main_window import MainWindow
from gestureflow.theme import build_stylesheet


def _set_windows_app_user_model_id() -> None:
    """Ensure Windows groups taskbar icon & toast notifications under GestureFlow."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("GestureFlow.Desktop.1")
        except Exception:
            pass


def main() -> int:
    _set_windows_app_user_model_id()
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_ORG)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(create_app_icon())
    app.setStyleSheet(build_stylesheet())

    window = MainWindow()
    app.aboutToQuit.connect(window.quit_application)

    if not window.should_start_minimized():
        window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
