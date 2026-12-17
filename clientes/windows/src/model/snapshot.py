from __future__ import annotations

import getpass
import socket
from dataclasses import dataclass
from typing import Any

from clientes.windows.core.config import ClientConfig


def _ip_local() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except Exception:
        return ""
    finally:
        sock.close()


@dataclass
class MachineSnapshot:
    maquina: str
    user: str
    ip: str = ""
    agent_build: int = 1

    def to_payload(self) -> dict[str, Any]:
        return {
            "maquina": self.maquina,
            "user": self.user,
            "ip": self.ip,
            "agent_build": self.agent_build,
        }


def build_snapshot(cfg: ClientConfig) -> MachineSnapshot:
    return MachineSnapshot(
        maquina=cfg.hostname,
        user=getpass.getuser(),
        ip=_ip_local(),
        agent_build=cfg.agent_build,
    )
