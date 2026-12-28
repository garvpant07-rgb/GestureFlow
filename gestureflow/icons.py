"""Custom vector app icon, tray icons, and minimalist UI icons."""
from __future__ import annotations

import struct
from pathlib import Path

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)


def render_app_icon_pixmap(size: int = 256) -> QPixmap:
    """Render the custom GestureFlow icon: obsidian squircle with luminous violet flow mark."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    s = float(size)
    margin = s * 0.04
    rect = QRectF(margin, margin, s - 2 * margin, s - 2 * margin)
    radius = s * 0.23

    # Base obsidian-graphite squircle
    base = QPainterPath()
    base.addRoundedRect(rect, radius, radius)

    bg_grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
    bg_grad.setColorAt(0.0, QColor("#1E212B"))
    bg_grad.setColorAt(0.55, QColor("#13151C"))
    bg_grad.setColorAt(1.0, QColor("#0C0D12"))
    p.fillPath(base, bg_grad)

    # Restrained violet atmospheric aura
    p.save()
    p.setClipPath(base)
    aura = QRadialGradient(QPointF(s * 0.62, s * 0.68), s * 0.65)
    aura.setColorAt(0.0, QColor(124, 111, 246, 88))
    aura.setColorAt(0.55, QColor(92, 78, 210, 28))
    aura.setColorAt(1.0, QColor(0, 0, 0, 0))
    p.fillRect(rect, aura)

    top_sheen = QRadialGradient(QPointF(s * 0.35, s * 0.14), s * 0.55)
    top_sheen.setColorAt(0.0, QColor(255, 255, 255, 22))
    top_sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.fillRect(rect, top_sheen)
    p.restore()

    # Hairline inner rim
    rim_pen = QPen(QColor(255, 255, 255, 30), max(1.0, s * 0.014))
    p.setPen(rim_pen)
    inset = margin + rim_pen.widthF() * 0.5
    p.drawRoundedRect(QRectF(inset, inset, s - 2 * inset, s - 2 * inset), radius * 0.96, radius * 0.96)

    # Minimal geometric GestureFlow glyph:
    # A sleek vertical track capsule intersected by refined up/down wave chevrons.
    stroke = max(1.6, s * 0.068)
    cx = s * 0.5

    # Upper chevron (Scroll Up) - luminous violet-ice gradient
    up_grad = QLinearGradient(QPointF(cx - s * 0.2, s * 0.24), QPointF(cx + s * 0.2, s * 0.44))
    up_grad.setColorAt(0.0, QColor("#C6C0FF"))
    up_grad.setColorAt(1.0, QColor("#7C6FF6"))
    up_pen = QPen(up_grad, stroke, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(up_pen)
    up_path = QPainterPath()
    up_path.moveTo(cx - s * 0.19, s * 0.41)
    up_path.lineTo(cx, s * 0.24)
    up_path.lineTo(cx + s * 0.19, s * 0.41)
    p.drawPath(up_path)

    # Center tactile node (neutral precision dot)
    dot_r = s * 0.056
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#ECEEF4"))
    p.drawEllipse(QPointF(cx, s * 0.50), dot_r, dot_r)

    # Lower chevron (Scroll Down) - deeper calm violet gradient
    down_grad = QLinearGradient(QPointF(cx - s * 0.2, s * 0.59), QPointF(cx + s * 0.2, s * 0.76))
    down_grad.setColorAt(0.0, QColor("#8D82FA"))
    down_grad.setColorAt(1.0, QColor("#594CD8"))
    down_pen = QPen(down_grad, stroke, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(down_pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    down_path = QPainterPath()
    down_path.moveTo(cx - s * 0.19, s * 0.59)
    down_path.lineTo(cx, s * 0.76)
    down_path.lineTo(cx + s * 0.19, s * 0.59)
    p.drawPath(down_path)

    p.end()
    return pixmap


def create_app_icon() -> QIcon:
    icon = QIcon()
    for sz in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(render_app_icon_pixmap(sz))
    return icon


def create_tray_icon(state: str = "paused") -> QIcon:
    """Create tray icon with a crisp bottom-right status dot."""
    color_map = {
        "active": "#22C55E",      # camera active / idle ready
        "scrolling": "#8D82FA",   # actively scrolling
        "confirming": "#E5A93B",  # confirming gesture
        "error": "#EF5350",       # error / emergency fail-safe
        "paused": "#646B7D",      # paused / camera off
    }
    dot_hex = color_map.get(state, color_map["paused"])

    icon = QIcon()
    for sz in (16, 24, 32, 48):
        pm = render_app_icon_pixmap(sz)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = max(2.6, sz * 0.19)
        cx = sz - r - max(0.5, sz * 0.03)
        cy = sz - r - max(0.5, sz * 0.03)
        # Cutout ring
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#0E0F13"))
        ring = max(1.0, sz * 0.07)
        p.drawEllipse(QPointF(cx, cy), r + ring, r + ring)
        # Status dot
        p.setBrush(QColor(dot_hex))
        p.drawEllipse(QPointF(cx, cy), r, r)
        p.end()
        icon.addPixmap(pm)
    return icon


def render_ui_icon(name: str, color: str = "#9CA3B4", size: int = 16) -> QIcon:
    """Draw crisp monochrome geometric icons on a 24x24 virtual canvas."""
    scale = size / 24.0
    pm = QPixmap(size * 2, size * 2)  # 2x HiDPI crispness
    pm.setDevicePixelRatio(2.0)
    pm.fill(Qt.GlobalColor.transparent)

    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.scale(scale, scale)

    pen = QPen(QColor(color), 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)

    if name == "play":
        p.setBrush(QColor(color))
        path = QPainterPath()
        path.moveTo(8, 5.5)
        path.lineTo(18.5, 12)
        path.lineTo(8, 18.5)
        path.closeSubpath()
        p.drawPath(path)
    elif name == "pause":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(color))
        p.drawRoundedRect(QRectF(6.5, 5.5, 3.8, 13), 1.4, 1.4)
        p.drawRoundedRect(QRectF(13.7, 5.5, 3.8, 13), 1.4, 1.4)
    elif name == "sliders":
        for y, knob in ((7, 9), (12, 16), (17, 11)):
            p.drawLine(QPointF(4, y), QPointF(20, y))
            p.setBrush(QColor("#0E0F13"))
            p.drawEllipse(QPointF(knob, y), 2.3, 2.3)
            p.setBrush(Qt.BrushStyle.NoBrush)
    elif name == "minimize_tray":
        p.drawRoundedRect(QRectF(4, 4, 16, 16), 3.5, 3.5)
        p.drawLine(QPointF(12, 8.5), QPointF(12, 14.5))
        p.drawLine(QPointF(9, 12), QPointF(12, 15))
        p.drawLine(QPointF(15, 12), QPointF(12, 15))
    elif name == "camera":
        p.drawRoundedRect(QRectF(3, 6.5, 13, 11), 2.5, 2.5)
        path = QPainterPath()
        path.moveTo(16, 10)
        path.lineTo(21, 7.2)
        path.lineTo(21, 16.8)
        path.lineTo(16, 14)
        path.closeSubpath()
        p.drawPath(path)
    elif name == "chevron_down":
        path = QPainterPath()
        path.moveTo(6.5, 9.5)
        path.lineTo(12, 15)
        path.lineTo(17.5, 9.5)
        p.drawPath(path)
    elif name == "chevron_up":
        path = QPainterPath()
        path.moveTo(6.5, 14.5)
        path.lineTo(12, 9)
        path.lineTo(17.5, 14.5)
        p.drawPath(path)
    elif name == "arrow_up":
        p.drawLine(QPointF(12, 19), QPointF(12, 5.5))
        path = QPainterPath()
        path.moveTo(6.5, 10.5)
        path.lineTo(12, 5)
        path.lineTo(17.5, 10.5)
        p.drawPath(path)
    elif name == "arrow_down":
        p.drawLine(QPointF(12, 5), QPointF(12, 18.5))
        path = QPainterPath()
        path.moveTo(6.5, 13.5)
        path.lineTo(12, 19)
        path.lineTo(17.5, 13.5)
        p.drawPath(path)
    elif name == "stop":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(color))
        p.drawRoundedRect(QRectF(6.5, 6.5, 11, 11), 2.5, 2.5)
    elif name == "close":
        p.drawLine(QPointF(6.5, 6.5), QPointF(17.5, 17.5))
        p.drawLine(QPointF(17.5, 6.5), QPointF(6.5, 17.5))
    elif name == "back":
        path = QPainterPath()
        path.moveTo(14.5, 6.5)
        path.lineTo(8.5, 12)
        path.lineTo(14.5, 17.5)
        p.drawPath(path)
    elif name == "alert":
        path = QPainterPath()
        path.moveTo(12, 4.2)
        path.lineTo(20.2, 18.8)
        path.lineTo(3.8, 18.8)
        path.closeSubpath()
        p.drawPath(path)
        p.drawLine(QPointF(12, 9.8), QPointF(12, 13.8))
        p.drawPoint(QPointF(12, 16.4))

    p.end()
    return QIcon(pm)


def _pixmap_to_png_bytes(pixmap: QPixmap) -> bytes:
    buf = QByteArray()
    qbuf = QBuffer(buf)
    qbuf.open(QIODevice.OpenModeFlag.WriteOnly)
    pixmap.save(qbuf, "PNG")
    qbuf.close()
    return bytes(buf.data())


def export_icon_assets(assets_dir: Path) -> tuple[Path, Path]:
    """Export high-res PNG and multi-size Windows ICO without external image deps."""
    assets_dir.mkdir(parents=True, exist_ok=True)
    png_path = assets_dir / "gestureflow.png"
    ico_path = assets_dir / "gestureflow.ico"

    render_app_icon_pixmap(512).save(str(png_path), "PNG")

    sizes = (16, 24, 32, 48, 64, 128, 256)
    entries = []
    blobs = []
    for sz in sizes:
        data = _pixmap_to_png_bytes(render_app_icon_pixmap(sz))
        entries.append((sz, data))
        blobs.append(data)

    # ICONDIR header: reserved(0), type(1=ICO), count
    header = struct.pack("<HHH", 0, 1, len(entries))
    offset = 6 + 16 * len(entries)
    dir_bytes = bytearray()
    for sz, data in entries:
        dim = 0 if sz >= 256 else sz
        # width, height, colorCount, reserved, planes, bitCount, bytesInRes, imageOffset
        dir_bytes.extend(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset))
        offset += len(data)

    ico_path.write_bytes(header + bytes(dir_bytes) + b"".join(blobs))
    return png_path, ico_path
