from __future__ import annotations

import concurrent.futures
import json
import os
import socket
import time
import urllib.request
from dataclasses import dataclass

DISCOVERY_REQUEST = b"MONITOR_DISCOVER"
REPLY_PREFIX = "MONITOR_SERVER"
DEFAULT_SCAN_PREFIXES = ("192.168.10", "192.168.11")


@dataclass(frozen=True)
class ServerAnnouncement:
    url: str
    hostname: str
    role: str = "primary"
    preferred: bool = False


def parse_reply(texto: str, default_port: int = 5000) -> ServerAnnouncement | None:
    partes = str(texto or "").strip().split()
    if len(partes) < 2 or partes[0] != REPLY_PREFIX:
        return None
    hostport = partes[1]
    if ":" in hostport:
        host, porta = hostport.rsplit(":", 1)
    else:
        host, porta = hostport, str(default_port)
    try:
        porta_int = int(porta)
    except ValueError:
        return None
    if not host or porta_int <= 0:
        return None
    return ServerAnnouncement(
        url=f"http://{host}:{porta_int}",
        hostname=partes[2] if len(partes) > 2 else host,
        role=partes[3] if len(partes) > 3 else "primary",
        preferred=bool(len(partes) > 4 and partes[4] in ("1", "true", "True", "yes")),
    )


def choose_server(anuncios: list[ServerAnnouncement]) -> ServerAnnouncement | None:
    if not anuncios:
        return None
    preferidos = [a for a in anuncios if a.preferred]
    if preferidos:
        return preferidos[0]
    primarios = [a for a in anuncios if a.role == "primary"]
    if primarios:
        return primarios[0]
    return anuncios[0]


def _prefixo_local() -> str | None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        partes = ip.split(".")
        if len(partes) == 4:
            return ".".join(partes[:3])
    except Exception:
        pass
    finally:
        sock.close()
    return None


def _prefixos_scan() -> list[str]:
    env = os.environ.get("MONITOR_SCAN_PREFIXES", "").strip()
    if env:
        return [p.strip() for p in env.split(",") if p.strip()]
    prefixos = []
    local = _prefixo_local()
    if local:
        prefixos.append(local)
    for p in DEFAULT_SCAN_PREFIXES:
        if p not in prefixos:
            prefixos.append(p)
    return prefixos


def _sondar_http(host: str, porta: int, timeout: float) -> ServerAnnouncement | None:
    try:
        with urllib.request.urlopen(f"http://{host}:{porta}/health", timeout=timeout) as resp:
            if resp.status != 200:
                return None
            dados = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None
    if not isinstance(dados, dict) or dados.get("app") != "monitor-lab":
        return None
    return ServerAnnouncement(
        url=f"http://{host}:{porta}",
        hostname=str(dados.get("hostname") or host),
        role=str(dados.get("role") or "primary"),
        preferred=bool(dados.get("preferred")),
    )


def scan_http(port: int = 5000, timeout: float = 0.35) -> str | None:
    hosts = [f"{p}.{i}" for p in _prefixos_scan() for i in range(1, 255)]
    anuncios: list[ServerAnnouncement] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=96) as pool:
        for anuncio in pool.map(lambda h: _sondar_http(h, port, timeout), hosts):
            if anuncio:
                anuncios.append(anuncio)
    escolhido = choose_server(anuncios)
    return escolhido.url if escolhido else None


def discover_server(port: int = 5001, timeout: float = 1.5,
                    broadcast: str = "255.255.255.255") -> str | None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.settimeout(0.4)
        try:
            sock.sendto(DISCOVERY_REQUEST, (broadcast, int(port)))
        except OSError:
            pass
        anuncios: list[ServerAnnouncement] = []
        fim = time.time() + timeout
        while time.time() < fim:
            try:
                dados, _addr = sock.recvfrom(1024)
            except socket.timeout:
                continue
            except OSError:
                break
            anuncio = parse_reply(dados.decode("utf-8", errors="ignore"))
            if anuncio:
                anuncios.append(anuncio)
                if anuncio.preferred:
                    break
        escolhido = choose_server(anuncios)
        return escolhido.url if escolhido else None
    finally:
        try:
            sock.close()
        except Exception:
            pass
