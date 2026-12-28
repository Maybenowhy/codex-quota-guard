"""Render the same scalable shield artwork at each Windows icon size."""

import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen


def render(size):
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 100, size / 100)
    shade = QLinearGradient(15, 0, 90, 98)
    shade.setColorAt(0, QColor("#8073ff"))
    shade.setColorAt(1, QColor("#3936cb"))
    p.setPen(Qt.NoPen)
    p.setBrush(shade)
    p.drawRoundedRect(QRectF(2, 2, 96, 96), 25, 25)
    shield = QPainterPath()
    shield.moveTo(50, 16)
    shield.lineTo(80, 27)
    shield.cubicTo(80, 55, 78, 69, 50, 84)
    shield.cubicTo(22, 69, 20, 55, 20, 27)
    shield.closeSubpath()
    p.fillPath(shield, QColor("white"))
    p.setPen(QPen(QColor("#5348df"), 6, Qt.SolidLine, Qt.RoundCap))
    p.drawArc(QRectF(33, 35, 34, 34), 0, 180 * 16)
    p.drawLine(50, 55, 58, 45)
    p.setBrush(QColor("#5348df"))
    p.drawEllipse(48, 53, 4, 4)
    p.end()
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    image.save(buf, "PNG")
    return bytes(buf.data())


if __name__ == "__main__":
    base = Path(__file__).parent
    sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    offset = 6 + 16 * len(sizes)
    header = struct.pack("<HHH", 0, 1, len(sizes))
    payload = b""
    for n in sizes:
        data = render(n)
        header += struct.pack(
            "<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(data), offset
        )
        offset += len(data)
        payload += data
    (base / "guard.ico").write_bytes(header + payload)
    (base / "guard.png").write_bytes(render(512))
