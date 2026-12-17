from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

SERVIDOR_DIR = Path(__file__).resolve().parents[1]
SERVER_VERSION = "0.2.0"


def default_data_dir() -> Path:
    if getattr(sys, "frozen", False):
        base = os.environ.get("LOCALAPPDATA") or str(Path.home())
        return Path(base) / "MonitorLab" / "data"
    return SERVIDOR_DIR / "data"


def _split_env(nome: str, padrao: str = "") -> tuple[str, ...]:
    raw = os.environ.get(nome, padrao)
    return tuple(item.strip() for item in raw.split(",") if item.strip())


def _peers_from_file(data_dir: Path) -> tuple[str, ...]:
    caminho = data_dir / "peers.txt"
    if not caminho.is_file():
        return ()
    try:
        linhas = caminho.read_text(encoding="utf-8").splitlines()
    except Exception:
        return ()
    return tuple(
        linha.strip() for linha in linhas
        if linha.strip() and not linha.strip().startswith("#")
    )


def _env_int(nome: str, padrao: int) -> int:
    try:
        return int(os.environ.get(nome, str(padrao)))
    except (TypeError, ValueError):
        return padrao


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    data_dir: Path
    version: str = SERVER_VERSION
    preferred_hosts: tuple[str, ...] = ("PC01*",)
    peers: tuple[str, ...] = ()
    offline_seconds: int = 60
    command_ttl_seconds: int = 1800
    peer_token: str = ""
    api_token: str = ""
    discovery_port: int = 5001
    default_theme: str = "streamlit_dark"
    shared_dir: Path | None = None
    max_shared_mb: int = 200
    file_sync_enabled: bool = True


def load_settings() -> Settings:
    data_dir = Path(os.environ.get("MONITOR_DATA_DIR", str(default_data_dir())))
    preferidos = _split_env("MONITOR_PREFERRED_HOSTS", "PC01*") or ("PC01*",)
    peers = _split_env("MONITOR_PEERS") or _peers_from_file(data_dir)
    peer_token = os.environ.get("MONITOR_PEER_TOKEN", "").strip()
    if not peer_token:
        arquivo = data_dir / "peer_token.txt"
        if arquivo.is_file():
            try:
                peer_token = arquivo.read_text(encoding="utf-8").strip()
            except Exception:
                peer_token = ""
    return Settings(
        host=os.environ.get("MONITOR_HOST", "0.0.0.0"),
        port=_env_int("MONITOR_PORT", 5000),
        data_dir=data_dir,
        version=os.environ.get("MONITOR_VERSION", SERVER_VERSION),
        preferred_hosts=preferidos,
        peers=peers,
        offline_seconds=_env_int("MONITOR_OFFLINE_SECONDS", 60),
        command_ttl_seconds=_env_int("MONITOR_COMMAND_TTL_SECONDS", 1800),
        peer_token=peer_token,
        api_token=os.environ.get("MONITOR_API_TOKEN", "").strip(),
        discovery_port=_env_int("MONITOR_DISCOVERY_PORT", 5001),
        default_theme=os.environ.get("MONITOR_THEME", "streamlit_dark").strip() or "streamlit_dark",
        shared_dir=data_dir / "shared",
        max_shared_mb=_env_int("MONITOR_MAX_SHARED_MB", 200),
        file_sync_enabled=os.environ.get("MONITOR_FILE_SYNC", "1").strip().lower()
        not in ("0", "false", "nao", "off"),
    )
