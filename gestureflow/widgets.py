"""Polished, custom-painted PySide6 components inspired by Apple, Linear, and Raycast."""
from __future__ import annotations

import math

from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QTimer,
    Property,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from gestureflow.icons import render_ui_icon
from gestureflow.settings import level_to_ticks_per_second
from gestureflow.theme import Palette, make_font


class CameraActivityBadge(QWidget):
    """Unmistakable Apple-style privacy pill showing whether the camera is actively capturing."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._active = False
        self._pulse = 0.0
        self.setFixedHeight(26)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setAccessibleName("Camera activity indicator")

        self._timer = QTimer(self)
        self._timer.setInterval(45)
        self._timer.timeout.connect(self._tick)

        self._text = "Camera off"
        self.setToolTip("Camera is released and not capturing.")
        self._update_width()

    @property
    def active(self) -> bool:
        return self._active

    def set_active(self, active: bool) -> None:
        active = bool(active)
        if active == self._active:
            return
        self._active = active
        self._text = "Camera on" if active else "Camera off"
        self.setToolTip(
            "Webcam is actively capturing locally. No video is recorded or uploaded."
            if active
            else "Camera is released and not capturing."
        )
        if active:
            self._pulse = 0.0
            self._timer.start()
        else:
            self._timer.stop()
            self._pulse = 0.0
        self._update_width()
        self.update()

    def _tick(self) -> None:
        self._pulse = (self._pulse + 0.11) % (2.0 * math.pi)
        self.update()

    def _update_width(self) -> None:
        fm = self.fontMetrics()
        font = make_font(10, QFontWeight.Medium)
        self.setFont(font)
        w = self.fontMetrics().horizontalAdvance(self._text) + 32
        self.setFixedWidth(max(92, w))

    def sizeHint(self) -> QSize:
        return QSize(self.width(), 26)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        if self._active:
            bg = QColor(Palette.GREEN_SOFT)
            border = QColor(Palette.GREEN_BORDER)
            text_color = QColor("#86EFAC")
            dot_color = QColor(Palette.GREEN)
        else:
            bg = QColor(Palette.SURFACE_ELEVATED)
            border = QColor(Palette.BORDER)
            text_color = QColor(Palette.TEXT_MUTED)
            dot_color = QColor("#565D70")

        p.setBrush(bg)
        p.setPen(QPen(border, 1.0))
        p.drawRoundedRect(rect, 13.0, 13.0)

        # Privacy indicator dot
        dot_cx = 13.5
        dot_cy = self.height() / 2.0
        if self._active:
            halo_alpha = int(50 + 55 * (0.5 + 0.5 * math.sin(self._pulse)))
            halo_r = 5.0 + 1.8 * (0.5 + 0.5 * math.sin(self._pulse))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(34, 197, 94, halo_alpha))
            p.drawEllipse(QPointF(dot_cx, dot_cy), halo_r, halo_r)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(dot_color)
        p.drawEllipse(QPointF(dot_cx, dot_cy), 3.3, 3.3)

        p.setPen(text_color)
        p.setFont(make_font(9, QFontWeight.Medium))
        text_rect = QRectF(23.0, 0.0, self.width() - 30.0, self.height())
        p.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self._text)


class _QFontWeightCompat:
    from PySide6.QtGui import QFont

    Normal = QFont.Weight.Normal
    Medium = QFont.Weight.Medium
    DemiBold = QFont.Weight.DemiBold
    Bold = QFont.Weight.Bold


QFontWeight = _QFontWeightCompat


class AnimatedStatusOrb(QWidget):
    """Minimal luminous orb communicating live gesture state at a glance."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._state = "PAUSED"
        self._phase = 0.0
        self.setFixedSize(96, 96)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._advance)

    @property
    def state(self) -> str:
        return self._state

    def set_state(self, code: str) -> None:
        if code == self._state:
            return
        self._state = code
        if code in ("SCROLL UP", "SCROLL DOWN", "CONFIRMING", "STARTING", "IDLE", "NO HAND"):
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()
            self._phase = 0.0
        self.update()

    def _advance(self) -> None:
        speed = 0.14 if self._state in ("SCROLL UP", "SCROLL DOWN", "STARTING") else 0.065
        self._phase = (self._phase + speed) % (2.0 * math.pi)
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        cx = self.width() / 2.0
        cy = self.height() / 2.0
        center = QPointF(cx, cy)
        wave = 0.5 + 0.5 * math.sin(self._phase)

        st = self._state
        if st in ("SCROLL UP", "SCROLL DOWN"):
            accent = QColor(Palette.ACCENT_GLOW)
            ring_color = QColor(Palette.ACCENT)
            glow_alpha = int(52 + 44 * wave)
            core_top = QColor("#292452")
            core_bot = QColor("#16142A")
        elif st == "CONFIRMING":
            accent = QColor(Palette.AMBER)
            ring_color = QColor(Palette.AMBER)
            glow_alpha = int(38 + 34 * wave)
            core_top = QColor("#2A2213")
            core_bot = QColor("#19150E")
        elif st in ("IDLE", "STARTING"):
            accent = QColor(Palette.GREEN if st == "IDLE" else Palette.ACCENT)
            ring_color = QColor(accent)
            glow_alpha = int(26 + 22 * wave)
            core_top = QColor("#192221" if st == "IDLE" else "#1D1B30")
            core_bot = QColor("#121619")
        elif st == "NO HAND":
            accent = QColor(Palette.TEXT_SECONDARY)
            ring_color = QColor("#383E4F")
            glow_alpha = int(16 + 10 * wave)
            core_top = QColor("#1B1E27")
            core_bot = QColor("#13151C")
        elif st in ("FAILSAFE", "ERROR"):
            accent = QColor(Palette.RED)
            ring_color = QColor(Palette.RED)
            glow_alpha = 46
            core_top = QColor("#2C1719")
            core_bot = QColor("#191012")
        else:  # PAUSED
            accent = QColor(Palette.TEXT_MUTED)
            ring_color = QColor(Palette.BORDER_STRONG)
            glow_alpha = 0
            core_top = QColor("#1A1D25")
            core_bot = QColor("#12141A")

        # Soft atmospheric halo
        if glow_alpha > 0:
            halo_r = 43.0 + (3.5 * wave if st in ("SCROLL UP", "SCROLL DOWN") else 1.8 * wave)
            glow = QRadialGradient(center, halo_r)
            c0 = QColor(accent)
            c0.setAlpha(glow_alpha)
            c1 = QColor(accent)
            c1.setAlpha(0)
            glow.setColorAt(0.35, c0)
            glow.setColorAt(1.0, c1)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(glow)
            p.drawEllipse(center, halo_r, halo_r)

        # Outer hairline orbit ring
        outer_r = 34.0
        orbit_pen = QPen(ring_color, 1.35)
        if st == "NO HAND":
            orbit_pen.setStyle(Qt.PenStyle.DashLine)
            orbit_pen.setDashPattern([4, 4])
        else:
            c = QColor(ring_color)
            c.setAlpha(155 if st in ("SCROLL UP", "SCROLL DOWN", "CONFIRMING", "FAILSAFE", "ERROR") else 95)
            orbit_pen.setColor(c)
        p.setPen(orbit_pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(center, outer_r, outer_r)

        # Inner obsidian core disc
        core_r = 26.5
        core_grad = QLinearGradient(QPointF(cx, cy - core_r), QPointF(cx, cy + core_r))
        core_grad.setColorAt(0.0, core_top)
        core_grad.setColorAt(1.0, core_bot)
        p.setBrush(core_grad)
        p.setPen(QPen(QColor(255, 255, 255, 24), 1.0))
        p.drawEllipse(center, core_r, core_r)

        # Center glyph
        if st == "SCROLL UP":
            offset = -2.8 * math.sin(self._phase)
            pen = QPen(accent, 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawLine(QPointF(cx, cy + 8.5 + offset), QPointF(cx, cy - 8.0 + offset))
            path = QPainterPath()
            path.moveTo(cx - 6.8, cy - 1.5 + offset)
            path.lineTo(cx, cy - 8.5 + offset)
            path.lineTo(cx + 6.8, cy - 1.5 + offset)
            p.drawPath(path)
        elif st == "SCROLL DOWN":
            offset = 2.8 * math.sin(self._phase)
            pen = QPen(accent, 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawLine(QPointF(cx, cy - 8.5 + offset), QPointF(cx, cy + 8.0 + offset))
            path = QPainterPath()
            path.moveTo(cx - 6.8, cy + 1.5 + offset)
            path.lineTo(cx, cy + 8.5 + offset)
            path.lineTo(cx + 6.8, cy + 1.5 + offset)
            p.drawPath(path)
        elif st == "CONFIRMING":
            arc_pen = QPen(accent, 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            p.setPen(arc_pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            r = 10.5
            start_angle = int((-self._phase * 180 / math.pi) * 16)
            p.drawArc(QRectF(cx - r, cy - r, r * 2, r * 2), start_angle, 220 * 16)
        elif st == "STARTING":
            arc_pen = QPen(accent, 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            p.setPen(arc_pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            r = 10.0
            start_angle = int((-self._phase * 220 / math.pi) * 16)
            p.drawArc(QRectF(cx - r, cy - r, r * 2, r * 2), start_angle, 130 * 16)
        elif st == "IDLE":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(Palette.GREEN))
            p.drawEllipse(center, 5.2, 5.2)
            ring = QPen(QColor(34, 197, 94, int(90 + 60 * wave)), 1.6)
            p.setPen(ring)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(center, 10.0, 10.0)
        elif st == "NO HAND":
            p.setPen(QPen(QColor(Palette.TEXT_MUTED), 1.8))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(center, 7.0, 7.0)
        elif st in ("FAILSAFE", "ERROR"):
            pen = QPen(accent, 2.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawLine(QPointF(cx, cy - 8.5), QPointF(cx, cy + 2.0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(accent)
            p.drawEllipse(QPointF(cx, cy + 7.5), 1.8, 1.8)
        else:  # PAUSED
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(Palette.TEXT_SECONDARY))
            p.drawRoundedRect(QRectF(cx - 6.8, cy - 7.8, 4.4, 15.6), 1.8, 1.8)
            p.drawRoundedRect(QRectF(cx + 2.4, cy - 7.8, 4.4, 15.6), 1.8, 1.8)


class PrimaryActionButton(QPushButton):
    """Tactile Start / Pause / Resume primary button with smooth hover transitions."""

    def __init__(self, parent=None) -> None:
        super().__init__("Start", parent)
        self._running = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(42)
        self.setMinimumWidth(168)
        self.setFont(make_font(12, QFontWeight.DemiBold))
        self.setIconSize(QSize(15, 15))
        self.set_running(False)

    def set_running(self, running: bool, resuming: bool = False) -> None:
        self._running = running
        if running:
            self.setText("  Pause")
            self.setIcon(render_ui_icon("pause", Palette.TEXT, 14))
            self.setStyleSheet(
                f"""
                QPushButton {{
                    background-color: {Palette.SURFACE_ELEVATED};
                    color: {Palette.TEXT};
                    border: 1px solid {Palette.BORDER_STRONG};
                    border-radius: 11px;
                    padding: 0 22px;
                }}
                QPushButton:hover {{
                    background-color: {Palette.SURFACE_HOVER};
                    border: 1px solid #41475A;
                }}
                QPushButton:pressed {{
                    background-color: {Palette.SURFACE};
                }}
                QPushButton:focus {{
                    border: 1px solid {Palette.ACCENT};
                }}
                """
            )
        else:
            self.setText("  Resume" if resuming else "  Start")
            self.setIcon(render_ui_icon("play", "#FFFFFF", 14))
            self.setStyleSheet(
                f"""
                QPushButton {{
                    background-color: {Palette.ACCENT};
                    color: #FFFFFF;
                    border: 1px solid #968BFA;
                    border-radius: 11px;
                    padding: 0 24px;
                }}
                QPushButton:hover {{
                    background-color: {Palette.ACCENT_HOVER};
                    border: 1px solid #B0A8FC;
                }}
                QPushButton:pressed {{
                    background-color: {Palette.ACCENT_PRESSED};
                }}
                QPushButton:focus {{
                    border: 2px solid #C6C0FF;
                }}
                """
            )


class SpeedSlider(QSlider):
    """Custom-painted precision 1–10 slider with subtle violet fill and detent ticks."""

    def __init__(self, parent=None) -> None:
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setRange(1, 10)
        self.setSingleStep(1)
        self.setPageStep(1)
        self.setTickInterval(1)
        self.setFixedHeight(28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName("Scroll speed")
        self._hovered = False
        self.setMouseTracking(True)

    def enterEvent(self, event) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            margin = 11.0
            span = max(1.0, self.width() - 2 * margin)
            ratio = max(0.0, min(1.0, (event.position().x() - margin) / span))
            val = self.minimum() + round(ratio * (self.maximum() - self.minimum()))
            self.setValue(val)
            self.sliderPressed.emit()
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        margin = 11.0
        track_h = 5.0
        cy = self.height() / 2.0
        track_w = max(1.0, self.width() - 2 * margin)
        track_rect = QRectF(margin, cy - track_h / 2.0, track_w, track_h)

        # Base sunken track
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(Palette.WELL))
        p.drawRoundedRect(track_rect, track_h / 2.0, track_h / 2.0)

        # Hairline outline
        p.setPen(QPen(QColor(Palette.BORDER), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(track_rect, track_h / 2.0, track_h / 2.0)

        # Active progress fill
        ratio = (self.value() - self.minimum()) / max(1, (self.maximum() - self.minimum()))
        knob_x = margin + ratio * track_w
        if ratio > 0:
            fill_rect = QRectF(margin, cy - track_h / 2.0, max(track_h, knob_x - margin), track_h)
            grad = QLinearGradient(fill_rect.topLeft(), fill_rect.topRight())
            grad.setColorAt(0.0, QColor("#5F53D9"))
            grad.setColorAt(1.0, QColor(Palette.ACCENT_GLOW))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(grad)
            p.drawRoundedRect(fill_rect, track_h / 2.0, track_h / 2.0)

        # Subtle detent ticks
        for step in range(self.minimum(), self.maximum() + 1):
            t_ratio = (step - self.minimum()) / max(1, (self.maximum() - self.minimum()))
            tx = margin + t_ratio * track_w
            if abs(tx - knob_x) < 9.0:
                continue
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 58 if step <= self.value() else 26))
            p.drawEllipse(QPointF(tx, cy), 1.25, 1.25)

        # Thumb halo
        if self._hovered or self.isSliderDown() or self.hasFocus():
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(124, 111, 246, 72 if self.isSliderDown() else 46))
            p.drawEllipse(QPointF(knob_x, cy), 11.5, 11.5)

        # Crisp tactile thumb
        knob_r = 7.5 if self._hovered or self.isSliderDown() else 6.8
        p.setBrush(QColor("#F4F5F8"))
        p.setPen(QPen(QColor(Palette.ACCENT if self.isSliderDown() else "#2C3140"), 1.5))
        p.drawEllipse(QPointF(knob_x, cy), knob_r, knob_r)


class SpeedControlCard(QFrame):
    """Elevated card containing the live 1–10 scroll speed slider and tabular readout."""

    speed_changed = Signal(int)

    def __init__(self, initial_level: int = 2, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 13, 16, 12)
        layout.setSpacing(8)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        title = QLabel("Scroll speed")
        title.setFont(make_font(11, QFontWeight.Medium))
        title.setStyleSheet(f"color: {Palette.TEXT};")
        header.addWidget(title)
        header.addStretch(1)

        self.readout = QLabel()
        self.readout.setFont(make_font(11, QFontWeight.Medium))
        self.readout.setStyleSheet(f"color: {Palette.TEXT_SECONDARY};")
        header.addWidget(self.readout)
        layout.addLayout(header)

        self.slider = SpeedSlider()
        self.slider.setValue(initial_level)
        self.slider.valueChanged.connect(self._on_changed)
        layout.addWidget(self.slider)

        labels = QHBoxLayout()
        labels.setContentsMargins(2, 0, 2, 0)
        low = QLabel("Precise")
        low.setFont(make_font(9))
        low.setStyleSheet(f"color: {Palette.TEXT_MUTED};")
        high = QLabel("Rapid")
        high.setFont(make_font(9))
        high.setStyleSheet(f"color: {Palette.TEXT_MUTED};")
        labels.addWidget(low)
        labels.addStretch(1)
        labels.addWidget(high)
        layout.addLayout(labels)

        self._update_readout(initial_level)

    def set_level(self, level: int, emit: bool = False) -> None:
        self.slider.blockSignals(not emit)
        self.slider.setValue(level)
        self.slider.blockSignals(False)
        self._update_readout(self.slider.value())

    def level(self) -> int:
        return self.slider.value()

    def _on_changed(self, value: int) -> None:
        self._update_readout(value)
        self.speed_changed.emit(value)

    def _update_readout(self, level: int) -> None:
        ticks = level_to_ticks_per_second(level)
        rate_str = f"{ticks:g}"
        self.readout.setText(f"{level} / 10  ·  {rate_str} ticks/s")


class GestureChip(QFrame):
    """Subtle reactive pill describing one gesture rule."""

    def __init__(self, icon_name: str, gesture: str, action: str, parent=None) -> None:
        super().__init__(parent)
        self._icon_name = icon_name
        self._active = False
        self.setFixedHeight(34)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 10, 0)
        layout.setSpacing(6)

        self._icon_label = QLabel()
        self._icon_label.setFixedSize(14, 14)
        layout.addWidget(self._icon_label)

        self._gesture = QLabel(gesture)
        self._gesture.setFont(make_font(10, QFontWeight.Medium))
        layout.addWidget(self._gesture)

        self._action = QLabel(action)
        self._action.setFont(make_font(9))
        layout.addWidget(self._action)

        self.set_active(False)

    def set_active(self, active: bool) -> None:
        self._active = active
        if active:
            self.setStyleSheet(
                f"""
                QFrame {{
                    background-color: {Palette.ACCENT_SOFT};
                    border: 1px solid {Palette.ACCENT_BORDER};
                    border-radius: 9px;
                }}
                """
            )
            self._icon_label.setPixmap(render_ui_icon(self._icon_name, Palette.ACCENT_GLOW, 13).pixmap(13, 13))
            self._gesture.setStyleSheet(f"color: {Palette.TEXT}; border: none; background: transparent;")
            self._action.setStyleSheet(f"color: {Palette.ACCENT_GLOW}; border: none; background: transparent;")
        else:
            self.setStyleSheet(
                f"""
                QFrame {{
                    background-color: {Palette.SURFACE};
                    border: 1px solid {Palette.BORDER_SUBTLE};
                    border-radius: 9px;
                }}
                """
            )
            self._icon_label.setPixmap(render_ui_icon(self._icon_name, Palette.TEXT_MUTED, 13).pixmap(13, 13))
            self._gesture.setStyleSheet(f"color: #C2C8D6; border: none; background: transparent;")
            self._action.setStyleSheet(f"color: {Palette.TEXT_MUTED}; border: none; background: transparent;")


class GestureGuideRow(QWidget):
    """Minimal reactive reference strip preserving exact gesture semantics."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.up_chip = GestureChip("arrow_up", "Index", "Up")
        self.down_chip = GestureChip("arrow_down", "Thumb", "Down")
        self.stop_chip = GestureChip("stop", "Other", "Stop")

        layout.addWidget(self.up_chip, 1)
        layout.addWidget(self.down_chip, 1)
        layout.addWidget(self.stop_chip, 1)

    def highlight_state(self, status_code: str) -> None:
        self.up_chip.set_active(status_code == "SCROLL UP")
        self.down_chip.set_active(status_code == "SCROLL DOWN")
        self.stop_chip.set_active(status_code in ("NO HAND", "IDLE"))


class ShortcutBadge(QWidget):
    """Compact Linear/Raycast-style keyboard shortcut cluster."""

    def __init__(self, keys: tuple[str, ...], caption: str, parent=None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)

        for key in keys:
            cap = QLabel(key)
            cap.setObjectName("Keycap")
            cap.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(cap)

        lbl = QLabel(caption)
        lbl.setFont(make_font(9))
        lbl.setStyleSheet(f"color: {Palette.TEXT_MUTED}; padding-left: 3px;")
        layout.addWidget(lbl)


class ToggleSwitch(QAbstractButton):
    """Smooth animated pill toggle switch."""

    def __init__(self, checked: bool = False, parent=None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(38, 22)
        self._pos = 1.0 if checked else 0.0

        self._anim = QPropertyAnimation(self, b"knob_pos", self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.setChecked(checked)
        self.toggled.connect(self._animate_to)

    def _get_knob_pos(self) -> float:
        return self._pos

    def _set_knob_pos(self, val: float) -> None:
        self._pos = float(val)
        self.update()

    knob_pos = Property(float, _get_knob_pos, _set_knob_pos)

    def _animate_to(self, checked: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(1.0 if checked else 0.0)
        self._anim.start()

    def setChecked(self, checked: bool) -> None:
        super().setChecked(checked)
        self._anim.stop()
        self._pos = 1.0 if checked else 0.0
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        off_c = QColor(Palette.SURFACE_HOVER)
        on_c = QColor(Palette.ACCENT)
        r = int(off_c.red() + (on_c.red() - off_c.red()) * self._pos)
        g = int(off_c.green() + (on_c.green() - off_c.green()) * self._pos)
        b = int(off_c.blue() + (on_c.blue() - off_c.blue()) * self._pos)

        p.setBrush(QColor(r, g, b))
        p.setPen(QPen(QColor(Palette.ACCENT_BORDER if self._pos > 0.5 else Palette.BORDER_STRONG), 1.0))
        p.drawRoundedRect(rect, 10.5, 10.5)

        knob_r = 7.2
        x = 11.0 + self._pos * (self.width() - 22.0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#F4F5F8"))
        p.drawEllipse(QPointF(x, self.height() / 2.0), knob_r, knob_r)


class InlineBanner(QFrame):
    """Contextual inline alert banner for fail-safe, camera, model, or hotkey notices."""

    dismissed = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setVisible(False)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 9, 8, 9)
        layout.setSpacing(8)

        self._icon = QLabel()
        self._icon.setFixedSize(16, 16)
        layout.addWidget(self._icon, 0, Qt.AlignmentFlag.AlignTop)

        self._message = QLabel()
        self._message.setFont(make_font(10))
        self._message.setWordWrap(True)
        layout.addWidget(self._message, 1)

        close_btn = QPushButton()
        close_btn.setFixedSize(22, 22)
        close_btn.setIcon(render_ui_icon("close", Palette.TEXT_MUTED, 12))
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet("QPushButton { border: none; border-radius: 5px; } QPushButton:hover { background: rgba(255,255,255,0.07); }")
        close_btn.clicked.connect(self.hide_banner)
        layout.addWidget(close_btn, 0, Qt.AlignmentFlag.AlignTop)

    def show_message(self, message: str, severity: str = "error") -> None:
        if severity == "warning":
            bg, border, icon_c, text_c = Palette.AMBER_SOFT, Palette.AMBER_BORDER, Palette.AMBER, "#F3D38D"
        else:
            bg, border, icon_c, text_c = Palette.RED_SOFT, Palette.RED_BORDER, Palette.RED, "#FCA5A5"

        self.setStyleSheet(
            f"""
            QFrame {{
                background-color: {bg};
                border: 1px solid {border};
                border-radius: 10px;
            }}
            """
        )
        self._icon.setPixmap(render_ui_icon("alert", icon_c, 15).pixmap(15, 15))
        self._message.setText(message)
        self._message.setStyleSheet(f"color: {text_c}; border: none; background: transparent;")
        self.setVisible(True)

    def hide_banner(self) -> None:
        self.setVisible(False)
        self.dismissed.emit()


class PreviewViewport(QWidget):
    """Aspect-ratio-preserving rounded camera preview canvas with subtle privacy watermark."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._image: QImage | None = None
        self._placeholder = "Opening local camera…"
        self.setFixedHeight(216)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_frame(self, image: QImage) -> None:
        self._image = image
        self.update()

    def clear_frame(self, placeholder: str = "Camera preview is hidden") -> None:
        self._image = None
        self._placeholder = placeholder
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        rect = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        clip = QPainterPath()
        clip.addRoundedRect(rect, 11.0, 11.0)
        p.fillPath(clip, QColor(Palette.WELL))

        if self._image is not None and not self._image.isNull():
            p.save()
            p.setClipPath(clip)
            pm = QPixmap.fromImage(self._image)
            scaled = pm.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2
            p.drawPixmap(x, y, scaled)

            # Subtle dark scrim at bottom for privacy caption readability
            scrim = QLinearGradient(0, self.height() - 36, 0, self.height())
            scrim.setColorAt(0.0, QColor(0, 0, 0, 0))
            scrim.setColorAt(1.0, QColor(8, 9, 13, 180))
            p.fillRect(QRectF(0, self.height() - 36, self.width(), 36), scrim)

            p.setPen(QColor(236, 238, 244, 210))
            p.setFont(make_font(9, QFontWeight.Medium))
            p.drawText(
                QRectF(12, self.height() - 28, self.width() - 24, 22),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                "Local only  ·  Not recorded",
            )
            p.restore()
        else:
            p.setPen(QColor(Palette.TEXT_MUTED))
            p.setFont(make_font(10))
            p.drawText(rect, Qt.AlignmentFlag.AlignCenter, self._placeholder)

        p.setPen(QPen(QColor(Palette.BORDER), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(rect, 11.0, 11.0)


class StyledComboBox(QComboBox):
    """QComboBox with a crisp vector chevron indicator."""

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        cx = self.width() - 14.0
        cy = self.height() / 2.0
        pen = QPen(QColor(Palette.TEXT_SECONDARY), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        path = QPainterPath()
        path.moveTo(cx - 4.0, cy - 2.0)
        path.lineTo(cx, cy + 2.2)
        path.lineTo(cx + 4.0, cy - 2.0)
        p.drawPath(path)
