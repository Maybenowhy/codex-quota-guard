"""Prepare local paths without changing the user's Codex hooks."""

import json
import shutil
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent


def configure(workspace, base=BASE):
    workspace = Path(workspace).expanduser().resolve()
    if not workspace.is_dir():
        raise ValueError("未找到工作区目录")
    node = shutil.which("node.exe")
    if not node:
        raise FileNotFoundError("请先安装 Node.js")
    guard = base / "guard.mjs"
    if not guard.is_file():
        raise FileNotFoundError(guard)
    if any(c in str(guard) + node for c in '%!&|<>^`$"'):
        raise ValueError("请把工具与 Node 安装在不含命令行特殊字符的路径下")
    command = f'"{node}" "{guard}"'
    events = ["UserPromptSubmit", "PreToolUse", "PostToolUse"]
    action = {"type": "command", "command": command, "timeout": 12}
    config = {"hooks": {event: [{"hooks": [action]}] for event in events}}
    (base / "hooks.local.json").write_text(
        json.dumps(config, indent=2, ensure_ascii=False), encoding="utf8"
    )
    (base / "workspace.txt").write_text(str(workspace), encoding="utf8")
    print("已生成 workspace.txt 和 hooks.local.json。请按 README 核对并合并钩子。")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit('用法: python configure.py "工作区目录"')
    configure(sys.argv[1])
