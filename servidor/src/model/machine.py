from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class Machine:
    maquina: str
    user: str = ""
    ip: str = ""
    activity: str = ""
    category: str = ""
    agent_build: int = 0
    last_seen: float = 0.0
    agent_version: str = ""
    last_cmd: str = ""
    last_result: str = ""
    last_cmd_at: str = ""

    @classmethod
    def from_ping(cls, data: dict[str, Any]) -> "Machine":
        return cls(
            maquina=str(data.get("maquina") or "").strip(),
            user=str(data.get("user") or ""),
            ip=str(data.get("ip") or ""),
            activity=str(data.get("activity") or ""),
            category=str(data.get("category") or ""),
            agent_build=int(data.get("agent_build") or 0),
            last_seen=float(data.get("last_seen") or 0),
            agent_version=str(data.get("agent_version") or ""),
            last_cmd=str(data.get("last_cmd") or ""),
            last_result=str(data.get("last_result") or ""),
            last_cmd_at=str(data.get("last_cmd_at") or ""),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
