from __future__ import annotations

import time
from typing import Any

from servidor.core.storage import JsonStore
from servidor.src.model.command import Command
from servidor.src.model.machine import Machine


class MachineStore:
    def __init__(self, store: JsonStore, command_ttl_seconds: int = 1800):
        self.store = store
        self.command_ttl_seconds = command_ttl_seconds

    def all(self) -> dict[str, Any]:
        return self.store.read()

    def record_ping(self, data: dict[str, Any], now: float | None = None) -> dict[str, Any]:
        now = time.time() if now is None else now
        nome = str(data.get("maquina") or "").strip()
        maquina = Machine.from_ping({**data, "maquina": nome, "last_seen": now})
        resposta: dict[str, Any] = {}

        def _mut(db: dict[str, Any]) -> None:
            antigo = db.get(nome) if isinstance(db.get(nome), dict) else {}
            registro = maquina.to_dict()
            fila: list[dict[str, Any]] = []
            for item in antigo.get("pending_queue") or []:
                if isinstance(item, dict) and not Command.from_dict(item).expired(now):
                    fila.append(item)
            fila = fila[-50:]

            pendente = None
            if fila:
                pendente = fila.pop(0)
            elif antigo.get("pending_command"):
                try:
                    exp = float(antigo.get("command_expires_at") or 0)
                except (TypeError, ValueError):
                    exp = 0
                if exp > now:
                    pendente = {
                        "cmd": antigo.get("pending_command"),
                        "msg": antigo.get("command_msg") or "",
                        "expires_at": exp,
                    }

            if pendente:
                resposta.update({
                    "pending_command": pendente.get("cmd"),
                    "command_msg": pendente.get("msg") or "",
                    "command_expires_at": pendente.get("expires_at"),
                    "queue_left": len(fila),
                })
            registro["pending_queue"] = fila
            db[nome] = registro

        self.store.update(_mut, default={})
        return resposta

    def enqueue(self, maquinas: list[str], acao: str, msg: str = "",
                now: float | None = None) -> int:
        now = time.time() if now is None else now
        ts = time.strftime("%H:%M:%S", time.localtime(now))
        acao = str(acao or "").strip()
        msg = str(msg or "")
        if not acao or not maquinas:
            return 0

        def _mut(db: dict[str, Any]) -> int:
            total = 0
            for maquina in maquinas:
                nome = str(maquina or "").strip()
                if not nome:
                    continue
                entry = db.get(nome) if isinstance(db.get(nome), dict) else {}
                fila = entry.get("pending_queue") if isinstance(entry.get("pending_queue"), list) else []
                igual = (acao, msg)
                if not any(
                    isinstance(c, dict) and (c.get("cmd"), c.get("msg") or "") == igual
                    for c in fila
                ):
                    novo = Command(
                        cmd=acao, msg=msg, created_at=now,
                        expires_at=now + self.command_ttl_seconds, ts=ts,
                    )
                    fila.append(novo.to_dict())
                entry["pending_queue"] = fila[-50:]
                db[nome] = entry
                total += 1
            return total

        return int(self.store.update(_mut, default={}))
