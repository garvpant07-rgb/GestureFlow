"""Main GestureFlow desktop window, settings view, and system tray integration."""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QSize, Qt
from PySide6.QtGui import QAction, QActionGroup, QCloseEvent, QFont, QImage, QShowEvent
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from gestureflow import APP_NAME, APP_VERSION
from gestureflow.engine import EngineWorker
from gestureflow.icons import create_app_icon, create_tray_icon, render_ui_icon
from gestureflow.settings import AppSettings, SettingsStore, clamp_speed_level
from gestureflow.theme import Palette, apply_windows_dark_titlebar, make_font
from gestureflow.widgets import (
    AnimatedStatusOrb,
    CameraActivityBadge,
    GestureGuideRow,
    InlineBanner,
    PreviewViewport,
    PrimaryActionButton,
    ShortcutBadge,
    SpeedControlCard,
    StyledComboBox,
    ToggleSwitch,
)

WINDOW_WIDTH = 420
BASE_HEIGHT = 596
PREVIEW_EXPANDED_HEIGHT = 216

STATUS_HEADLINES = {
    "PAUSED": "Paused",
    "STARTING": "Starting",
    "IDLE": "Ready",
    "NO HAND": "No hand detected",
    "CONFIRMING": "Confirming",
    "SCROLL UP": "Scrolling up",
    "SCROLL DOWN": "Scrolling down",
    "FAILSAFE": "Emergency stop",
    "ERROR": "Needs attention",
}

STATUS_SUBTITLES = {
    "PAUSED": "Press Start or Ctrl+Alt+G to begin",
    "STARTING": "Initializing local hand tracking",
    "IDLE": "Hold index finger up or thumb down",
    "NO HAND": "Show your hand to the camera to scroll",
    "CONFIRMING": "Hold pose steadily to begin scrolling",
    "SCROLL UP": "Index finger · Continuous scroll",
    "SCROLL DOWN": "Thumb · Continuous scroll",
    "FAILSAFE": "Cursor hit screen corner · Safely paused",
    "ERROR": "Check camera or model setup, then retry",
}


class MainWindow(QMainWindow):
    """GestureFlow primary native desktop window."""

    def __init__(
        self,
        *,
        settings_store: SettingsStore | None = None,
        worker: EngineWorker | None = None,
        auto_start_worker: bool = True,
        enable_tray: bool = True,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._store = settings_store or SettingsStore()
        self._settings: AppSettings = self._store.load()
        self._quitting = False
        self._has_started_once = False
        self._current_status = "PAUSED"
        self._current_label = "Paused"
        self._enabled = False
        self._camera_active = False
        self._fps = 0.0
        self._rate = 0.0
        self._preview_visible = bool(self._settings.show_preview_on_launch)
        self._dwm_applied = False

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(create_app_icon())
        self.setFixedWidth(WINDOW_WIDTH)
        self.setMinimumHeight(BASE_HEIGHT)

        # Build worker around existing engine
        self._worker = worker or EngineWorker(
            initial_speed_level=self._settings.speed_level,
            camera_index=self._settings.camera_index,
        )

        self._build_ui()
        self._connect_worker()

        # System tray integration
        self._tray: QSystemTrayIcon | None = None
        if enable_tray and QSystemTrayIcon.isSystemTrayAvailable():
            self._build_tray()

        # Apply saved position if still visible on a screen
        self._restore_position()

        # Sync initial UI state
        self._apply_preview_state(self._preview_visible, animate=False, save=False)
        self._refresh_tray()

        if auto_start_worker:
            self._worker.set_preview_enabled(self._preview_visible)
            self._worker.start()

    # --- UI construction ---

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("RootSurface")
        self.setCentralWidget(root)

        outer = QVBoxLayout(root)
        outer.setContentsMargins(18, 16, 18, 14)
        outer.setSpacing(12)

        # ── Header bar ───────────────────────────────────────────────
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 2)
        header.setSpacing(8)

        icon_label = QLabel()
        icon_label.setPixmap(create_app_icon().pixmap(QSize(24, 24)))
        icon_label.setFixedSize(24, 24)
        header.addWidget(icon_label)

        wordmark = QLabel(APP_NAME)
        wordmark.setFont(make_font(13, QFont.Weight.DemiBold, -0.2))
        wordmark.setStyleSheet(f"color: {Palette.TEXT};")
        header.addWidget(wordmark)

        header.addStretch(1)

        self.camera_badge = CameraActivityBadge()
        header.addWidget(self.camera_badge)

        self.settings_btn = QPushButton()
        self.settings_btn.setObjectName("IconButton")
        self.settings_btn.setCheckable(True)
        self.settings_btn.setFixedSize(30, 30)
        self.settings_btn.setIcon(render_ui_icon("sliders", Palette.TEXT_SECONDARY, 15))
        self.settings_btn.setIconSize(QSize(15, 15))
        self.settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_btn.setToolTip("Preferences")
        self.settings_btn.setAccessibleName("Toggle preferences")
        self.settings_btn.toggled.connect(self._toggle_settings_view)
        header.addWidget(self.settings_btn)

        self.tray_btn = QPushButton()
        self.tray_btn.setObjectName("IconButton")
        self.tray_btn.setFixedSize(30, 30)
        self.tray_btn.setIcon(render_ui_icon("minimize_tray", Palette.TEXT_SECONDARY, 15))
        self.tray_btn.setIconSize(QSize(15, 15))
        self.tray_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.tray_btn.setToolTip("Minimize to system tray")
        self.tray_btn.setAccessibleName("Minimize to system tray")
        self.tray_btn.clicked.connect(self.minimize_to_tray)
        header.addWidget(self.tray_btn)

        outer.addLayout(header)

        # ── Inline contextual banner (hidden unless needed) ──────────
        self.banner = InlineBanner()
        self.banner.dismissed.connect(self._sync_window_height)
        outer.addWidget(self.banner)

        # ── Stacked main / settings views ────────────────────────────
        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_main_page())
        self.stack.addWidget(self._build_settings_page())
        outer.addWidget(self.stack, 1)

        # ── Footer bar ───────────────────────────────────────────────
        footer_line = QFrame()
        footer_line.setFixedHeight(1)
        footer_line.setStyleSheet(f"background-color: {Palette.BORDER_SUBTLE};")
        outer.addWidget(footer_line)

        footer = QHBoxLayout()
        footer.setContentsMargins(2, 0, 0, 0)
        footer.setSpacing(10)

        footer.addWidget(ShortcutBadge(("Ctrl", "Alt", "G"), "Toggle"))
        footer.addWidget(ShortcutBadge(("Ctrl", "Alt", "Q"), "Quit"))
        footer.addStretch(1)

        self.quit_btn = QPushButton("Quit")
        self.quit_btn.setObjectName("QuitButton")
        self.quit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.quit_btn.setAccessibleName("Quit GestureFlow")
        self.quit_btn.setToolTip("Release camera and exit GestureFlow")
        self.quit_btn.clicked.connect(self.quit_application)
        footer.addWidget(self.quit_btn)

        outer.addLayout(footer)

    def _build_main_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(11)

        # Hero status card
        hero = QFrame()
        hero.setObjectName("Card")
        hero.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        hero.setFixedHeight(266)
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(20, 22, 20, 20)
        hero_layout.setSpacing(0)

        self.orb = AnimatedStatusOrb()
        hero_layout.addWidget(self.orb, 0, Qt.AlignmentFlag.AlignHCenter)
        hero_layout.addSpacing(12)

        self.status_headline = QLabel("Paused")
        self.status_headline.setFont(make_font(17, QFont.Weight.DemiBold, -0.3))
        self.status_headline.setFixedHeight(30)
        self.status_headline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_headline.setStyleSheet(f"color: {Palette.TEXT}; border: none;")
        hero_layout.addWidget(self.status_headline)
        hero_layout.addSpacing(3)

        self.status_subtitle = QLabel(STATUS_SUBTITLES["PAUSED"])
        self.status_subtitle.setFont(make_font(10))
        self.status_subtitle.setFixedHeight(20)
        self.status_subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_subtitle.setStyleSheet(f"color: {Palette.TEXT_SECONDARY}; border: none;")
        hero_layout.addWidget(self.status_subtitle)
        hero_layout.addSpacing(6)

        self.telemetry_label = QLabel("Local · Ready")
        self.telemetry_label.setFont(make_font(9, QFont.Weight.Medium))
        self.telemetry_label.setFixedHeight(18)
        self.telemetry_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.telemetry_label.setStyleSheet(f"color: {Palette.TEXT_MUTED}; border: none;")
        hero_layout.addWidget(self.telemetry_label)
        hero_layout.addSpacing(14)

        self.action_btn = PrimaryActionButton()
        self.action_btn.setAccessibleName("Start or pause gesture recognition")
        self.action_btn.clicked.connect(self.toggle_recognition)
        hero_layout.addWidget(self.action_btn, 0, Qt.AlignmentFlag.AlignHCenter)

        layout.addWidget(hero)

        # Speed control 1–10
        self.speed_card = SpeedControlCard(self._settings.speed_level)
        self.speed_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.speed_card.speed_changed.connect(self.set_speed_level)
        layout.addWidget(self.speed_card)

        # Gesture quick reference
        self.gesture_row = GestureGuideRow()
        layout.addWidget(self.gesture_row)

        # Optional camera preview toggle (hidden by default)
        self.preview_toggle_btn = QPushButton()
        self.preview_toggle_btn.setObjectName("PreviewToggle")
        self.preview_toggle_btn.setCheckable(True)
        self.preview_toggle_btn.setFixedHeight(38)
        self.preview_toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.preview_toggle_btn.setAccessibleName("Toggle camera preview")

        btn_layout = QHBoxLayout(self.preview_toggle_btn)
        btn_layout.setContentsMargins(12, 0, 12, 0)
        btn_layout.setSpacing(8)

        cam_icon = QLabel()
        cam_icon.setPixmap(render_ui_icon("camera", Palette.TEXT_SECONDARY, 14).pixmap(14, 14))
        btn_layout.addWidget(cam_icon)

        cam_lbl = QLabel("Camera preview")
        cam_lbl.setFont(make_font(10, QFont.Weight.Medium))
        cam_lbl.setStyleSheet(f"color: {Palette.TEXT}; border: none; background: transparent;")
        btn_layout.addWidget(cam_lbl)
        btn_layout.addStretch(1)

        self.preview_state_lbl = QLabel("Hidden")
        self.preview_state_lbl.setFont(make_font(9))
        self.preview_state_lbl.setStyleSheet(f"color: {Palette.TEXT_MUTED}; border: none; background: transparent;")
        btn_layout.addWidget(self.preview_state_lbl)

        self.preview_chevron = QLabel()
        self.preview_chevron.setPixmap(render_ui_icon("chevron_down", Palette.TEXT_MUTED, 14).pixmap(14, 14))
        btn_layout.addWidget(self.preview_chevron)

        self.preview_toggle_btn.toggled.connect(self._on_preview_toggled)
        layout.addWidget(self.preview_toggle_btn)

        # Collapsible preview drawer
        self.preview_drawer = QWidget()
        self.preview_drawer.setMaximumHeight(0)
        self.preview_drawer.setVisible(False)
        drawer_layout = QVBoxLayout(self.preview_drawer)
        drawer_layout.setContentsMargins(0, 0, 0, 0)
        drawer_layout.setSpacing(0)

        self.preview_viewport = PreviewViewport()
        drawer_layout.addWidget(self.preview_viewport)
        layout.addWidget(self.preview_drawer)

        self._preview_anim = QPropertyAnimation(self.preview_drawer, b"maximumHeight", self)
        self._preview_anim.setDuration(210)
        self._preview_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._preview_anim.finished.connect(self._on_preview_anim_finished)

        layout.addStretch(1)
        return page

    def _build_settings_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 2, 0, 0)
        layout.setSpacing(12)

        # Back title row
        title_row = QHBoxLayout()
        back_btn = QPushButton(" Back")
        back_btn.setIcon(render_ui_icon("back", Palette.TEXT_SECONDARY, 14))
        back_btn.setFont(make_font(11, QFont.Weight.Medium))
        back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        back_btn.setStyleSheet(
            f"""
            QPushButton {{
                color: {Palette.TEXT_SECONDARY};
                border: none;
                padding: 4px 8px 4px 2px;
                border-radius: 6px;
            }}
            QPushButton:hover {{
                color: {Palette.TEXT};
                background-color: {Palette.SURFACE_HOVER};
            }}
            """
        )
        back_btn.clicked.connect(lambda: self.settings_btn.setChecked(False))
        title_row.addWidget(back_btn)
        title_row.addStretch(1)

        page_title = QLabel("Preferences")
        page_title.setFont(make_font(12, QFont.Weight.DemiBold))
        page_title.setStyleSheet(f"color: {Palette.TEXT};")
        title_row.addWidget(page_title)
        layout.addLayout(title_row)

        # Preferences card
        card = QFrame()
        card.setObjectName("Card")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(16, 14, 16, 14)
        c_layout.setSpacing(14)

        # Camera index row
        cam_row = QHBoxLayout()
        cam_text = QVBoxLayout()
        cam_text.setSpacing(1)
        cam_t = QLabel("Camera device")
        cam_t.setFont(make_font(11, QFont.Weight.Medium))
        cam_sub = QLabel("Select webcam index (0 = default)")
        cam_sub.setFont(make_font(9))
        cam_sub.setStyleSheet(f"color: {Palette.TEXT_MUTED};")
        cam_text.addWidget(cam_t)
        cam_text.addWidget(cam_sub)
        cam_row.addLayout(cam_text, 1)

        self.camera_combo = StyledComboBox()
        self.camera_combo.setFixedWidth(114)
        for i in range(5):
            self.camera_combo.addItem(f"Camera {i}", i)
        self.camera_combo.setCurrentIndex(min(self._settings.camera_index, 4))
        self.camera_combo.currentIndexChanged.connect(self._on_camera_index_changed)
        cam_row.addWidget(self.camera_combo)
        c_layout.addLayout(cam_row)

        c_layout.addWidget(self._divider())

        # Minimize to tray toggle
        self.min_tray_toggle = ToggleSwitch(self._settings.minimize_to_tray)
        self.min_tray_toggle.toggled.connect(self._on_min_tray_changed)
        c_layout.addLayout(
            self._setting_row(
                "Close to system tray",
                "Keep GestureFlow running in background when closed",
                self.min_tray_toggle,
            )
        )

        c_layout.addWidget(self._divider())

        # Start minimized toggle
        self.start_min_toggle = ToggleSwitch(self._settings.start_minimized)
        self.start_min_toggle.toggled.connect(self._on_start_min_changed)
        c_layout.addLayout(
            self._setting_row(
                "Launch minimized",
                "Start quietly in the Windows system tray",
                self.start_min_toggle,
            )
        )

        c_layout.addWidget(self._divider())

        # Show preview on launch toggle
        self.preview_launch_toggle = ToggleSwitch(self._settings.show_preview_on_launch)
        self.preview_launch_toggle.toggled.connect(self._on_preview_launch_changed)
        c_layout.addLayout(
            self._setting_row(
                "Open preview on launch",
                "Off by default for distraction-free privacy",
                self.preview_launch_toggle,
            )
        )

        layout.addWidget(card)

        # Privacy & safety summary card
        info = QFrame()
        info.setObjectName("SubtleCard")
        i_layout = QVBoxLayout(info)
        i_layout.setContentsMargins(16, 13, 16, 13)
        i_layout.setSpacing(6)

        privacy = QLabel("Privacy & Safety")
        privacy.setFont(make_font(10, QFont.Weight.DemiBold))
        privacy.setStyleSheet(f"color: {Palette.TEXT}; border: none;")
        i_layout.addWidget(privacy)

        p_body = QLabel(
            "All hand tracking runs strictly on this computer. No video frames are "
            "saved, recorded, or uploaded. The camera is released whenever recognition "
            "and preview are off."
        )
        p_body.setWordWrap(True)
        p_body.setFont(make_font(9))
        p_body.setStyleSheet(f"color: {Palette.TEXT_SECONDARY}; border: none;")
        i_layout.addWidget(p_body)

        failsafe = QLabel(
            "Emergency fail-safe: flick your cursor to any screen corner to stop "
            "scrolling immediately."
        )
        failsafe.setWordWrap(True)
        failsafe.setFont(make_font(9))
        failsafe.setStyleSheet(f"color: {Palette.TEXT_MUTED}; border: none;")
        i_layout.addWidget(failsafe)

        meta = QLabel(f"{APP_NAME} v{APP_VERSION}  ·  CLI fallback: python prototype.py")
        meta.setFont(make_font(9))
        meta.setStyleSheet(f"color: {Palette.TEXT_MUTED}; border: none; padding-top: 2px;")
        i_layout.addWidget(meta)

        layout.addWidget(info)
        layout.addStretch(1)
        return page

    def _setting_row(self, title: str, subtitle: str, control: QWidget) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)
        text = QVBoxLayout()
        text.setSpacing(1)
        t = QLabel(title)
        t.setFont(make_font(11, QFont.Weight.Medium))
        s = QLabel(subtitle)
        s.setFont(make_font(9))
        s.setStyleSheet(f"color: {Palette.TEXT_MUTED};")
        text.addWidget(t)
        text.addWidget(s)
        row.addLayout(text, 1)
        row.addWidget(control, 0, Qt.AlignmentFlag.AlignVCenter)
        return row

    def _divider(self) -> QFrame:
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet(f"background-color: {Palette.BORDER_SUBTLE};")
        return line

    # --- System tray ---

    def _build_tray(self) -> None:
        self._tray = QSystemTrayIcon(create_tray_icon("paused"), self)
        self._tray.activated.connect(self._on_tray_activated)

        menu = QMenu(self)

        self._tray_status_action = QAction("Paused · Camera off", menu)
        self._tray_status_action.setEnabled(False)
        menu.addAction(self._tray_status_action)
        menu.addSeparator()

        self._tray_toggle_action = QAction("Start GestureFlow\tCtrl+Alt+G", menu)
        self._tray_toggle_action.triggered.connect(self.toggle_recognition)
        menu.addAction(self._tray_toggle_action)

        self._tray_preview_action = QAction("Show Camera Preview", menu)
        self._tray_preview_action.setCheckable(True)
        self._tray_preview_action.setChecked(self._preview_visible)
        self._tray_preview_action.triggered.connect(lambda checked: self.preview_toggle_btn.setChecked(checked))
        menu.addAction(self._tray_preview_action)

        speed_menu = menu.addMenu("Scroll Speed")
        self._tray_speed_group = QActionGroup(speed_menu)
        self._tray_speed_group.setExclusive(True)
        self._tray_speed_actions: dict[int, QAction] = {}
        for lvl in range(1, 11):
            act = QAction(f"Level {lvl}", speed_menu)
            act.setCheckable(True)
            act.setChecked(lvl == self._settings.speed_level)
            act.triggered.connect(lambda _c, level=lvl: self.set_speed_level(level))
            self._tray_speed_group.addAction(act)
            speed_menu.addAction(act)
            self._tray_speed_actions[lvl] = act

        menu.addSeparator()

        open_action = QAction("Open GestureFlow", menu)
        open_action.triggered.connect(self.restore_from_tray)
        menu.addAction(open_action)

        quit_action = QAction("Quit GestureFlow\tCtrl+Alt+Q", menu)
        quit_action.triggered.connect(self.quit_application)
        menu.addAction(quit_action)

        self._tray.setContextMenu(menu)
        self._tray.show()

    def _refresh_tray(self) -> None:
        if self._tray is None:
            return
        if self._current_status in ("SCROLL UP", "SCROLL DOWN"):
            icon_state = "scrolling"
        elif self._current_status == "CONFIRMING":
            icon_state = "confirming"
        elif self._current_status in ("FAILSAFE", "ERROR"):
            icon_state = "error"
        elif self._camera_active:
            icon_state = "active"
        else:
            icon_state = "paused"

        self._tray.setIcon(create_tray_icon(icon_state))
        cam_txt = "Camera on" if self._camera_active else "Camera off"
        headline = STATUS_HEADLINES.get(self._current_status, self._current_status.title())
        self._tray.setToolTip(f"{APP_NAME} — {headline} ({cam_txt})")
        self._tray_status_action.setText(f"{headline}  ·  {cam_txt}")

        if self._enabled:
            self._tray_toggle_action.setText("Pause GestureFlow\tCtrl+Alt+G")
        elif self._has_started_once:
            self._tray_toggle_action.setText("Resume GestureFlow\tCtrl+Alt+G")
        else:
            self._tray_toggle_action.setText("Start GestureFlow\tCtrl+Alt+G")

        self._tray_preview_action.blockSignals(True)
        self._tray_preview_action.setChecked(self._preview_visible)
        self._tray_preview_action.blockSignals(False)

        act = self._tray_speed_actions.get(self._settings.speed_level)
        if act is not None:
            act.blockSignals(True)
            act.setChecked(True)
            act.blockSignals(False)

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.restore_from_tray()

    # --- Worker wiring ---

    def _connect_worker(self) -> None:
        self._worker.state_changed.connect(self._on_state_changed)
        self._worker.camera_active_changed.connect(self._on_camera_active_changed)
        self._worker.metrics_updated.connect(self._on_metrics_updated)
        self._worker.frame_ready.connect(self._on_frame_ready)
        self._worker.error_occurred.connect(self._on_error)
        self._worker.failsafe_triggered.connect(self._on_failsafe)
        self._worker.quit_requested.connect(self.quit_application)

    # --- Public actions ---

    def toggle_recognition(self) -> None:
        new_enabled = not self._worker.is_enabled
        if new_enabled:
            self.banner.hide_banner()
            self._has_started_once = True
        self._worker.set_enabled(new_enabled)

    def set_speed_level(self, level: int) -> None:
        lvl = clamp_speed_level(level)
        self._settings.speed_level = lvl
        self.speed_card.set_level(lvl, emit=False)
        self._worker.set_speed_level(lvl)
        self._store.save(self._settings)
        self._refresh_tray()

    def minimize_to_tray(self) -> None:
        if self._tray is None:
            self.showMinimized()
            return
        self._save_position()
        self.hide()
        if not self._settings.tray_hint_shown:
            self._settings.tray_hint_shown = True
            self._store.save(self._settings)
            self._tray.showMessage(
                APP_NAME,
                "Running in the system tray. Press Ctrl+Alt+G to toggle or Ctrl+Alt+Q to quit.",
                QSystemTrayIcon.MessageIcon.Information,
                3200,
            )

    def restore_from_tray(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def quit_application(self) -> None:
        if self._quitting:
            return
        self._quitting = True
        self._save_position()
        self._stop_worker()
        if self._tray is not None:
            self._tray.hide()
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def should_start_minimized(self) -> bool:
        return bool(self._settings.start_minimized and self._tray is not None)

    # --- Slot handlers ---

    def _on_state_changed(self, code: str, label: str, enabled: bool) -> None:
        self._current_status = code
        self._current_label = label
        self._enabled = enabled
        if enabled:
            self._has_started_once = True

        self.orb.set_state(code)
        self.status_headline.setText(STATUS_HEADLINES.get(code, code.title()))
        self.status_subtitle.setText(STATUS_SUBTITLES.get(code, label))
        self.action_btn.set_running(enabled, resuming=self._has_started_once)
        self.gesture_row.highlight_state(code if enabled else "")

        if not enabled:
            self._fps = 0.0
            if code == "PAUSED":
                self.telemetry_label.setText("Local · Ready")
            elif code == "FAILSAFE":
                self.telemetry_label.setText("Emergency fail-safe active")
            elif code == "ERROR":
                self.telemetry_label.setText("Camera stopped · Safe")
            else:
                self.telemetry_label.setText(label)

        self._refresh_tray()

    def _on_camera_active_changed(self, active: bool) -> None:
        self._camera_active = active
        self.camera_badge.set_active(active)
        if not active:
            self.preview_viewport.clear_frame(
                "Camera off — released" if not self._preview_visible else "Opening local camera…"
            )
        self._refresh_tray()

    def _on_metrics_updated(self, fps: float, rate: float) -> None:
        self._fps = fps
        self._rate = rate
        if self._camera_active and fps > 0:
            self.telemetry_label.setText(f"{fps:.0f} fps  ·  {rate:g} ticks/s")
        elif self._enabled:
            self.telemetry_label.setText(f"{rate:g} ticks/s")
        else:
            self.telemetry_label.setText("Local · Ready")

    def _on_frame_ready(self, image: QImage) -> None:
        if self._preview_visible:
            self.preview_viewport.set_frame(image)

    def _on_error(self, kind: str, message: str) -> None:
        severity = "warning" if kind in ("hotkey", "failsafe") else "error"
        self.banner.show_message(message, severity=severity)
        if kind == "camera" and self._preview_visible:
            self._apply_preview_state(False, animate=True, save=False)
        else:
            self._sync_window_height()

    def _on_failsafe(self) -> None:
        if self._tray is not None:
            self._tray.showMessage(
                f"{APP_NAME} — Emergency Stop",
                "Scrolling stopped because the cursor reached a screen corner.",
                QSystemTrayIcon.MessageIcon.Warning,
                3500,
            )

    def _on_preview_toggled(self, checked: bool) -> None:
        self._apply_preview_state(checked, animate=True, save=False)

    def _apply_preview_state(self, visible: bool, *, animate: bool, save: bool) -> None:
        self._preview_visible = bool(visible)
        self.preview_toggle_btn.blockSignals(True)
        self.preview_toggle_btn.setChecked(self._preview_visible)
        self.preview_toggle_btn.blockSignals(False)
        self.preview_state_lbl.setText("Visible" if self._preview_visible else "Hidden")
        self.preview_chevron.setPixmap(
            render_ui_icon("chevron_up" if self._preview_visible else "chevron_down", Palette.TEXT_MUTED, 14).pixmap(14, 14)
        )

        if not self._preview_visible:
            self.preview_viewport.clear_frame("Camera preview is hidden")

        self._worker.set_preview_enabled(self._preview_visible)

        if save:
            self._settings.show_preview_on_launch = self._preview_visible
            self._store.save(self._settings)

        target_h = PREVIEW_EXPANDED_HEIGHT if self._preview_visible else 0
        if animate:
            if self._preview_visible:
                self.preview_drawer.setVisible(True)
                self._sync_window_height()
            self._preview_anim.stop()
            self._preview_anim.setStartValue(self.preview_drawer.maximumHeight())
            self._preview_anim.setEndValue(target_h)
            self._preview_anim.start()
        else:
            self.preview_drawer.setVisible(self._preview_visible)
            self.preview_drawer.setMaximumHeight(target_h)
            self._sync_window_height()

        self._refresh_tray()

    def _sync_window_height(self) -> None:
        self.setMinimumHeight(BASE_HEIGHT)
        root_layout = self.centralWidget().layout() if self.centralWidget() else None
        if root_layout is not None:
            root_layout.activate()
        page_layout = self.stack.currentWidget().layout() if self.stack.currentWidget() else None
        if page_layout is not None:
            page_layout.activate()
        banner_h = (self.banner.sizeHint().height() + 12) if not self.banner.isHidden() else 0
        preview_h = (PREVIEW_EXPANDED_HEIGHT + 12) if self._preview_visible else 0
        target_h = BASE_HEIGHT + banner_h + preview_h
        self.setMinimumHeight(target_h)
        self.resize(WINDOW_WIDTH, target_h)

    def _on_preview_anim_finished(self) -> None:
        if not self._preview_visible:
            self.preview_drawer.setVisible(False)
        self._sync_window_height()

    def _toggle_settings_view(self, show_settings: bool) -> None:
        self.stack.setCurrentIndex(1 if show_settings else 0)
        self.settings_btn.setIcon(
            render_ui_icon("sliders", Palette.ACCENT_GLOW if show_settings else Palette.TEXT_SECONDARY, 15)
        )

    def _on_camera_index_changed(self, _idx: int) -> None:
        cam_index = int(self.camera_combo.currentData())
        self._settings.camera_index = cam_index
        self._worker.set_camera_index(cam_index)
        self._store.save(self._settings)

    def _on_min_tray_changed(self, checked: bool) -> None:
        self._settings.minimize_to_tray = checked
        self._store.save(self._settings)

    def _on_start_min_changed(self, checked: bool) -> None:
        self._settings.start_minimized = checked
        self._store.save(self._settings)

    def _on_preview_launch_changed(self, checked: bool) -> None:
        self._settings.show_preview_on_launch = checked
        self._store.save(self._settings)

    # --- Geometry & lifecycle ---

    def _restore_position(self) -> None:
        x, y = self._settings.window_x, self._settings.window_y
        if x is None or y is None:
            return
        for screen in QApplication.screens():
            avail = screen.availableGeometry()
            if avail.contains(x + 60, y + 40):
                self.move(x, y)
                return

    def _save_position(self) -> None:
        if self.isVisible() and not self.isMinimized():
            pos = self.pos()
            self._settings.window_x = pos.x()
            self._settings.window_y = pos.y()
            self._store.save(self._settings)

    def _stop_worker(self) -> None:
        self._worker.request_stop()
        if self._worker.isRunning():
            self._worker.wait(4000)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if not self._dwm_applied:
            self._dwm_applied = True
            apply_windows_dark_titlebar(int(self.winId()))

    def closeEvent(self, event: QCloseEvent) -> None:
        if not self._quitting and self._settings.minimize_to_tray and self._tray is not None:
            event.ignore()
            self.minimize_to_tray()
            return
        self._quitting = True
        self._save_position()
        self._stop_worker()
        if self._tray is not None:
            self._tray.hide()
        event.accept()
