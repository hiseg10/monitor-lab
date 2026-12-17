from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CommandContext:
    server_url: str = ""
    data_dir: Path | None = None
    hostname: str = ""
