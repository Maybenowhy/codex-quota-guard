"""Palette and scalable indicators for the quota panel."""
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPainter, QPen, QLinearGradient
from PySide6.QtWidgets import QWidget

DARK = """
QWidget {color:#e9ebf2;}
QWidget#root {background:qlineargradient(x1:0,y1:0,x2:0.06,y2:0.28,stop:0 #28283d, stop:1 #16171b);}
QFrame#card,QFrame#list {background:#202126;border-color:#35363f;}
QLabel#name {color:#fafaff;}
QLabel#muted {color:#b0b5c6;}
QLabel#pill {color:#c7bfff;background:#383454;}
QLabel#demo {color:#ffd399;background:#463724;}
QPushButton,QLineEdit {border-color:#41434d;background:#292b32;color:#eff0f8;}
QPushButton:hover {background:#34344a;border-color:#847bd0;color:#ddd9ff;}
QPushButton:pressed,QPushButton:checked {background:#393456;border-color:#8679e4;color:#e1ddff;}
QPushButton:focus,QLineEdit:focus {border-color:#a49aff;}
QPushButton#primary {background:#aea1ff;color:#1c143e;}
QPushButton#primary:hover {background:#c2baff;}
QPushButton#primary:disabled {background:#343347;color:#aaa7c1;}
QPushButton#danger {background:#41282f;color:#ffa8b3;border-color:#663940;}
QPushButton#danger:hover {background:#562f38;}
QPushButton:disabled,QLineEdit:disabled {color:#8e93a4;background:#26272e;border-color:#34353d;}
QFrame#step {background:#191a1f;border-color:#3f404d;}
QFrame#step QPushButton {color:#b8adff;}
QFrame#step QPushButton:hover,QLineEdit#number:focus {background:#37324e;}
QFrame#step QPushButton:disabled {color:#737788;}
QTableWidget {background:#202126;selection-background-color:#35334f;selection-color:#edeaff;}
QTableWidget::item {border-bottom-color:#303139;}
QTableWidget::item:hover:!selected {background:#292b33;}
QHeaderView::section {background:#292b32;color:#bfc3d2;}
QScrollBar:vertical {background:#202126;}
QScrollBar::handle:vertical {background:#484a58;}
QScrollBar::handle:vertical:hover {background:#696b7a;}
QToolTip {background:#393b46;color:#ffffff;}
"""
LIGHT = """
QWidget#root {background:qlineargradient(x1:0,y1:0,x2:0.05,y2:0.27,stop:0 #eae8ff,stop:1 #f6f7fb);}
"""


class Gauge(QWidget):
    """Fill shows last reading. The pin marks the editable floor."""
    def __init__(self):
        super().__init__()
        self.setFixedHeight(20)
        self.left = None
        self.floor = 15
        self.dark = False

    def display(self, left, floor, dark):
        self.left, self.floor, self.dark = left, floor, dark
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        width = self.width() - 12
        p.setBrush(QColor('#393b47' if self.dark else '#e9ebf4'))
        p.drawRoundedRect(QRectF(6, 6, width, 8), 4, 4)
        if self.left is not None:
            delta = self.left - self.floor
            colors = (('#e34c68', '#ff8c85') if delta <= 0 else
                      ('#df8720', '#ffbe4c') if delta <= 10 else
                      ('#268f8a', '#4bd7ab') if self.dark else ('#078b81', '#28bf98'))
            fill = max(0, min(100, self.left)) / 100 * width
            gradient = QLinearGradient(6, 0, 6 + fill, 0)
            gradient.setColorAt(0, QColor(colors[0]))
            gradient.setColorAt(1, QColor(colors[1]))
            p.setBrush(gradient)
            p.drawRoundedRect(QRectF(6, 6, fill, 8), 4, 4)
        x = 6 + width * self.floor / 100
        p.setBrush(QColor('#b9afff' if self.dark else '#6050df'))
        p.setPen(QPen(QColor('#202126' if self.dark else '#ffffff'), 1.5))
        p.drawRoundedRect(QRectF(x - 3, 1, 6, 18), 3, 3)
        p.end()


class EmptyIcon(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(36, 36)

    def paintEvent(self, event):
        dark = self.window().dark
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#393456' if dark else '#eeecff'))
        p.drawRoundedRect(0, 0, 36, 36, 10, 10)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor('#c4baff' if dark else '#5c4ce0'), 1.8, Qt.SolidLine, Qt.RoundCap))
        p.drawRoundedRect(8, 9, 20, 16, 4, 4)
        p.drawLine(13, 14, 22, 14)
        p.drawLine(13, 19, 18, 19)
        p.drawLine(21, 24, 23, 21)
        p.drawLine(23, 21, 28, 28)
        p.end()
