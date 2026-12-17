from __future__ import annotations

import logging
import sys
import threading
import time
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from servidor.api.app import create_app
from servidor.core.config import load_settings
from servidor.core.discovery import start_discovery_responder
from servidor.core.files import sync_shared_files
from servidor.core.security import get_api_token


def _configurar_log(settings) -> None:
    try:
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            filename=str(settings.data_dir / "server.log"),
            level=logging.INFO,
            format="%(asctime)s - %(levelname)s - %(message)s",
        )
    except Exception:
        pass


def _peer_sync_loop(settings, cluster, shared, interval: float = 5.0) -> None:
    while True:
        try:
            cluster.refresh_peers()
        except Exception:
            pass
        if settings.file_sync_enabled:
            try:
                sync_shared_files(settings, shared)
            except Exception:
                pass
        time.sleep(interval)


def main() -> None:
    settings = load_settings()
    _configurar_log(settings)
    app = create_app(settings)
    get_api_token(settings)
    cluster = app.extensions["cluster"]
    shared = app.extensions["shared_files"]
    if getattr(settings, "discovery_port", 0):
        start_discovery_responder(settings, cluster)
    if settings.peers:
        threading.Thread(
            target=_peer_sync_loop, args=(settings, cluster, shared), daemon=True,
        ).start()
    try:
        from waitress import serve
        serve(app, host=settings.host, port=settings.port, threads=16)
    except Exception:
        app.run(host=settings.host, port=settings.port, threaded=True)


if __name__ == "__main__":
    main()
