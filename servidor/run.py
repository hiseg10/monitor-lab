from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from servidor.api.app import create_app
from servidor.core.config import load_settings
from servidor.core.files import sync_shared_files
from servidor.core.security import get_api_token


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
    app = create_app(settings)
    get_api_token(settings)
    cluster = app.extensions["cluster"]
    shared = app.extensions["shared_files"]
    if settings.peers:
        threading.Thread(
            target=_peer_sync_loop, args=(settings, cluster, shared), daemon=True,
        ).start()
    app.run(host=settings.host, port=settings.port, threaded=True)


if __name__ == "__main__":
    main()
