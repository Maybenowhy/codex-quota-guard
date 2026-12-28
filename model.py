from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Snapshot:
    key: str | None = None
    floor: int = 15
    checked: float = 0
    left: float | None = None
    stopped: bool = False

    @property
    def enabled(self):
        return self.key is not None

    @property
    def label(self):
        return (
            "已开启 · 暂停" if self.stopped else "已开启" if self.enabled else "已关闭"
        )

    def reading(self, full=False):
        if not self.checked:
            return "等待检查" if self.enabled else "—"
        stamp = datetime.fromtimestamp(self.checked).strftime(
            "%m-%d %H:%M" if full else "%H:%M"
        )
        left = (
            "读数不可用"
            if self.left is None
            else "剩余 " + f"{self.left:.2f}".rstrip("0").rstrip(".") + "%"
        )
        return f"{stamp}   {left}"
