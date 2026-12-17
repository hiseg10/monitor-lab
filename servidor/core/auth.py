from __future__ import annotations

import hashlib
import os
import secrets
import threading
import time
from pathlib import Path
from typing import Any

from servidor.core.storage import JsonStore

ITERACOES = 200_000


def hash_password(senha: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    chave = hashlib.pbkdf2_hmac(
        "sha256", senha.encode("utf-8"), bytes.fromhex(salt), ITERACOES,
    ).hex()
    return f"pbkdf2_sha256${ITERACOES}${salt}${chave}"


def verify_password(senha: str, guardado: str) -> bool:
    try:
        algoritmo, iteracoes, salt, esperado = str(guardado).split("$")
        if algoritmo != "pbkdf2_sha256":
            return False
        chave = hashlib.pbkdf2_hmac(
            "sha256", senha.encode("utf-8"), bytes.fromhex(salt), int(iteracoes),
        ).hex()
        return secrets.compare_digest(chave, esperado)
    except Exception:
        return False


class UserStore:
    def __init__(self, caminho: Path):
        self.store = JsonStore(caminho)
        self._lock = threading.Lock()
        self._garantir_admin()

    def _garantir_admin(self) -> None:
        with self._lock:
            usuarios = self.store.read({})
            if usuarios:
                return
            usuario = os.environ.get("MONITOR_ADMIN_USER", "admin").strip() or "admin"
            senha = os.environ.get("MONITOR_ADMIN_PASSWORD", "admin")
            usuarios[usuario] = {
                "username": usuario,
                "password": hash_password(senha),
                "role": "admin",
                "created_at": time.time(),
            }
            self.store.write(usuarios)

    def verify(self, username: str, password: str) -> dict[str, Any] | None:
        nome = str(username or "").strip()
        if not nome or password is None:
            return None
        usuarios = self.store.read({})
        registro = usuarios.get(nome)
        if not isinstance(registro, dict):
            return None
        if not verify_password(str(password), str(registro.get("password") or "")):
            return None
        return {
            "username": nome,
            "role": str(registro.get("role") or "admin"),
        }

    def list_users(self) -> list[dict[str, Any]]:
        usuarios = self.store.read({})
        return [
            {"username": nome, "role": u.get("role", "admin")}
            for nome, u in usuarios.items() if isinstance(u, dict)
        ]
