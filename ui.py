from html import escape

from PySide6.QtCore import QSettings, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QIntValidator, QPainter
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from model import disable_all
from visuals import DARK, LIGHT, EmptyIcon, Gauge

STYLE = """
QWidget {color:#22283c;font:14px "Microsoft YaHei UI";}
QWidget#root {background:#f6f7fb;}
QFrame#card,QFrame#list {background:white;border:1px solid #e3e6ef;border-radius:16px;}
QLabel {background:transparent;border:none;}
QLabel#name {font:700 23px "Segoe UI";color:#171b31;}
QLabel#title {font-size:16px;font-weight:600;}
QLabel#muted {color:#657089;font-size:13px;}
QLabel#pill {color:#5042c6;background:#edeaff;border-radius:13px;padding:5px 12px;font-size:12px;font-weight:600;}
QLabel#demo {color:#805116;background:#fff1d5;padding:4px 9px;border-radius:8px;font-size:12px;}
QPushButton,QLineEdit {border:1px solid #dfe2ee;border-radius:9px;background:white;padding:0 13px;font-weight:500;}
QPushButton:hover {background:#f4f3ff;border-color:#bcb6ff;color:#5143d4;}
QPushButton:pressed,QPushButton:checked {background:#efedff;border-color:#b6affc;color:#5142ca;}
QPushButton:focus,QLineEdit:focus {border-color:#7264e9;}
QPushButton#primary {background:#5c50df;color:white;border:none;font-weight:600;padding:0 19px;}
QPushButton#primary:hover {background:#493cc5;}
QPushButton#primary:disabled {background:#eae9fb;color:#8885ab;}
QPushButton#danger {background:#fff4f3;color:#bd3d42;border:1px solid #f5d6d5;font-weight:600;}
QPushButton#danger:hover {background:#ffe4e2;}
QPushButton:disabled,QLineEdit:disabled {color:#9098ad;background:#f7f8fb;border-color:#edf0f6;}
QFrame#step {background:#f7f8fd;border:1px solid #dfe3ef;border-radius:10px;}
QFrame#step QPushButton {padding:0;border:none;background:transparent;color:#5346cc;font:600 19px "Segoe UI";}
QFrame#step QPushButton:hover {background:#eae8fd;}
QFrame#step QPushButton:disabled {color:#adb5ca;}
QLineEdit#number {background:transparent;padding:0;border:none;font:700 18px "Segoe UI";}
QLineEdit#number:focus {background:#eceaff;}
QPushButton#preset {font:600 13px "Segoe UI";padding:0 10px;}
QTableWidget {border:none;background:white;outline:none;selection-background-color:#efedff;selection-color:#352f81;}
QTableWidget::item {border:none;border-bottom:1px solid #f0f1f6;padding:0 8px;}
QTableWidget::item:hover:!selected {background:#f8f9fd;}
QHeaderView::section {background:#f7f8fc;color:#626c84;border:none;padding:0 8px;font-weight:600;font-size:13px;}
QScrollBar:vertical {background:white;width:8px;margin:2px 0;}
QScrollBar::handle:vertical {background:#ccd1e0;border-radius:4px;min-height:28px;}
QScrollBar::handle:vertical:hover {background:#a0a7c0;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical {background:none;}
QToolTip {background:#232c42;color:white;padding:6px;border:0;}
"""


def line(layout, spacing=10):
    box = QHBoxLayout()
    box.setSpacing(spacing)
    layout.addLayout(box)
    return box


def label(text="", kind="muted"):
    item = QLabel(text)
    item.setTextFormat(Qt.PlainText)
    item.setObjectName(kind)
    return item


def button(text, callback, kind="", width=None):
    b = QPushButton(text)
    b.setObjectName(kind)
    b.setFixedHeight(36)
    if width:
        b.setFixedWidth(width)
    b.clicked.connect(callback)
    b.setCursor(Qt.PointingHandCursor)
    return b


def card(layout, name, grow=0):
    frame = QFrame()
    frame.setObjectName(name)
    layout.addWidget(frame, grow)
    box = QVBoxLayout(frame)
    box.setContentsMargins(20, 16, 20, 16)
    box.setSpacing(14)
    return box


class StatusDelegate(QStyledItemDelegate):
    def paint(self, p, opt, index):
        super().paint(p, opt, index)
        text = index.data(Qt.UserRole)
        if not text:
            return
        bg, fg = {
            "已开启": ("#dff8ef", "#067354"),
            "已关闭": ("#eef0f5", "#59647b"),
            "已开启 · 暂停": ("#fff1d7", "#92500a"),
        }[text]
        if self.parent().window().dark:
            bg, fg = {
                "已开启": ("#173d35", "#6deac0"),
                "已关闭": ("#343641", "#c0c6d6"),
                "已开启 · 暂停": ("#473620", "#ffca78"),
            }[text]
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        r = opt.rect
        w = 108 if "暂停" in text else 80
        x, y = r.center().x() - w // 2, r.center().y() - 13
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(bg))
        p.drawRoundedRect(x, y, w, 26, 13, 13)
        p.setBrush(QColor(fg))
        p.drawEllipse(x + 10, y + 10, 6, 6)
        p.setPen(QColor(fg))
        f = p.font()
        f.setPixelSize(12)
        f.setWeight(QFont.DemiBold)
        p.setFont(f)
        p.drawText(x + 20, y, w - 25, 26, Qt.AlignCenter, text)
        p.restore()


class Window(QWidget):
    def __init__(self, store, demo=False):
        super().__init__()
        self.store = store
        self.rows = []
        self.states = {}
        self.current = None
        self.loaded = None
        self.setWindowTitle(
            "Codex Quota Guard · 额度守卫" + ("   |   演示模式" if demo else "")
        )
        self.setObjectName("root")
        self.settings = None if demo else QSettings("CodexQuotaGuard", "Desktop")
        self.dark = bool(self.settings and self.settings.value("theme") == "dark")
        self.week = None
        self.setStyleSheet(STYLE + (DARK if self.dark else LIGHT))
        self.setMinimumSize(810, 450)
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1050, screen.width() - 32), min(768, screen.height() - 58))
        main = QVBoxLayout(self)
        main.setContentsMargins(24, 20, 24, 14)
        main.setSpacing(12)
        header = line(main, 13)
        logo = label()
        logo.setPixmap(
            QApplication.windowIcon().pixmap(QSize(46, 46), self.devicePixelRatioF())
        )
        header.addWidget(logo)
        brand = QVBoxLayout()
        brand.setSpacing(2)
        brand.addWidget(label("Codex Quota Guard", "name"))
        brand.addWidget(label("额度守卫   /   周额度全局保护 · 五小时按会话"))
        header.addLayout(brand)
        self.count = label("", "pill")
        header.addWidget(self.count, 0, Qt.AlignVCenter)
        if demo:
            header.addWidget(label("演示模式", "demo"), 0, Qt.AlignVCenter)
        header.addStretch()
        self.latest = label()
        header.addWidget(self.latest)
        self.theme = button("浅色模式" if self.dark else "深色模式", self.switch_theme)
        header.addWidget(self.theme)
        header.addWidget(button("使用说明", self.help))
        weekly = card(main, "card")
        weekly.setContentsMargins(18, 10, 18, 10)
        row = line(weekly, 8)
        row.addWidget(label("周额度", "title"))
        self.week_state = label("", "pill")
        row.addWidget(self.week_state, 0, Qt.AlignVCenter)
        self.week_info = label()
        self.week_info.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        row.addWidget(self.week_info, 1)
        row.addWidget(label("保留线", "body"))
        self.week_number = QLineEdit("20")
        self.week_number.setAccessibleName("周额度保留线百分比")
        self.week_number.setValidator(QIntValidator(0, 100, self))
        self.week_number.setMaxLength(3)
        self.week_number.setAlignment(Qt.AlignCenter)
        self.week_number.setFixedSize(66, 36)
        row.addWidget(self.week_number)
        row.addWidget(label("%", "body"))
        self.week_save = button("保存", self.apply_week)
        self.week_toggle = button("开启周限制", self.toggle_week, "primary")
        row.addWidget(self.week_save)
        row.addWidget(self.week_toggle)
        self.week_number.textChanged.connect(self.show_week)
        edit = card(main, "card")
        self.edit_box = edit
        edit.parentWidget().setMinimumHeight(142)
        title = line(edit)
        self.empty_icon = EmptyIcon()
        title.addWidget(self.empty_icon)
        self.heading = label("", "title")
        self.heading.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        title.addWidget(self.heading, 1)
        self.sub = label()
        title.addWidget(self.sub)
        self.readout = QWidget()
        meter = QHBoxLayout(self.readout)
        meter.setContentsMargins(0, 0, 0, 0)
        meter.setSpacing(14)
        self.balance = label("", "body")
        self.gauge = Gauge()
        self.threshold = label()
        meter.addWidget(self.balance)
        meter.addWidget(self.gauge, 1)
        meter.addWidget(self.threshold)
        edit.addWidget(self.readout)
        controls = line(edit, 8)
        controls.addWidget(label("五小时保留线", "body"))
        step = QFrame()
        step.setFixedWidth(138)
        step.setObjectName("step")
        stepbar = QHBoxLayout(step)
        stepbar.setContentsMargins(2, 1, 2, 1)
        stepbar.setSpacing(0)
        self.number = QLineEdit("15")
        self.number.setObjectName("number")
        self.number.setAccessibleName("保留线百分比")
        self.number.setValidator(QIntValidator(0, 100, self))
        self.number.setMaxLength(3)
        self.number.setAlignment(Qt.AlignCenter)
        self.number.setFixedSize(42, 34)
        self.minus = button("−", lambda: self.bump(-1), width=30)
        self.plus = button("+", lambda: self.bump(1), width=30)
        for component in [self.minus, self.number, label("%", "body"), self.plus]:
            stepbar.addWidget(component)
        controls.addWidget(step)
        self.presets = {}
        for n in (10, 15, 20, 30):
            b = button(
                f"{n}%",
                lambda checked=False, n=n: self.number.setText(str(n)),
                "preset",
                51,
            )
            b.setCheckable(True)
            self.presets[n] = b
            controls.addWidget(b)
        controls.addStretch()
        self.save = button("保存修改", self.commit, "primary")
        self.toggle = button("开启限制", self.switch, "primary")
        controls.addWidget(self.save)
        controls.addWidget(self.toggle)
        self.number.textChanged.connect(self.dirty)
        self.number.returnPressed.connect(
            lambda: self.commit() if self.save.isEnabled() else None
        )
        box = card(main, "list", 1)
        box.setContentsMargins(12, 14, 12, 12)
        tools = line(box)
        tools.addSpacing(7)
        self.list_title = label("会话列表", "title")
        tools.addWidget(self.list_title)
        tools.addStretch()
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索会话标题或 ID")
        self.search.setClearButtonEnabled(True)
        self.search.setFixedHeight(35)
        self.search.setMaximumWidth(270)
        self.search.setMinimumWidth(180)
        tools.addWidget(self.search, 1)
        self.only = button("只看已开启", self.populate)
        self.only.setCheckable(True)
        tools.addWidget(self.only)
        tools.addWidget(button("刷新列表", self.refresh))
        tools.addSpacing(6)
        t = self.table = QTableWidget(0, 5)
        t.setHorizontalHeaderLabels(
            ["五小时限制", "会话标题", "保留线", "最近更新", "上次检查 · 非实时"]
        )
        t.verticalHeader().hide()
        t.verticalHeader().setDefaultSectionSize(48)
        h = t.horizontalHeader()
        h.setFixedHeight(38)
        h.setSectionResizeMode(QHeaderView.Fixed)
        h.setSectionResizeMode(1, QHeaderView.Stretch)
        t.horizontalHeaderItem(1).setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        for i, w in [(0, 126), (2, 83), (3, 130), (4, 175)]:
            t.setColumnWidth(i, w)
        t.setItemDelegateForColumn(0, StatusDelegate(t))
        t.setSelectionBehavior(QAbstractItemView.SelectRows)
        t.setSelectionMode(QAbstractItemView.SingleSelection)
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        t.setTextElideMode(Qt.ElideRight)
        t.setWordWrap(False)
        t.setShowGrid(False)
        box.addWidget(t, 1)
        self.search.textChanged.connect(self.populate)
        t.itemSelectionChanged.connect(self.select)
        bottom = line(main)
        self.footer = label()
        self.footer.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        bottom.addWidget(self.footer, 1)
        self.close_all = button("关闭全部限制", self.close_all_limits)
        self.close_all.setFixedHeight(32)
        self.close_all.setToolTip("同时关闭周限制和所有会话的五小时限制，不受搜索或筛选影响。保留已保存的数值。")
        bottom.addWidget(self.close_all)
        self.reset = QTimer(self, singleShot=True)
        self.reset.timeout.connect(self.hint)
        self.hint()
        self.refresh()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(4000)

    def close_all_limits(self):
        try:
            closed, remaining = disable_all(self.store)
        except OSError as exc:
            self.notify(f"无法核对开关状态：{exc}", True)
        else:
            if remaining:
                self.notify(f"已关闭 {closed} 项，仍有 {remaining} 项开启，请重试。", True)
            else:
                self.notify(f"已关闭全部限制（{closed} 项），已保留原有数值。")
        self.tick(True)

    def show_week(self):
        if self.week is None:
            return
        w = self.week
        valid = self.week_number.hasAcceptableInput() and self.week_number.text().isdecimal()
        self.week_state.setText("全部暂停" if w.stopped else "全局已开启" if w.enabled else "全局已关闭")
        self.week_state.setStyleSheet(
            "color:#ffabb4;background:#582632" if w.stopped and self.dark else
            "color:#ad2036;background:#ffe4e7" if w.stopped else "")
        self.week_save.setVisible(w.enabled)
        self.week_save.setEnabled(valid and int(self.week_number.text()) != w.floor)
        self.week_toggle.setEnabled(w.enabled or valid)
        self.week_toggle.setText("关闭周限制" if w.enabled else "开启周限制")
        self.week_toggle.setObjectName("danger" if w.enabled else "primary")
        self.week_toggle.style().unpolish(self.week_toggle)
        self.week_toggle.style().polish(self.week_toggle)
        info = "到线后暂停本工作区所有会话"
        if w.enabled:
            info = f"已设 {w.floor}%  ·  {w.reading()}"
        if not valid:
            info = "请输入 0 到 100 的整数"
        self.week_info.setText(info)
        self.week_info.setToolTip(info + "。上次检查快照，非实时。")

    def toggle_week(self):
        if self.week is not None:
            self.apply_week(disable=self.week.enabled)

    def apply_week(self, checked=False, disable=False):
        if not disable and not self.week_number.hasAcceptableInput():
            return
        floor = None if disable else int(self.week_number.text())
        try:
            self.store.change("weekly", self.week, floor)
            self.notify("周限制已关闭，五小时限制不变" if disable else
                        f"已保存周保留线 {floor}%，适用于本工作区所有会话")
        except (OSError, ValueError) as exc:
            self.notify(str(exc), True)
        self.tick(True)

    def switch_theme(self):
        self.dark = not self.dark
        if self.settings:
            self.settings.setValue("theme", "dark" if self.dark else "light")
        self.show_week()
        self.theme.setText("浅色模式" if self.dark else "深色模式")
        self.setStyleSheet(STYLE + (DARK if self.dark else LIGHT))
        self.populate()
        self.hint()

    def display_meter(self, floor):
        self.empty_icon.setVisible(self.loaded is None)
        self.readout.setVisible(self.loaded is not None)
        if not self.loaded:
            return
        left = self.loaded.left
        pin = self.loaded.floor if floor is None else floor
        self.gauge.display(left, pin, self.dark)
        self.threshold.setText(f"保留线 {pin}%" if pin == self.loaded.floor else f"预览保留线 {pin}%")
        if left is None:
            self.balance.setText("读数不可用" if self.loaded.checked else "暂无额度快照")
            self.balance.setStyleSheet("")
        else:
            delta = left - pin
            tone = (("#ff9eae", "#c13750") if delta <= 0 else
                    ("#ffc577", "#995400") if delta <= 10 else ("#6deac0", "#08755d"))
            self.balance.setText(f"上次检查剩余 {left:g}%")
            self.balance.setStyleSheet("font-weight:600;color:" + tone[0 if self.dark else 1])
        self.gauge.setToolTip("颜色条显示上次检查的剩余额度，紫色标记表示保留线。")

    def hint(self):
        self.footer.setStyleSheet("")
        self.footer.setText("剩余额度达到或低于保留线时暂停。关闭面板后保护仍然生效。")

    def notify(self, text, error=False):
        colors = ("#ff9eae", "#6deac0") if self.dark else ("#b33c41", "#097153")
        self.footer.setStyleSheet("color:" + colors[0 if error else 1])
        self.footer.setText(text)
        self.reset.start(6000 if error else 3500)

    def refresh(self):
        try:
            self.rows = self.store.sessions()
            self.tick(True)
        except Exception as exc:
            self.rows = []
            self.tick(True)
            self.notify(str(exc), True)

    def tick(self, force=False):
        try:
            self.close_all.setEnabled(bool(self.store.active_ids()))
            week = self.store.snapshot("weekly")
            if self.week != week or force:
                reset = not self.week or (self.week.key, self.week.floor) != (week.key, week.floor)
                self.week = week
                if reset:
                    self.week_number.setText(str(week.floor))
                self.show_week()
            states = {sid: self.store.snapshot(sid) for sid, _, _ in self.rows}
        except (OSError, UnicodeError) as exc:
            self.notify(str(exc), True)
            return
        if not force and states == self.states:
            return
        self.states = states
        self.count.setText(f"五小时 · {sum(s.enabled for s in states.values())} 个开启")
        latest = max(states.values(), key=lambda s: s.checked, default=None)
        self.latest.setText(
            "五小时  " + latest.reading()
            if latest and latest.checked
            else "暂无检查记录"
        )
        self.latest.setToolTip("各会话最近一次检查的快照，非实时余额")
        self.populate()

    def populate(self, *args):
        q = self.search.text().strip().casefold()
        rows = [
            (s, n, t)
            for s, n, t in self.rows
            if q in (s + n).casefold()
            and (not self.only.isChecked() or self.states[s].enabled)
        ]
        table = self.table
        pos = table.verticalScrollBar().value()
        table.blockSignals(True)
        table.clearSelection()
        table.setRowCount(len(rows))
        for i, (sid, name, time) in enumerate(rows):
            state = self.states[sid]
            for j, text in enumerate(
                [
                    "",
                    name,
                    f"{state.floor}%" if state.enabled else "—",
                    time,
                    state.reading(),
                ]
            ):
                item = QTableWidgetItem(text)
                if j != 1:
                    item.setTextAlignment(Qt.AlignCenter)
                if j == 0:
                    item.setData(Qt.UserRole, state.label)
                    item.setData(Qt.AccessibleTextRole, state.label)
                if j == 1:
                    item.setData(Qt.UserRole, sid)
                    item.setToolTip("<qt>" + escape(name) + "</qt>")
                if j == 2 and state.enabled:
                    item.setForeground(QColor("#b6abff" if self.dark else "#5546d0"))
                if j > 2:
                    item.setForeground(QColor("#b7bfd2" if self.dark else "#59657e"))
                table.setItem(i, j, item)
            if sid == self.current:
                table.selectRow(i)
        table.blockSignals(False)
        table.verticalScrollBar().setValue(pos)
        self.list_title.setText(f"会话列表   {len(rows)}")
        self.select()

    def select(self):
        indices = self.table.selectionModel().selectedRows()
        item = self.table.item(indices[0].row(), 1) if indices else None
        sid = item.data(Qt.UserRole) if item else None
        state = self.states.get(sid)
        if sid != self.current or state != self.loaded or not sid:
            changed = (
                not state
                or not self.loaded
                or (state.key, state.floor) != (self.loaded.key, self.loaded.floor)
            )
            self.current = sid
            self.loaded = state
            if changed:
                self.number.setText(str(state.floor if state else 15))
        self.full_title = (
            item.text()
            if item
            else ("选择要保护的会话" if self.table.rowCount() else "没有匹配的会话")
        )
        self.fit_title()
        self.number.setEnabled(bool(sid))
        for b in self.presets.values():
            b.setEnabled(bool(sid))
        enabled = bool(state and state.enabled)
        self.toggle.setObjectName("danger" if enabled else "primary")
        self.toggle.style().unpolish(self.toggle)
        self.toggle.style().polish(self.toggle)
        self.save.setVisible(enabled)
        self.dirty()
        QTimer.singleShot(0, self.fit_title)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "full_title"):
            self.fit_title()
            self.latest.setVisible(self.width() >= 1030)
            compact = self.height() < 560
            self.layout().setSpacing(6 if compact else 12)
            self.layout().setContentsMargins(*((16, 8, 16, 6) if compact else (24, 20, 24, 14)))
            self.edit_box.setContentsMargins(*((14, 6, 14, 6) if compact else (20, 16, 20, 16)))
            self.edit_box.setSpacing(5 if compact else 14)
            self.edit_box.parentWidget().setMinimumHeight(104 if compact else 142)

    def fit_title(self):
        self.heading.setText(
            self.heading.fontMetrics().elidedText(
                self.full_title, Qt.ElideRight, self.heading.width()
            )
        )
        self.heading.setToolTip("<qt>" + escape(self.full_title) + "</qt>")

    def value(self):
        return (
            int(self.number.text())
            if self.number.text().isdecimal() and self.number.hasAcceptableInput()
            else None
        )

    def dirty(self, *args):
        v = self.value()
        self.display_meter(v)
        valid = v is not None and self.loaded is not None
        enabled = bool(self.loaded and self.loaded.enabled)
        self.minus.setEnabled(valid and v > 0)
        self.plus.setEnabled(valid and v < 100)
        for n, b in self.presets.items():
            b.setChecked(valid and v == n)
        self.save.setEnabled(bool(enabled and valid and v != self.loaded.floor))
        self.toggle.setEnabled(enabled or valid)
        self.toggle.setText("关闭限制" if enabled else "开启限制")
        self.sub.setText(
            "选中一行，即可设置保留线"
            if not self.loaded
            else "请输入 0 到 100 的整数"
            if not valid
            else f"{self.loaded.label}   ·   当前保留 {self.loaded.floor}%"
            if enabled
            else "已关闭   ·   仅对所选会话生效"
        )

    def bump(self, delta):
        self.number.setText(str(max(0, min(100, (self.value() or 0) + delta))))

    def switch(self):
        if self.loaded is not None:
            self.commit(disable=self.loaded.enabled)

    def commit(self, checked=False, disable=False):
        v = None if disable else self.value()
        if not self.loaded or (not disable and v is None):
            return
        enabled = self.loaded.enabled
        try:
            self.store.change(self.current, self.loaded, v)
            self.notify(
                "限制已关闭，已记住保留线"
                if disable
                else ("已保存" if enabled else "已开启保护") + f" · 保留线 {v}%"
            )
        except (OSError, ValueError) as exc:
            self.notify(str(exc), True)
        self.tick(True)

    def help(self):
        QMessageBox.information(
            self,
            "使用说明",
            "周额度限制作用于启用了本钩子的所有会话，包括普通问答和新会话。到线或周读数不可用时请求全部暂停。额度恢复后，下次检查自动放行。可在顶部关闭周限制。\n\n"
            "五小时限制单独设置。选择会话，输入 0 到 100 的整数或选择快捷档位，点击开启。已开启时点击保存修改。\n\n"
            "右下角「关闭全部限制」立即关闭周限制和所有会话的五小时限制，包括筛选外和已归档的会话。保留已保存的数值。\n\n"
            "实际使用前，需在 Codex 中信任项目的三个钩子并重开会话。提交和工具调用前后检查额度，读数不可用时请求暂停。检查有延迟，无法强制终止运行中的任务。\n\n"
            "演示模式仅操作模拟数据，关闭即清空。",
        )
