from __future__ import annotations

import glob
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path


def tamanho_arvore(caminho: str) -> int:
    total = 0
    try:
        for raiz, _dirs, arquivos in os.walk(caminho):
            for nome in arquivos:
                try:
                    total += os.path.getsize(os.path.join(raiz, nome))
                except OSError:
                    pass
    except Exception:
        pass
    return total


def apagar_conteudo(caminho: str, dias: int = 0) -> tuple[int, int]:
    livre = 0
    itens = 0
    if not caminho or not os.path.isdir(caminho):
        return livre, itens
    limite = time.time() - max(0, dias) * 86400
    try:
        entradas = list(os.scandir(caminho))
    except OSError:
        return livre, itens
    for entrada in entradas:
        try:
            st = entrada.stat(follow_symlinks=False)
            if st.st_mtime > limite:
                continue
            eh_dir = entrada.is_dir(follow_symlinks=False)
            tam = tamanho_arvore(entrada.path) if eh_dir else st.st_size
            if eh_dir:
                shutil.rmtree(entrada.path, ignore_errors=True)
            else:
                os.remove(entrada.path)
            if not os.path.exists(entrada.path):
                livre += tam
                itens += 1
        except OSError:
            continue
    return livre, itens


def faxina(cfg: dict | None = None, pastas_temp: list[str] | None = None) -> str:
    cfg = cfg or {}
    livre = 0
    itens = 0
    pastas = pastas_temp if pastas_temp is not None else [
        os.environ.get("TEMP"), tempfile.gettempdir(),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Temp"),
    ]
    vistos = set()
    for pasta in pastas:
        if not pasta or pasta in vistos:
            continue
        vistos.add(pasta)
        l, i = apagar_conteudo(pasta, 1)
        livre += l
        itens += i

    local = os.environ.get("LOCALAPPDATA", "")
    if local:
        pasta_sysava = os.path.join(local, "SysAva")
        for padrao in ("*.novo", "*.bak", "*.old", "*.tmp"):
            for p in glob.glob(os.path.join(pasta_sysava, padrao)):
                try:
                    tam = os.path.getsize(p)
                    os.remove(p)
                    livre += tam
                    itens += 1
                except OSError:
                    pass

    if cfg.get("lixeira"):
        try:
            subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"],
                capture_output=True, timeout=120,
            )
            itens += 1
        except Exception:
            pass

    mb = livre / (1024 * 1024)
    return f"ok: {mb:.0f} MB liberados, {itens} itens"
