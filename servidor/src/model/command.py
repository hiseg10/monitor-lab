from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class Command:
    cmd: str
    msg: str = ""
    created_at: float = 0.0
    expires_at: float = 0.0
    ts: str = ""

    def expired(self, now: float) -> bool:
        return self.expires_at <= now

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Command":
        return cls(
            cmd=str(data.get("cmd") or ""),
            msg=str(data.get("msg") or ""),
            created_at=float(data.get("created_at") or 0),
            expires_at=float(data.get("expires_at") or 0),
            ts=str(data.get("ts") or ""),
        )
