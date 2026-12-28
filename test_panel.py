import sys
import tempfile
import uuid
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from app import make_store
from ui import Window


def run():
    app = QApplication([])
    app.setStyle("Fusion")
    app.setWindowIcon(QIcon("guard.png"))
    with (
        patch("sqlite3.connect", side_effect=AssertionError("Real database access")),
        patch.dict(sys.modules, {"core": None}),
    ):
        store = make_store(True)
        win = Window(store, True)
        win.setAttribute(Qt.WA_DontShowOnScreen)
        win.show()
        app.processEvents()
        assert not win.toggle.isEnabled()
        if "--preview" in sys.argv:
            assert win.grab().save("docs/empty.png")
        win.table.selectRow(0)
        app.processEvents()
        if "--preview" in sys.argv:
            assert win.grab().save("docs/preview.png")
        win.theme.click()
        app.processEvents()
        assert win.dark and win.current == "demo-0" and win.gauge.left == 68
        if "--preview" in sys.argv:
            assert win.grab().save("docs/dark.png")
        win.table.selectRow(4)
        app.processEvents()
        assert win.gauge.left == 28 and win.gauge.floor == 30
        if "--preview" in sys.argv:
            assert win.grab().save("docs/paused.png")
        win.table.selectRow(0)
        win.theme.click()
        win.resize(840, 480)
        app.processEvents()
        assert win.toggle.isVisible() and win.table.viewport().height() >= 48
        assert win.toggle.mapTo(win, win.toggle.rect().topRight()).x() < win.width()
        assert win.week_toggle.isVisible()
        from model import Snapshot
        store.data["weekly"] = Snapshot("weekly", 20, 1790000000, 20, True)
        win.tick()
        assert win.week_state.text() == "全部暂停"
        win.week_number.setText("37")
        win.week_save.click()
        assert store.snapshot("weekly").floor == 37
        win.week_toggle.click()
        assert not store.snapshot("weekly").enabled
        win.week_toggle.click()
        assert not store.snapshot("weekly").enabled
        win.week_toggle.click()
        assert store.snapshot("weekly").floor == 37 and store.snapshot("weekly").enabled
        win.presets[30].click()
        win.save.click()
        assert store.snapshot("demo-0").floor == 30
        win.toggle.click()
        assert not store.snapshot("demo-0").enabled
        win.toggle.click()
        win.toggle.click()
        assert store.snapshot("demo-0").enabled and store.snapshot("demo-0").floor == 30
        win.search.setText("Markdown")
        assert win.table.rowCount() == 1 and win.current is None
        win.search.clear()
        win.only.click()
        assert win.table.rowCount() == 3
        win.close()
        assert make_store(True).snapshot("demo-0").floor == 20
    import core

    with tempfile.TemporaryDirectory() as d, patch.object(core, "STATE", Path(d)):
        sid = str(uuid.uuid4())
        fs = core.LocalStore()
        assert fs.snapshot(sid).floor == 15
        assert not fs.snapshot("weekly").enabled and fs.snapshot("weekly").floor == 20
        fs.change("weekly", fs.snapshot("weekly"), 33)
        assert fs.snapshot("weekly").enabled and not fs.snapshot(sid).enabled
        fs.change("weekly", fs.snapshot("weekly"), None)
        assert not fs.snapshot("weekly").enabled and fs.snapshot("weekly").floor == 33
        for floor in (0, 100, 23):
            fs.change(sid, fs.snapshot(sid), floor)
            previous = fs.snapshot(sid)
            fs.change(sid, previous, None)
            assert fs.snapshot(sid).floor == floor and not core.flag(sid).exists()
            try:
                fs.change(sid, previous, 70)
            except ValueError:
                pass
            else:
                raise AssertionError("stale snapshot accepted")
    print("PASS: demo isolation, controls, filters, persistence, conflicts")


if __name__ == "__main__":
    run()
