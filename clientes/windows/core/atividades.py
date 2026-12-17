from __future__ import annotations

import json
import os
import re
import shutil
import tempfile

from clientes.windows.core.faxina import tamanho_arvore


def candidatos_base(base: str | None) -> list[str]:
    candidatos: list[str] = []

    def _add(caminho: str | None):
        if not caminho:
            return
        caminho = os.path.expandvars(os.path.expanduser(str(caminho)))
        if caminho not in candidatos:
            candidatos.append(caminho)

    _add(base)
    usuario = os.path.expanduser("~")
    for perfil in (usuario,):
        _add(os.path.join(perfil, "Documents", "SysAva"))
        _add(os.path.join(perfil, "OneDrive", "Documents", "SysAva"))
    publico = os.environ.get("PUBLIC") or r"C:\Users\Public"
    _add(os.path.join(publico, "Documents", "SysAva"))
    return candidatos


def escolher_base(base: str | None = None) -> tuple[str | None, list[str]]:
    candidatos = candidatos_base(base)
    existentes = [p for p in candidatos if os.path.isdir(p)]
    for p in existentes:
        if tamanho_arvore(p) > 0:
            return p, candidatos
    if existentes:
        return existentes[0], candidatos
    return None, candidatos


def zipar_atividades(base: str, destino_dir: str | None = None) -> str:
    if not os.path.isdir(base):
        raise FileNotFoundError(base)
    destino_dir = destino_dir or tempfile.gettempdir()
    os.makedirs(destino_dir, exist_ok=True)
    import socket
    import time
    nome = f"atividades_{socket.gethostname()}_{time.strftime('%Y%m%d_%H%M%S')}"
    return shutil.make_archive(os.path.join(destino_dir, nome), "zip", root_dir=base)


def _multipart(campos: dict[str, str], arquivo_nome: str, arquivo_bytes: bytes) -> tuple[bytes, str]:
    import secrets
    boundary = "----MonitorLab" + secrets.token_hex(8)
    partes: list[bytes] = []
    for nome, valor in campos.items():
        partes.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{nome}"\r\n\r\n'
            f"{valor}\r\n".encode("utf-8")
        )
    partes.append(
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{arquivo_nome}"\r\n'
        f"Content-Type: application/zip\r\n\r\n".encode("utf-8")
        + arquivo_bytes
        + b"\r\n"
    )
    partes.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(partes), f"multipart/form-data; boundary={boundary}"


def enviar_atividades(server_url: str, msg: str = "") -> str:
    import socket
    import urllib.request

    if not server_url:
        raise RuntimeError("servidor desconhecido")
    base_informada = None
    texto = (msg or "").strip()
    if texto.startswith("{"):
        try:
            cfg = json.loads(texto)
            if isinstance(cfg, dict) and cfg.get("base"):
                base_informada = str(cfg["base"])
        except Exception:
            pass
    base, candidatos = escolher_base(base_informada)
    if not base:
        raise FileNotFoundError(
            "pasta de atividades nao encontrada (procurei: " + "; ".join(candidatos[:6]) + ")"
        )
    caminho = zipar_atividades(base)
    tamanho_mb = os.path.getsize(caminho) / (1024 * 1024)
    try:
        with open(caminho, "rb") as fh:
            conteudo = fh.read()
        corpo, content_type = _multipart(
            {"maquina": socket.gethostname()}, os.path.basename(caminho), conteudo,
        )
        url = server_url.rstrip("/") + "/upload/atividades"
        req = urllib.request.Request(
            url, data=corpo, headers={"Content-Type": content_type}, method="POST",
        )
        with urllib.request.urlopen(req, timeout=600) as resp:
            if resp.status >= 300:
                raise RuntimeError(f"HTTP {resp.status}")
    finally:
        try:
            os.remove(caminho)
        except OSError:
            pass
    return f"ok: {tamanho_mb:.1f} MB enviados de {base}"
