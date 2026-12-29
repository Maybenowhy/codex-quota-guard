"""In-memory fixtures only. This module never imports the local store."""

from datetime import datetime

from model import Snapshot


class DemoStore:
    def __init__(self):
        self.rows = []
        self.data = {"weekly": Snapshot("weekly", 20, datetime(2026, 6, 18, 16, 42).timestamp(), 54)}
        for i, (title, stamp, floor, left) in enumerate(
            [
                ("优化仪表盘加载性能", "16:42", 20, 68),
                ("整理设计系统中的颜色与间距规范", "16:35", None, None),
                (
                    "实现 Markdown 编辑器的实时预览与滚动同步，修复超长文档的定位问题",
                    "16:18",
                    15,
                    72,
                ),
                ("检查登录页的键盘导航", "15:54", None, None),
                ("批量生成周报图表", "14:31", 30, 28),
                ("为搜索组件补充单元测试", "13:29", None, None),
                ("整理新版本发布说明", "11:23", None, None),
                ("验证移动端深色模式", "10:52", None, None),
                ("重构文件上传队列", "09:46", None, None),
                ("梳理接口文档与示例", "09:12", None, None),
            ]
        ):
            sid = f"demo-{i}"
            self.rows.append((sid, title, "06-18 " + stamp))
            t = datetime.fromisoformat("2026-06-18T" + stamp).timestamp()
            self.data[sid] = (
                Snapshot(sid, floor, t, left, left <= floor) if floor else Snapshot()
            )

    def sessions(self):
        return self.rows

    def active_ids(self):
        return {sid for sid, state in self.data.items() if state.enabled}

    def snapshot(self, sid):
        return self.data[sid]

    def change(self, sid, expected, floor):
        self.data[sid] = (
            Snapshot(None, expected.floor) if floor is None else Snapshot(sid, floor)
        )
