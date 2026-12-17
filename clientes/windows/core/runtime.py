from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any, Callable

from clientes.windows.api.client import MonitorClient
from clientes.windows.core.commands import execute_command
from clientes.windows.core.config import ClientConfig
from clientes.windows.core.context import CommandContext
from clientes.windows.core.discovery import discover_server, scan_http
from clientes.windows.core.sites_jogos import aplicar_watchdog
from clientes.windows.src.model.snapshot import build_snapshot


class AgentRuntime:
    def __init__(self, cfg: ClientConfig,
                 client_factory: Callable[[str], Any] = MonitorClient,
                 executor: Callable[..., str] = execute_command,
                 discover: Callable[..., str | None] = discover_server):
        self.cfg = cfg
        self.client_factory = client_factory
        self.executor = executor
        self.discover = discover
        self.data_dir = cfg.resolved_data_dir()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.cache_file = self.data_dir / "server_url.txt"
        self.server_url = cfg.server_url or self._ler_cache()
        self.last_cmd = ""
        self.last_result = ""
        self.last_cmd_at = ""

    def _ler_cache(self) -> str:
        try:
            return self.cache_file.read_text(encoding="utf-8").strip()
        except Exception:
            return ""

    def _salvar_cache(self, url: str) -> None:
        try:
            self.cache_file.write_text(url, encoding="utf-8")
        except Exception:
            pass

    def _descobrir(self, forcar: bool = False) -> str:
        if self.cfg.server_url:
            self.server_url = self.cfg.server_url
            return self.server_url
        if self.server_url and not forcar:
            return self.server_url
        url = None
        try:
            url = self.discover(port=self.cfg.discovery_port)
        except Exception:
            url = None
        if not url:
            try:
                url = scan_http(port=5000)
            except Exception:
                url = None
        if not url:
            url = self._ler_cache() or "http://127.0.0.1:5000"
        self.server_url = url
        self._salvar_cache(url)
        return url

    def _payload(self) -> dict[str, Any]:
        dados = build_snapshot(self.cfg).to_payload()
        dados.update({
            "agent_version": self.cfg.agent_version,
            "last_cmd": self.last_cmd,
            "last_result": self.last_result,
            "last_cmd_at": self.last_cmd_at,
        })
        return dados

    def tick(self) -> dict[str, Any]:
        url = self._descobrir()
        if not url:
            raise RuntimeError("servidor nao encontrado")
        try:
            resposta = self.client_factory(url).ping(self._payload())
        except Exception:
            if self.cfg.server_url:
                raise
            url = self._descobrir(forcar=True)
            resposta = self.client_factory(url).ping(self._payload())
        comando = resposta.get("pending_command") if isinstance(resposta, dict) else None
        if comando:
            msg = str(resposta.get("command_msg") or "")
            ctx = CommandContext(server_url=url, data_dir=self.data_dir,
                                 hostname=self.cfg.hostname)
            try:
                resultado = self.executor(str(comando), msg, ctx)
            except Exception as exc:
                resultado = f"erro: {exc}"
            self.last_cmd = str(comando)
            self.last_result = str(resultado)[:300]
            self.last_cmd_at = time.strftime("%H:%M:%S")
            logging.info("Comando executado: %s -> %s", comando, resultado)
        return resposta if isinstance(resposta, dict) else {}

    def run(self, once: bool = False) -> None:
        while True:
            try:
                resposta = self.tick()
                if once:
                    print(f"[{self.cfg.hostname}] ping ok: {resposta}")
            except Exception as exc:
                logging.error("Falha no ciclo do agente: %s", exc)
                if once:
                    print(f"[{self.cfg.hostname}] falha: {exc}")
            if not once:
                try:
                    aplicar_watchdog(self.data_dir)
                except Exception:
                    pass
                time.sleep(max(1.0, float(self.cfg.interval)))
            else:
                return
