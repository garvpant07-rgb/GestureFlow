"""Generate bespoke dark graphite + violet Inno Setup wizard bitmaps."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
    QImage,
    QLinearGradient,
    QPainter,
    QPen,
    QRadialGradient,
)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gestureflow.icons import render_app_icon_pixmap


def _save_bmp(img: QImage, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # 24-bit RGB BMP for universal Inno Setup compatibility.
    rgb = img.convertToFormat(QImage.Format.Format_RGB888)
    rgb.save(str(path), "BMP")


def build_large_wizard(out: Path) -> None:
    w, h = 164, 314
    img = QImage(w, h, QImage.Format.Format_RGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    bg = QLinearGradient(0, 0, w, h)
    bg.setColorAt(0.0, QColor("#171923"))
    bg.setColorAt(0.55, QColor("#101116"))
    bg.setColorAt(1.0, QColor("#0B0C10"))
    p.fillRect(0, 0, w, h, bg)

    # Subtle violet glow near icon
    glow = QRadialGradient(QPointF(w * 0.5, 118), 110)
    glow.setColorAt(0.0, QColor(124, 111, 246, 82))
    glow.setColorAt(0.6, QColor(90, 76, 200, 22))
    glow.setColorAt(1.0, QColor(0, 0, 0, 0))
    p.fillRect(0, 0, w, h, glow)

    # Subtle right-edge separator
    p.setPen(QPen(QColor("#232734"), 1.0))
    p.drawLine(w - 1, 0, w - 1, h)

    # Centered GestureFlow app icon
    icon_pm = render_app_icon_pixmap(84)
    p.drawPixmap(int((w - 84) / 2), 76, icon_pm)

    # Subtle horizontal accent line
    line_grad = QLinearGradient(34, 186, w - 34, 186)
    line_grad.setColorAt(0.0, QColor(124, 111, 246, 0))
    line_grad.setColorAt(0.5, QColor(141, 130, 250, 170))
    line_grad.setColorAt(1.0, QColor(124, 111, 246, 0))
    p.setPen(QPen(line_grad, 1.2))
    p.drawLine(34, 186, w - 34, 186)

    p.end()
    _save_bmp(img, out)


def build_small_wizard(out: Path) -> None:
    w, h = 55, 55
    img = QImage(w, h, QImage.Format.Format_RGB32)
    img.fill(QColor("#FFFFFF"))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    icon_pm = render_app_icon_pixmap(48)
    p.drawPixmap(QRectF(3.5, 3.5, 48, 48), icon_pm, QRectF(icon_pm.rect()))
    p.end()
    _save_bmp(img, out)


def main() -> None:
    app = QGuiApplication(sys.argv)
    inst = ROOT / "installer"
    build_large_wizard(inst / "wizard_large.bmp")
    build_small_wizard(inst / "wizard_small.bmp")
    print("Generated wizard BMP assets in", inst)
    _ = app


if __name__ == "__main__":
    main()
