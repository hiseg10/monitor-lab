from __future__ import annotations

import ctypes
import getpass
import socket
import sys
from dataclasses import dataclass
from typing import Any

from clientes.windows.core.config import ClientConfig

JOGO_KEYWORDS = (
    "roblox", "league of legends", "leagueclient", "fortnite", "minecraft",
    "gta", "valorant", "counter-strike", "cs2", "dota", "free fire",
    "battle.net", "riot client", "loki", "poki", "friv", "crazygames",
)
DISTRACAO_KEYWORDS = (
    "youtube", "instagram", "tiktok", "facebook", "twitter", "x.com",
    "netflix", "twitch", "spotify", "whatsapp", "discord",
)


def _ip_local() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except Exception:
        return ""
    finally:
        sock.close()


def _janela_ativa() -> tuple[str, str]:
    if sys.platform != "win32":
        return "", ""
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return "", ""
        n = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        titulo = (buf.value or "").strip()
        pid = ctypes.c_ulong(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        processo = ""
        try:
            import psutil
            processo = psutil.Process(pid.value).name()
        except Exception:
            pass
        return titulo, processo
    except Exception:
        return "", ""


def classificar(activity: str, processo: str = "") -> str:
    texto = f"{activity or ''} {processo or ''}".lower()
    if not texto.strip():
        return ""
    if any(k in texto for k in JOGO_KEYWORDS):
        return "Jogo"
    if any(k in texto for k in DISTRACAO_KEYWORDS):
        return "Distracao"
    return "Produtivo"


@dataclass
class MachineSnapshot:
    maquina: str
    user: str
    ip: str = ""
    agent_build: int = 1
    activity: str = ""
    category: str = ""

    def to_payload(self) -> dict[str, Any]:
        return {
            "maquina": self.maquina,
            "user": self.user,
            "ip": self.ip,
            "agent_build": self.agent_build,
            "activity": self.activity,
            "category": self.category,
        }


def build_snapshot(cfg: ClientConfig) -> MachineSnapshot:
    titulo, processo = _janela_ativa()
    activity = titulo or processo
    return MachineSnapshot(
        maquina=cfg.hostname,
        user=getpass.getuser(),
        ip=_ip_local(),
        agent_build=cfg.agent_build,
        activity=activity,
        category=classificar(activity, processo),
    )
