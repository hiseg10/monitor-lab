from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def definir_volume(percent: int = 30) -> bool:
    pct = max(0, min(100, int(percent)))
    script = Path(__file__).resolve().parents[1] / "scripts" / "definir_volume.ps1"
    if not script.is_file():
        return False
    flags = 0x08000000 if sys.platform == "win32" else 0
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-WindowStyle", "Hidden", "-File", str(script), "-Percent", str(pct)],
            capture_output=True, text=True, errors="ignore", timeout=20,
            creationflags=flags,
        )
        return res.returncode == 0
    except Exception:
        return False
