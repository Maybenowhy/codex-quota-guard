import argparse
import ctypes
import sys
from pathlib import Path


def make_store(demo):
    if demo:
        from demo import DemoStore

        return DemoStore()
    from core import LocalStore

    return LocalStore()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="仅使用内存演示数据")
    args = parser.parse_args()
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "CodexQuotaGuard.Desktop"
        )
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QFont, QIcon
    from PySide6.QtWidgets import QApplication

    from ui import Window

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication([sys.argv[0]])
    app.setStyle("Fusion")
    app.setFont(QFont("Microsoft YaHei UI", 10))
    app.setWindowIcon(QIcon(str(Path(__file__).with_name("guard.png"))))
    win = Window(make_store(args.demo), args.demo)
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
