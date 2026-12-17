from __future__ import annotations

import hashlib
import json
import os
import threading
import urllib.parse
import urllib.request
from pathlib import Path, PurePosixPath
from typing import Any


class SharedFileTooLarge(ValueError):
    pass


def shared_dir(settings) -> Path:
    caminho = getattr(settings, "shared_dir", None)
    return Path(caminho) if caminho else Path(settings.data_dir) / "shared"


def safe_relpath(name: str) -> str:
    if not name or not str(name).strip():
        raise ValueError("nome de arquivo vazio")
    raw = str(name).replace("\\", "/")
    if raw.startswith("/"):
        raise ValueError("caminho absoluto nao permitido")
    if any(ord(ch) < 32 for ch in raw):
        raise ValueError("caractere invalido no caminho")
    partes = PurePosixPath(raw).parts
    if not partes or any(p in ("", ".", "..") or ":" in p for p in partes):
        raise ValueError("caminho invalido")
    return "/".join(partes)


def _sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as fh:
        for bloco in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest()


class SharedFiles:
    def __init__(self, root: Path, max_bytes: int | None = None):
        self.root = Path(root)
        self.max_bytes = max_bytes
        self._lock = threading.Lock()

    def resolve(self, relpath: str) -> Path:
        rel = safe_relpath(relpath)
        base = self.root.resolve()
        alvo = (base / rel).resolve()
        if base != alvo and base not in alvo.parents:
            raise ValueError("caminho fora da pasta compartilhada")
        return alvo

    def metadata(self, relpath: str) -> dict[str, Any]:
        alvo = self.resolve(relpath)
        if not alvo.is_file():
            raise FileNotFoundError(relpath)
        st = alvo.stat()
        return {
            "path": safe_relpath(relpath),
            "size": st.st_size,
            "mtime": st.st_mtime,
            "sha256": _sha256(alvo),
        }

    def list_files(self) -> list[dict[str, Any]]:
        if not self.root.is_dir():
            return []
        saida: list[dict[str, Any]] = []
        base = self.root.resolve()
        for raiz, _dirs, arquivos in os.walk(base):
            for nome in arquivos:
                if nome.endswith(".tmp"):
                    continue
                caminho = Path(raiz) / nome
                try:
                    rel = caminho.resolve().relative_to(base).as_posix()
                    meta = self.metadata(rel)
                except Exception:
                    continue
                saida.append(meta)
        saida.sort(key=lambda item: item["path"])
        return saida

    def read(self, relpath: str) -> bytes:
        alvo = self.resolve(relpath)
        if not alvo.is_file():
            raise FileNotFoundError(relpath)
        return alvo.read_bytes()

    def save(self, relpath: str, data: bytes, mtime: float | None = None) -> dict[str, Any]:
        if self.max_bytes is not None and len(data) > self.max_bytes:
            raise SharedFileTooLarge(
                f"arquivo maior que o limite de {self.max_bytes // (1024 * 1024)} MB"
            )
        alvo = self.resolve(relpath)
        alvo.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            tmp = alvo.with_name(f".{alvo.name}.{os.getpid()}.{threading.get_ident()}.tmp")
            tmp.write_bytes(data)
            if mtime is not None:
                try:
                    os.utime(tmp, (float(mtime), float(mtime)))
                except (OSError, ValueError):
                    pass
            os.replace(tmp, alvo)
        return self.metadata(relpath)


def _peer_headers(settings) -> dict[str, str]:
    token = getattr(settings, "peer_token", "")
    return {"X-Monitor-Peer-Token": token} if token else {}


def _get_json(url: str, headers: dict[str, str], timeout: float) -> dict[str, Any]:
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get_bytes(url: str, headers: dict[str, str], timeout: float) -> bytes:
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _put_bytes(url: str, data: bytes, mtime: float,
               headers: dict[str, str], timeout: float) -> None:
    cab = {**headers, "Content-Type": "application/octet-stream", "X-File-Mtime": str(mtime)}
    req = urllib.request.Request(url, data=data, headers=cab, method="PUT")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        if resp.status >= 300:
            raise RuntimeError(f"HTTP {resp.status}")


def sync_shared_files(settings, shared: SharedFiles, timeout: float = 5.0) -> dict[str, int]:
    headers = _peer_headers(settings)
    enviados = 0
    baixados = 0
    for peer_url in getattr(settings, "peers", ()) or ():
        base = peer_url.rstrip("/")
        try:
            lista = _get_json(base + "/api/peer/files", headers, timeout)
        except Exception:
            continue
        remotos = {
            item["path"]: item for item in (lista.get("files") or [])
            if isinstance(item, dict) and item.get("path")
        }
        locais = {item["path"]: item for item in shared.list_files()}
        for rel, remoto in remotos.items():
            local = locais.get(rel)
            precisa_baixar = local is None
            if local is not None and local.get("sha256") != remoto.get("sha256"):
                if float(remoto.get("mtime") or 0) > float(local.get("mtime") or 0) + 2:
                    precisa_baixar = True
            if not precisa_baixar:
                continue
            try:
                url = base + "/api/peer/files/" + urllib.parse.quote(rel, safe="/")
                dados = _get_bytes(url, headers, timeout)
                shared.save(rel, dados, mtime=remoto.get("mtime"))
                baixados += 1
            except Exception:
                continue
        locais = {item["path"]: item for item in shared.list_files()}
        for rel, local in locais.items():
            remoto = remotos.get(rel)
            precisa_enviar = remoto is None
            if remoto is not None and local.get("sha256") != remoto.get("sha256"):
                if float(local.get("mtime") or 0) > float(remoto.get("mtime") or 0) + 2:
                    precisa_enviar = True
            if not precisa_enviar:
                continue
            try:
                url = base + "/api/peer/files/" + urllib.parse.quote(rel, safe="/")
                _put_bytes(url, shared.read(rel), float(local.get("mtime") or 0), headers, timeout)
                enviados += 1
            except Exception:
                continue
    return {"enviados": enviados, "baixados": baixados}
