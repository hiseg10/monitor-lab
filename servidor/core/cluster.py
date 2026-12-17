from __future__ import annotations

import fnmatch
import json
import socket
import threading
import time
import urllib.request
from dataclasses import dataclass, field
from typing import Any

from servidor.core.config import Settings
from servidor.core.state import MachineStore


@dataclass
class Peer:
    url: str
    hostname: str = ""
    started_at: float = 0.0
    preferred: bool = False
    version: str = ""
    machines: dict[str, Any] = field(default_factory=dict)
    last_seen: float = 0.0


class Cluster:
    def __init__(self, settings: Settings, store: MachineStore,
                 started_at: float | None = None, hostname: str | None = None):
        self.settings = settings
        self.store = store
        self.hostname = hostname or socket.gethostname()
        self.started_at = time.time() if started_at is None else started_at
        self._peers: dict[str, Peer] = {}
        self._lock = threading.Lock()

    def is_preferred(self, hostname: str | None) -> bool:
        alvo = (hostname or "").lower()
        return any(
            fnmatch.fnmatch(alvo, padrao.lower())
            for padrao in self.settings.preferred_hosts if padrao
        )

    def _headers(self) -> dict[str, str]:
        token = self.settings.peer_token
        return {"X-Monitor-Peer-Token": token} if token else {}

    def refresh_peers(self, timeout: float = 2.0) -> None:
        snapshots: dict[str, Peer] = {}
        for url in self.settings.peers:
            base = url.rstrip("/")
            try:
                req = urllib.request.Request(base + "/api/peer/state", headers=self._headers())
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
            except Exception:
                continue
            if not isinstance(data, dict) or not data.get("hostname"):
                continue
            snapshots[base] = Peer(
                url=base,
                hostname=str(data.get("hostname") or ""),
                started_at=float(data.get("started_at") or 0),
                preferred=bool(data.get("preferred")) or self.is_preferred(data.get("hostname")),
                version=str(data.get("version") or ""),
                machines=data.get("machines") if isinstance(data.get("machines"), dict) else {},
                last_seen=time.time(),
            )
        with self._lock:
            self._peers = snapshots

    def peers_snapshot(self) -> dict[str, Peer]:
        with self._lock:
            return dict(self._peers)

    def role(self) -> str:
        peers = list(self.peers_snapshot().values())
        candidatos = [{
            "hostname": self.hostname,
            "started_at": self.started_at,
            "preferred": self.is_preferred(self.hostname),
        }]
        for peer in peers:
            if not peer.hostname:
                continue
            candidatos.append({
                "hostname": peer.hostname,
                "started_at": peer.started_at,
                "preferred": self.is_preferred(peer.hostname) or peer.preferred,
            })
        preferidos = [c for c in candidatos if c["preferred"]]
        pool = preferidos or candidatos
        vencedor = min(
            pool,
            key=lambda c: (c["started_at"] if c["started_at"] else float("inf"),
                           c["hostname"].lower()),
        )
        return "primary" if vencedor["hostname"] == self.hostname else "assistant"

    def merged_machines(self) -> dict[str, Any]:
        merged: dict[str, Any] = {}
        for nome, info in self.store.all().items():
            if isinstance(info, dict):
                item = dict(info)
                item["_owner"] = ""
                item["_peer"] = self.hostname
                merged[nome] = item
        for peer in self.peers_snapshot().values():
            for nome, info in peer.machines.items():
                if not isinstance(info, dict):
                    continue
                ts = float(info.get("last_seen") or 0)
                atual = merged.get(nome)
                atual_ts = float((atual or {}).get("last_seen") or 0)
                if not atual or ts > atual_ts:
                    item = dict(info)
                    item["_owner"] = peer.url
                    item["_peer"] = peer.hostname
                    merged[nome] = item
        return merged

    def online_machines(self, now: float | None = None) -> dict[str, Any]:
        now = time.time() if now is None else now
        limite = now - self.settings.offline_seconds
        return {
            nome: info for nome, info in self.merged_machines().items()
            if isinstance(info, dict) and float(info.get("last_seen") or 0) >= limite
        }

    def server_info(self) -> dict[str, Any]:
        return {
            "hostname": self.hostname,
            "version": self.settings.version,
            "role": self.role(),
            "preferred": self.is_preferred(self.hostname),
            "started_at": self.started_at,
            "uptime_seconds": round(time.time() - self.started_at),
            "peers": len(self.peers_snapshot()),
            "offline_seconds": self.settings.offline_seconds,
        }

    def dispatch(self, maquinas: list[str], acao: str, msg: str = "") -> int:
        alvo = [str(m).strip() for m in maquinas if str(m).strip()]
        if not alvo:
            return 0
        if self.settings.peers:
            self.refresh_peers()
        locais = self.store.all()
        peers = list(self.peers_snapshot().values())
        destinos: dict[str, list[str]] = {}
        para_local: list[str] = []
        for maquina in alvo:
            info_local = locais.get(maquina) if isinstance(locais.get(maquina), dict) else {}
            melhor_ts = float(info_local.get("last_seen") or 0)
            melhor_url = None
            for peer in peers:
                info = peer.machines.get(maquina) if isinstance(peer.machines.get(maquina), dict) else {}
                ts = float(info.get("last_seen") or 0)
                if ts > melhor_ts + 5:
                    melhor_ts = ts
                    melhor_url = peer.url
            if melhor_url:
                destinos.setdefault(melhor_url, []).append(maquina)
            else:
                para_local.append(maquina)

        enviados = self.store.enqueue(para_local, acao, msg) if para_local else 0
        for url, nomes in destinos.items():
            try:
                body = json.dumps({"maquinas": nomes, "acao": acao, "msg": msg}).encode("utf-8")
                headers = {"Content-Type": "application/json", **self._headers()}
                req = urllib.request.Request(url.rstrip("/") + "/api/peer/command",
                                             data=body, headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=3) as resp:
                    if resp.status < 300:
                        enviados += len(nomes)
                        continue
            except Exception:
                pass
            enviados += self.store.enqueue(nomes, acao, msg)
        return enviados
