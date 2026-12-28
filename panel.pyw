"""Compatibility entry point for Windows shortcuts."""
import os
from pathlib import Path

if __name__ == "__main__":
    exe = Path(__file__).with_name("CodexQuotaGuard.exe")
    if exe.is_file():
        os.startfile(exe)
    else:
        from app import main
        raise SystemExit(main())
