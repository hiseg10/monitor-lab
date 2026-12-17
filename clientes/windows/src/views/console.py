from __future__ import annotations

import time

from clientes.windows.api.client import MonitorClient
from clientes.windows.core.config import ClientConfig
from clientes.windows.src.model.snapshot import build_snapshot


def run_console(cfg: ClientConfig, once: bool = False) -> None:
    client = MonitorClient(cfg.server_url)
    while True:
        snap = build_snapshot(cfg)
        try:
            resp = client.ping(snap.to_payload())
            print(f"[{snap.maquina}] ping ok: {resp}")
        except Exception as exc:
            print(f"[{snap.maquina}] falha no ping: {exc}")
        if once:
            return
        time.sleep(cfg.interval)
