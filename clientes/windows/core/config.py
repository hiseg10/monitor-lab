from __future__ import annotations

import os
import socket
from dataclasses import dataclass


@dataclass(frozen=True)
class ClientConfig:
    server_url: str
    hostname: str
    interval: float = 10.0
    agent_build: int = 1


def load_config() -> ClientConfig:
    url = (os.environ.get("MONITOR_SERVER_URL") or "http://127.0.0.1:5000").rstrip("/")
    hostname = os.environ.get("MONITOR_HOSTNAME") or socket.gethostname()
    try:
        interval = float(os.environ.get("MONITOR_INTERVAL") or 10)
    except ValueError:
        interval = 10.0
    return ClientConfig(server_url=url, hostname=hostname, interval=interval)
