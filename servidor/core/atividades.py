from __future__ import annotations

import os
import re
import time
from pathlib import Path
from typing import Any


def nome_seguro(maquina: str) -> str:
    nome = re.sub(r"[^A-Za-z0-9._-]+", "_", str(maquina or ""))[:80]
    return nome or "maquina"


class AtividadesStore:
    def __init__(self, root: Path):
        self.root = Path(root)

    def list_files(self) -> list[dict[str, Any]]:
        if not self.root.is_dir():
            return []
        itens = []
        for arquivo in self.root.glob("*.zip"):
            try:
                st = arquivo.stat()
            except OSError:
                continue
            itens.append({
                "arquivo": arquivo.name,
                "size": st.st_size,
                "mtime": st.st_mtime,
                "quando": time.strftime("%d/%m/%Y %H:%M", time.localtime(st.st_mtime)),
            })
        itens.sort(key=lambda item: item["mtime"], reverse=True)
        return itens

    def save_upload(self, maquina: str, file_storage) -> dict[str, Any]:
        nome = nome_seguro(maquina) + ".zip"
        self.root.mkdir(parents=True, exist_ok=True)
        destino = self.root / nome
        tmp = self.root / (nome + ".tmp")
        file_storage.save(tmp)
        os.replace(tmp, destino)
        st = destino.stat()
        return {"arquivo": nome, "size": st.st_size, "mtime": st.st_mtime}

    def path(self, nome: str) -> Path:
        seguro = os.path.basename(str(nome or ""))
        if not seguro.lower().endswith(".zip"):
            raise ValueError("arquivo invalido")
        caminho = (self.root / seguro).resolve()
        base = self.root.resolve()
        if base not in caminho.parents:
            raise ValueError("arquivo invalido")
        if not caminho.is_file():
            raise FileNotFoundError(seguro)
        return caminho
