from __future__ import annotations

import ctypes
import json
import os
import re
import subprocess
import sys
import threading
import webbrowser

from clientes.windows.core import estrutura, sites_jogos
from clientes.windows.core.atividades import enviar_atividades
from clientes.windows.core.context import CommandContext
from clientes.windows.core.faxina import faxina
from clientes.windows.core.volume import definir_volume

PROVA_MOTRIZ_URL = "https://prova-motriz.jovensgenios.com/entrar"


def _alerta(texto: str) -> None:
    mensagem = str(texto or "Alerta do laboratorio")
    if sys.platform != "win32":
        print(f"[ALERTA] {mensagem}")
        return

    def _mostrar():
        try:
            ctypes.windll.user32.MessageBoxW(
                0, mensagem, "Monitor de Laboratorio", 0x40,
            )
        except Exception:
            pass

    threading.Thread(target=_mostrar, daemon=True).start()


def _executar(args: list[str]) -> None:
    flags = 0x08000000 if sys.platform == "win32" else 0
    subprocess.Popen(args, creationflags=flags)


def _normalizar_url(url: str) -> str:
    url = str(url or "").strip().strip("\"'")
    if url and not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", url):
        url = "https://" + url
    return url


def _abrir_url(msg: str) -> str:
    url = PROVA_MOTRIZ_URL
    texto = (msg or "").strip()
    if texto.startswith("{"):
        try:
            dados = json.loads(texto)
            if isinstance(dados, dict):
                url = (dados.get("url") or "").strip() or PROVA_MOTRIZ_URL
        except Exception:
            pass
    elif texto:
        url = texto
    url = _normalizar_url(url)
    opened = webbrowser.open(url)
    return url if opened is not False else url


def execute_command(cmd: str, msg: str = "", ctx: CommandContext | None = None) -> str:
    ctx = ctx or CommandContext()
    comando = str(cmd or "").strip()
    texto = str(msg or "")
    low = comando.lower()
    if not comando:
        return "ignorado: comando vazio"

    if "alerta" in low:
        _alerta(texto or "Alerta do laboratorio")
        return "ok: alerta exibido"
    if "prova motriz" in low or "abrir site" in low or ("abrir" in low and "prova" in low):
        url = _abrir_url(texto)
        return f"ok: aberto {url}"
    if "enviar atividades" in low:
        return enviar_atividades(ctx.server_url, texto)
    if "estruturar pastas" in low:
        destino, criadas = estrutura.criar_estrutura(texto)
        return f"ok: {destino} ({criadas} aulas)"
    if "desbloquear" in low and ("sites" in low or "jogos" in low):
        sites_jogos.desbloquear_sites_jogos(ctx.data_dir)
        return "ok: bloqueio removido"
    if "fechar sites" in low and "jogos" in low:
        mortos, fechadas = sites_jogos.fechar_sites_jogos()
        return f"ok: {mortos} processo(s), {fechadas} janela(s) fechada(s)"
    if "bloquear jogos" in low:
        mortos, fechadas = sites_jogos.bloquear_jogos()
        return f"ok: {mortos} processo(s), {fechadas} janela(s)"
    if "bloquear anonimos" in low:
        mortos, fechadas = sites_jogos.bloquear_anonimos()
        return f"ok: {mortos} processo(s), {fechadas} janela(s)"
    if "bloquear navegador" in low:
        mortos = sites_jogos.bloquear_navegador()
        return f"ok: {len(mortos)} navegador(es) fechado(s)"
    if "bloquear sites/jogos" in low or ("bloquear" in low and "sites/jogos" in low):
        mortos, fechadas = sites_jogos.bloquear_sites_jogos(ctx.data_dir)
        return f"ok: bloqueio ativado ({mortos} processo(s), {fechadas} janela(s))"
    if "bloquear sites" in low:
        fechadas = sites_jogos.bloquear_sites()
        return f"ok: {fechadas} janela(s) fechada(s)"
    if "faxina" in low:
        cfg = {}
        if texto.startswith("{"):
            try:
                cfg = json.loads(texto) or {}
            except Exception:
                cfg = {}
        return faxina(cfg)
    if "volume" in low:
        m = re.search(r"(\d{1,3})\s*%", comando)
        pct = int(m.group(1)) if m else 30
        ok = definir_volume(pct)
        return f"ok: volume {pct}%" if ok else "erro: falha ao definir volume"
    if "desligar" in low:
        _executar(["shutdown", "/s", "/f", "/t", "0"])
        return "ok: desligando"
    if "reiniciar" in low:
        _executar(["shutdown", "/r", "/f", "/t", "0"])
        return "ok: reiniciando"
    if "logoff" in low or "deslogar" in low:
        _executar(["shutdown", "/l", "/f"])
        return "ok: logoff"
    return f"ignorado: comando nao suportado ({comando})"
