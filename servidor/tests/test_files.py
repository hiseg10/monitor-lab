from __future__ import annotations

import hashlib
import json

import pytest

from servidor.api.app import create_app
from servidor.core.config import Settings
from servidor.core.files import SharedFiles, sync_shared_files
from servidor.core.security import get_api_token


def _settings(tmp_path, **kw):
    dados = dict(host="127.0.0.1", port=0, data_dir=tmp_path, version="test")
    dados.update(kw)
    return Settings(**dados)


def test_peer_files_upload_list_download(tmp_path):
    app = create_app(_settings(tmp_path, max_shared_mb=1))
    client = app.test_client()
    dados = b"conteudo do arquivo"
    resp = client.put("/api/peer/files/updates/app.bin", data=dados,
                      headers={"X-File-Mtime": "1000"})
    assert resp.status_code == 200
    meta = resp.get_json()["file"]
    assert meta["path"] == "updates/app.bin"
    assert meta["size"] == len(dados)
    assert meta["sha256"] == hashlib.sha256(dados).hexdigest()

    lista = client.get("/api/peer/files").get_json()["files"]
    assert [f["path"] for f in lista] == ["updates/app.bin"]

    dl = client.get("/api/peer/files/updates/app.bin")
    assert dl.status_code == 200
    assert dl.data == dados
    assert dl.headers["X-File-Sha256"] == meta["sha256"]


def test_peer_files_limite_e_caminho_invalido(tmp_path):
    app = create_app(_settings(tmp_path, max_shared_mb=0))
    client = app.test_client()
    assert client.put("/api/peer/files/a.bin", data=b"x").status_code == 413
    shared = app.extensions["shared_files"]
    with pytest.raises(ValueError):
        shared.save("..\\fora.txt", b"x")
    with pytest.raises(ValueError):
        shared.save("/abs.txt", b"x")
    with pytest.raises(ValueError):
        shared.read("../x")


def test_peer_files_exige_token_quando_configurado(tmp_path):
    app = create_app(_settings(tmp_path, peer_token="segredo"))
    client = app.test_client()
    assert client.get("/api/peer/files").status_code == 401
    h = {"X-Monitor-Peer-Token": "segredo"}
    assert client.get("/api/peer/files", headers=h).status_code == 200


def test_extension_files(tmp_path):
    settings = _settings(tmp_path)
    app = create_app(settings)
    client = app.test_client()
    assert client.get("/api/extension/files").status_code == 401
    h = {"X-Monitor-Token": get_api_token(settings)}
    assert client.put("/api/extension/files/configs/a.json", data=b"{}", headers=h).status_code == 200
    lista = client.get("/api/extension/files", headers=h).get_json()["files"]
    assert lista[0]["path"] == "configs/a.json"
    dl = client.get("/api/extension/files/configs/a.json", headers=h)
    assert dl.data == b"{}"


def test_sync_baixa_arquivo_do_peer(tmp_path, monkeypatch):
    settings = _settings(tmp_path, peers=("http://peer:5000",), peer_token="tok")
    shared = SharedFiles(tmp_path / "shared")
    dados = b"novo update"
    remoto = [{
        "path": "updates/app.bin", "size": len(dados), "mtime": 1000.0,
        "sha256": hashlib.sha256(dados).hexdigest(),
    }]
    chamadas = []

    class _Resp:
        status = 200

        def __init__(self, payload):
            self.payload = payload

        def read(self):
            return self.payload

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def _fake_urlopen(req, timeout=None):
        url = req.full_url
        chamadas.append((req.get_method(), url, req.headers))
        if url.endswith("/api/peer/files"):
            return _Resp(json.dumps({"ok": True, "files": remoto}).encode("utf-8"))
        if "/api/peer/files/updates/app.bin" in url:
            return _Resp(dados)
        raise AssertionError(url)

    monkeypatch.setattr("urllib.request.urlopen", _fake_urlopen)
    res = sync_shared_files(settings, shared)
    assert res["baixados"] == 1
    assert shared.read("updates/app.bin") == dados
    assert any("x-monitor-peer-token" in {k.lower() for k in h} for _, _, h in chamadas)


def test_sync_envia_arquivo_local_para_peer(tmp_path, monkeypatch):
    settings = _settings(tmp_path, peers=("http://peer:5000",))
    shared = SharedFiles(tmp_path / "shared")
    shared.save("configs/a.txt", b"local", mtime=1000.0)
    enviados = []

    class _Resp:
        status = 200

        def read(self):
            return b"{}"

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def _fake_urlopen(req, timeout=None):
        url = req.full_url
        if req.get_method() == "GET" and url.endswith("/api/peer/files"):
            return _Resp()
        if req.get_method() == "PUT" and "/api/peer/files/configs/a.txt" in url:
            enviados.append(req.data)
            return _Resp()
        raise AssertionError(url)

    monkeypatch.setattr("urllib.request.urlopen", _fake_urlopen)
    res = sync_shared_files(settings, shared)
    assert res["enviados"] == 1
    assert enviados == [b"local"]
