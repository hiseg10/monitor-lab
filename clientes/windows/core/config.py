from __future__ import annotations

import json
import os
import socket
from dataclasses import dataclass
from pathlib import Path

DEFAULT_AGENT_BUILD = 1
DEFAULT_AGENT_VERSION = "0.1.0"
DEFAULT_INTERVAL = 10.0
DEFAULT_DISCOVERY_PORT = 5001


def default_data_dir() -> Path:
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home())
        return Path(base) / "MonitorLabClient"
    return Path.home() / ".monitorlabclient"


@dataclass(frozen=True)
class ClientConfig:
    server_url: str
    hostname: str
    interval: float = DEFAULT_INTERVAL
    agent_build: int = DEFAULT_AGENT_BUILD
    agent_version: str = DEFAULT_AGENT_VERSION
    discovery_port: int = DEFAULT_DISCOVERY_PORT
    data_dir: Path | None = None

    def resolved_data_dir(self) -> Path:
        return Path(self.data_dir) if self.data_dir else default_data_dir()


def _ler_json(caminho: Path) -> dict:
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        return dados if isinstance(dados, dict) else {}
    except Exception:
        return {}


def _env_float(nome: str, padrao: float) -> float:
    try:
        return float(os.environ.get(nome, padrao))
    except (TypeError, ValueError):
        return padrao


def _env_int(nome: str, padrao: int) -> int:
    try:
        return int(os.environ.get(nome, padrao))
    except (TypeError, ValueError):
        return padrao


def load_config() -> ClientConfig:
    data_dir = Path(os.environ.get("MONITOR_CLIENT_DATA_DIR") or str(default_data_dir()))
    arquivo = _ler_json(data_dir / "config.json")

    server_url = (os.environ.get("MONITOR_SERVER_URL")
                  if "MONITOR_SERVER_URL" in os.environ
                  else arquivo.get("server_url", ""))
    server_url = str(server_url or "").strip().rstrip("/")

    hostname = (os.environ.get("MONITOR_HOSTNAME")
                or arquivo.get("hostname")
                or socket.gethostname())

    if "MONITOR_INTERVAL" in os.environ:
        interval = _env_float("MONITOR_INTERVAL", DEFAULT_INTERVAL)
    else:
        try:
            interval = float(arquivo.get("interval") or DEFAULT_INTERVAL)
        except (TypeError, ValueError):
            interval = DEFAULT_INTERVAL

    if "MONITOR_DISCOVERY_PORT" in os.environ:
        discovery_port = _env_int("MONITOR_DISCOVERY_PORT", DEFAULT_DISCOVERY_PORT)
    else:
        try:
            discovery_port = int(arquivo.get("discovery_port") or DEFAULT_DISCOVERY_PORT)
        except (TypeError, ValueError):
            discovery_port = DEFAULT_DISCOVERY_PORT

    try:
        agent_build = int(arquivo.get("agent_build") or DEFAULT_AGENT_BUILD)
    except (TypeError, ValueError):
        agent_build = DEFAULT_AGENT_BUILD

    return ClientConfig(
        server_url=server_url,
        hostname=str(hostname),
        interval=interval,
        agent_build=agent_build,
        agent_version=str(arquivo.get("agent_version") or DEFAULT_AGENT_VERSION),
        discovery_port=discovery_port,
        data_dir=data_dir,
    )
