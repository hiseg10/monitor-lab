from __future__ import annotations

import secrets
from pathlib import Path

from servidor.core.config import Settings


def _ler_token(caminho: Path) -> str:
    try:
        return caminho.read_text(encoding="utf-8").strip()
    except Exception:
        return ""


def _gravar_token(caminho: Path, token: str) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(token, encoding="utf-8")


def get_api_token(settings: Settings) -> str:
    if settings.api_token:
        return settings.api_token
    caminho = settings.data_dir / "api_token.txt"
    token = _ler_token(caminho)
    if token:
        return token
    token = secrets.token_hex(32)
    _gravar_token(caminho, token)
    return token


def get_peer_token(settings: Settings) -> str:
    if settings.peer_token:
        return settings.peer_token
    return _ler_token(settings.data_dir / "peer_token.txt")


def get_session_secret(settings: Settings) -> str:
    caminho = settings.data_dir / "session_secret.txt"
    segredo = _ler_token(caminho)
    if segredo:
        return segredo
    segredo = secrets.token_hex(32)
    _gravar_token(caminho, segredo)
    return segredo
