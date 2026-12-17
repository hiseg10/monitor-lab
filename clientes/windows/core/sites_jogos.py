from __future__ import annotations

import ctypes
import sys
import time
from pathlib import Path

from clientes.windows.core.config import default_data_dir

BLOCKED_PROCESS_KEYWORDS = [
    "roblox", "robloxplayer", "robloxstudio", "leagueclient", "league of legends",
    "fortnite", "fortnitelauncher", "epicgameslauncher",
]

BLOCKED_SITE_KEYWORDS = [
    "loki", "poki", "friv", "y8", "clickjogos", "gartic", "jogos", "jogar",
    "roblox", "fortnite", "epicgames", "steam", "crazygames", "minijogos",
    "jogos360", "temple run", "subway surf", "among us", "free fire",
    "league of legends", "counter-strike", "minecraft",
]

SOCIAL_KEYWORDS = [
    "youtube", "instagram", "tiktok", "facebook", "twitter", "x.com", "netflix",
    "twitch", "spotify", "whatsapp",
]

JANELA_BLOQUEIO_KEYWORDS = BLOCKED_SITE_KEYWORDS + SOCIAL_KEYWORDS + ["roblox.com"]

BROWSER_PROCESS_KEYWORDS = ["chrome", "msedge", "firefox", "brave", "opera", "iexplore", "chromium"]

ANON_PROCESS_KEYWORDS = ["tor.exe", "i2p.exe", "torbrowser.exe"]
ANON_WINDOW_KEYWORDS = ["tor browser", "dark web", ".onion"]


def _estado_path(data_dir: Path | None) -> Path:
    base = Path(data_dir) if data_dir else default_data_dir()
    return base / "block_state.json"


def bloqueio_ativo(data_dir: Path | None) -> bool:
    try:
        import json
        dados = json.loads(_estado_path(data_dir).read_text(encoding="utf-8"))
        return bool(isinstance(dados, dict) and dados.get("ativo"))
    except Exception:
        return False


def set_bloqueio(data_dir: Path | None, ativo: bool) -> None:
    caminho = _estado_path(data_dir)
    try:
        if ativo:
            caminho.parent.mkdir(parents=True, exist_ok=True)
            import json
            caminho.write_text(json.dumps({"ativo": True, "desde": time.time()}), encoding="utf-8")
        elif caminho.exists():
            caminho.unlink()
    except Exception:
        pass


def _processos():
    try:
        import psutil
        return list(psutil.process_iter(["name"]))
    except Exception:
        return []


def _matar_processos(keywords) -> list[str]:
    mortos = []
    for proc in _processos():
        try:
            nome = (proc.info.get("name") or "").lower()
            if nome and any(k in nome for k in keywords):
                proc.kill()
                mortos.append(nome)
        except Exception:
            pass
    return mortos


def _fechar_janelas(keywords) -> list[str]:
    if sys.platform != "win32":
        return []
    fechadas: list[str] = []
    try:
        user32 = ctypes.windll.user32
        WM_CLOSE = 0x0010
        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

        def _callback(hwnd, _lparam):
            try:
                n = user32.GetWindowTextLengthW(hwnd)
                if n <= 0:
                    return True
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                titulo = buf.value or ""
                low = titulo.lower()
                if any(k in low for k in keywords):
                    user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
                    fechadas.append(titulo)
            except Exception:
                pass
            return True

        user32.EnumWindows(WNDENUMPROC(_callback), 0)
    except Exception:
        return fechadas
    return fechadas


def fechar_sites_jogos() -> tuple[int, int]:
    mortos = _matar_processos(BLOCKED_PROCESS_KEYWORDS)
    fechadas = _fechar_janelas(JANELA_BLOQUEIO_KEYWORDS)
    return len(mortos), len(fechadas)


def bloquear_sites_jogos(data_dir: Path | None) -> tuple[int, int]:
    set_bloqueio(data_dir, True)
    return fechar_sites_jogos()


def desbloquear_sites_jogos(data_dir: Path | None) -> None:
    set_bloqueio(data_dir, False)


def bloquear_jogos() -> tuple[int, int]:
    mortos = _matar_processos(BLOCKED_PROCESS_KEYWORDS)
    fechadas = _fechar_janelas(BLOCKED_SITE_KEYWORDS)
    return len(mortos), len(fechadas)


def bloquear_sites() -> int:
    return len(_fechar_janelas(BLOCKED_SITE_KEYWORDS + SOCIAL_KEYWORDS))


def bloquear_navegador() -> list[str]:
    return _matar_processos(BROWSER_PROCESS_KEYWORDS)


def bloquear_anonimos() -> tuple[int, int]:
    mortos = _matar_processos(ANON_PROCESS_KEYWORDS)
    fechadas = _fechar_janelas(ANON_WINDOW_KEYWORDS)
    return len(mortos), len(fechadas)


def aplicar_watchdog(data_dir: Path | None) -> tuple[int, int]:
    if not bloqueio_ativo(data_dir):
        return 0, 0
    return fechar_sites_jogos()
