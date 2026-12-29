import json
import os
import sqlite3
import sys
import uuid
from datetime import datetime
from pathlib import Path

from model import Snapshot

BASE = (
    Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
)
WORKSPACE = BASE / "workspace.txt"
STATE = BASE / "state"
HOME = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex")


def is_session_id(sid):
    try:
        return str(uuid.UUID(sid)) == sid
    except (ValueError, AttributeError, TypeError):
        return False


def sessions():
    if not WORKSPACE.exists():
        raise ValueError("请先运行 configure.py 选择 Codex 工作区。")
    ROOT = Path(WORKSPACE.read_text("utf-8-sig").strip())
    if not ROOT.is_absolute() or not ROOT.is_dir():
        raise ValueError("工作区路径无效，请检查 workspace.txt。")
    db = max(
        (p for p in HOME.glob("state_[0-9]*.sqlite") if p.stem[6:].isdigit()),
        key=lambda p: int(p.stem[6:]),
        default=None,
    )
    if not db:
        raise ValueError("未找到 Codex 会话库，请先打开 Codex。")
    conn = sqlite3.connect(db.as_uri() + "?mode=ro", uri=True, timeout=1)
    try:
        for (
            sid,
            title,
            ts,
            cwd,
        ) in conn.execute("""select id,coalesce(nullif(name,''),title),updated_at,cwd
          from threads where archived=0 and thread_source='user' order by updated_at desc"""):
            if not is_session_id(sid):
                continue
            if Path(cwd.removeprefix("\\\\?\\")).is_relative_to(ROOT):
                yield (
                    sid,
                    " ".join((title or "未命名").split()),
                    datetime.fromtimestamp(ts).strftime("%m-%d %H:%M"),
                )
    finally:
        conn.close()


def flag(sid):
    return STATE / (sid + ".on")


def remembered(sid):
    return STATE / (sid + ".off")


def setting(sid):
    default = 20 if sid == 'weekly' else 15
    try:
        key = flag(sid).read_text("utf8")
        record = key
    except FileNotFoundError:
        key = None
        try:
            record = remembered(sid).read_text("utf8")
        except (FileNotFoundError, UnicodeError):
            return None, default
    _, sep, value = record.partition(":")
    return key, int(value) if sep and len(value) <= 3 and value.isdecimal() and int(
        value
    ) <= 100 else default


def save(sid, floor):
    STATE.mkdir(exist_ok=True)
    tmp = STATE / (str(uuid.uuid4()) + ".tmp")
    try:
        tmp.write_text(f"{uuid.uuid4()}:{floor}", encoding="ascii")
        tmp.replace(flag(sid))
    finally:
        tmp.unlink(missing_ok=True)


class LocalStore:
    def sessions(self):
        return list(sessions())

    def active_ids(self):
        # Archived or hidden sessions still have live flags used by guard.mjs.
        try:
            names = os.listdir(STATE)
        except FileNotFoundError:
            return set()
        return {
            name[:-3] for name in names
            if name.endswith(".on") and (name == "weekly.on" or is_session_id(name[:-3]))
        }

    def snapshot(self, sid):
        key, floor = setting(sid)
        if key is not None:
            try:
                record = json.loads((STATE / (sid + ".json")).read_text("utf8"))
                if record["key"] == key:
                    result = Snapshot(
                        key,
                        floor,
                        record["time"] / 1000,
                        record["left"],
                        record["stop"],
                    )
                    result.reading()
                    return result
            except (OSError, ValueError, KeyError, TypeError, OverflowError):
                pass
        return Snapshot(key, floor)

    def change(self, sid, expected, floor):
        if sid != "weekly" and not is_session_id(sid):
            raise ValueError("会话标识无效")
        if setting(sid) != (expected.key, expected.floor):
            raise ValueError("其他窗口已修改限制，请重新确认。")
        if floor is None:
            flag(sid).replace(remembered(sid))
            (STATE / (sid + ".json")).unlink(missing_ok=True)
        elif type(floor) is int and 0 <= floor <= 100:
            save(sid, floor)
        else:
            raise ValueError("请输入 0 到 100 的整数")
