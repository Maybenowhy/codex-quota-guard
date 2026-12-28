"""Open the preview without loading the local session store."""
from pathlib import Path
import subprocess
import sys

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    python = root / ".venv" / "Scripts" / "pythonw.exe"
    subprocess.Popen([str(python if python.exists() else sys.executable),
                      str(root / "app.py"), "--demo"], cwd=root)
