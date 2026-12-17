from __future__ import annotations

import logging
import socket
import threading
from typing import Any

DISCOVERY_REQUEST = b"MONITOR_DISCOVER"
REPLY_PREFIX = "MONITOR_SERVER"


def _ip_local_para(destino: str) -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect((destino, 80))
        return sock.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        sock.close()


def format_reply(cluster, settings, peer_ip: str) -> bytes:
    info = cluster.server_info()
    host = _ip_local_para(peer_ip or "8.8.8.8")
    return (
        f"{REPLY_PREFIX} {host}:{settings.port} {cluster.hostname} "
        f"{info.get('role', 'primary')} {1 if info.get('preferred') else 0}"
    ).encode("utf-8")


def run_udp_discovery(settings, cluster, interval: float = 1.0) -> None:
    porta = int(getattr(settings, "discovery_port", 5001) or 5001)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("", porta))
        sock.settimeout(interval)
    except Exception as exc:
        try:
            sock.close()
        except Exception:
            pass
        logging.error("Descoberta UDP indisponivel na porta %s: %s", porta, exc)
        return
    try:
        while True:
            try:
                dados, addr = sock.recvfrom(1024)
            except socket.timeout:
                continue
            except OSError:
                break
            if dados.strip() != DISCOVERY_REQUEST:
                continue
            try:
                sock.sendto(format_reply(cluster, settings, addr[0]), addr)
            except Exception:
                continue
    finally:
        try:
            sock.close()
        except Exception:
            pass


def start_discovery_responder(settings, cluster, interval: float = 1.0) -> threading.Thread:
    thread = threading.Thread(
        target=run_udp_discovery, args=(settings, cluster, interval), daemon=True,
        name="monitor-discovery",
    )
    thread.start()
    return thread
