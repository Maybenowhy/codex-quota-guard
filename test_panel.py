import sys
import tempfile
import uuid
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from app import make_store
from model import Snapshot, disable_all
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
        assert win.close_all.isVisible() and win.close_all.isEnabled()
        assert win.rect().contains(win.close_all.mapTo(win, win.close_all.rect().bottomRight()))
        store.data["weekly"] = Snapshot("weekly", 20, 1790000000, 20, True)
        win.tick()
        assert win.week_state.text() == "全部暂停"
        win.week_number.setText("37")
        win.week_save.click()
        assert store.snapshot("weekly").floor == 37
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
        assert store.snapshot("demo-0").enabled and store.snapshot("demo-0").floor == 30
        win.search.setText("Markdown")
        assert win.table.rowCount() == 1 and win.current is None
        win.search.clear()
        win.only.click()
        assert win.table.rowCount() == 3
        win.search.setText("no-results")
        assert not win.table.rowCount() and not win.current
        win.close_all.click()
        assert not store.active_ids() and not win.close_all.isEnabled()
        assert not win.week.enabled and win.week_number.text() == "37"
        assert store.snapshot("demo-0").floor == 30
        assert store.snapshot("demo-4").floor == 30
        win.week_toggle.click()
        assert store.active_ids() == {"weekly"}
        win.close_all.click()
        assert not store.active_ids()
        win.search.clear()
        win.only.click()
        win.table.selectRow(0)
        win.toggle.click()
        assert store.active_ids() == {"demo-0"}
        win.close_all.click()
        assert not store.active_ids() and win.number.text() == "30"
        assert win.toggle.text() == "开启限制"
        win.close()
        assert make_store(True).snapshot("demo-0").floor == 20
        if "--preview" in sys.argv:
            preview = Window(make_store(True), True)
            preview.setAttribute(Qt.WA_DontShowOnScreen)
            preview.show()
            preview.table.selectRow(0)
            preview.close_all.click()
            app.processEvents()
            assert not preview.store.active_ids()
            assert preview.grab().save("docs/all-off.png")
            preview.close()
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
        hidden = str(uuid.uuid4())
        for name, limit in [(sid, 0), (hidden, 100), ("weekly", 25)]:
            fs.change(name, fs.snapshot(name), limit)
        unrelated = Path(d) / "other.on"
        unrelated.write_text("unchanged")
        record = Path(d) / (hidden + ".json")
        record.write_text("{}")
        def fail_one(name, expected, floor):
            if name == hidden:
                raise PermissionError("locked")
            return core.LocalStore.change(fs, name, expected, floor)
        with patch.object(fs, "change", side_effect=fail_one):
            assert disable_all(fs) == (2, 1)
        assert fs.active_ids() == {hidden}
        assert disable_all(fs) == (1, 0)
        assert disable_all(fs) == (0, 0)
        assert not record.exists() and unrelated.read_text() == "unchanged"
        assert [fs.snapshot(name).floor for name in (sid, hidden, "weekly")] == [0, 100, 25]
    print("PASS: single-click toggles, unfiltered bulk disable, partial failure and retry")
    print("PASS: demo isolation, controls, filters, persistence, conflicts")


if __name__ == "__main__":
    run()
