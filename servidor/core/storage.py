from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any, Callable


class JsonStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._lock = threading.Lock()

    def read(self, default: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self.path.is_file():
            return dict(default or {})
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return dict(default or {})
        return data if isinstance(data, dict) else dict(default or {})

    def write(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    def update(self, fn: Callable[[dict[str, Any]], Any],
               default: dict[str, Any] | None = None) -> Any:
        with self._lock:
            data = self.read(default)
            result = fn(data)
            self.write(data)
            return result
