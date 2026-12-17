from __future__ import annotations

import argparse
import dataclasses
import logging
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from clientes.windows.core.config import load_config
from clientes.windows.core.runtime import AgentRuntime


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Agente Windows do Monitor de Laboratorio")
    parser.add_argument("--once", action="store_true", help="faz um ping e sai")
    parser.add_argument("--server", default="", help="URL do servidor (ex.: http://192.168.11.85:5000)")
    parser.add_argument("--interval", type=float, default=0.0, help="intervalo em segundos")
    parser.add_argument("--discover", action="store_true", help="ignora cache e busca o servidor por UDP")
    args = parser.parse_args(argv)

    cfg = load_config()
    if args.server:
        cfg = dataclasses.replace(cfg, server_url=args.server.rstrip("/"))
    elif args.discover:
        cfg = dataclasses.replace(cfg, server_url="")
    if args.interval > 0:
        cfg = dataclasses.replace(cfg, interval=args.interval)

    data_dir = cfg.resolved_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=str(data_dir / "client.log"),
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    AgentRuntime(cfg).run(once=args.once)


if __name__ == "__main__":
    main()
