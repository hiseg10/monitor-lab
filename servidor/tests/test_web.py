from __future__ import annotations

import io

from servidor.api.app import create_app
from servidor.core.config import Settings


def _app(tmp_path):
    settings = Settings(host="127.0.0.1", port=0, data_dir=tmp_path, version="test")
    app = create_app(settings)
    app.config["TESTING"] = True
    return app


def _client(tmp_path):
    client = _app(tmp_path).test_client()
    client.post("/login", data={"username": "admin", "password": "admin"})
    return client


def test_telas_tem_navegacao(tmp_path):
    client = _client(tmp_path)
    for rota, texto in (("/", "Monitoramento"), ("/controle", "Enviar acoes"),
                        ("/ferramentas", "Backup de atividades")):
        html = client.get(rota).get_data(as_text=True)
        assert texto in html
        assert 'href="/controle?tema=' in html
        assert 'href="/ferramentas?tema=' in html


def test_controle_envia_acao_e_mensagem(tmp_path):
    client = _client(tmp_path)
    client.post("/ping", json={"maquina": "PC01", "user": "ALUNO"})
    resp = client.post("/controle/enviar", data={
        "maquina": "PC01", "acao": "Enviar Alerta Visual", "msg": "Foco",
    })
    assert resp.status_code == 302
    assert "/controle?tema=" in resp.headers["Location"]
    ping = client.post("/ping", json={"maquina": "PC01"}).get_json()
    assert ping["pending_command"] == "Enviar Alerta Visual"
    assert ping["command_msg"] == "Foco"


def test_controle_todas_online_e_comando_personalizado(tmp_path):
    client = _client(tmp_path)
    client.post("/ping", json={"maquina": "PC01"})
    client.post("/ping", json={"maquina": "PC02"})
    resp = client.post("/controle/enviar", data={
        "todas": "1", "comando": "Bloquear Jogos",
    })
    assert resp.status_code == 302
    for maquina in ("PC01", "PC02"):
        ping = client.post("/ping", json={"maquina": maquina}).get_json()
        assert ping["pending_command"] == "Bloquear Jogos"


def test_controle_sem_maquina_da_erro(tmp_path):
    client = _client(tmp_path)
    resp = client.post("/controle/enviar", data={"acao": "Faxina (limpeza)"})
    assert resp.status_code == 302
    assert "erro=" in resp.headers["Location"]


def test_ferramentas_backup_atividades_upload_e_download(tmp_path):
    client = _client(tmp_path)
    client.post("/ping", json={"maquina": "PC03"})
    resp = client.post("/ferramentas/backup", data={"todas": "1"})
    assert resp.status_code == 302
    ping = client.post("/ping", json={"maquina": "PC03"}).get_json()
    assert ping["pending_command"] == "Enviar Atividades"
    assert "Documents" in ping["command_msg"]

    up = client.post("/upload/atividades", data={
        "maquina": "PC03",
        "file": (io.BytesIO(b"PKzip-conteudo"), "atividades.zip"),
    }, content_type="multipart/form-data")
    assert up.status_code == 200
    assert up.get_json()["arquivo"] == "PC03.zip"

    html = client.get("/ferramentas").get_data(as_text=True)
    assert "PC03.zip" in html
    dl = client.get("/ferramentas/atividades/PC03.zip")
    assert dl.data == b"PKzip-conteudo"


def test_ferramentas_arquivos_upload_e_download(tmp_path):
    client = _client(tmp_path)
    resp = client.post("/ferramentas/arquivos", data={
        "caminho": "updates/app.bin",
        "arquivo": (io.BytesIO(b"binario"), "app.bin"),
    }, content_type="multipart/form-data")
    assert resp.status_code == 302
    html = client.get("/ferramentas").get_data(as_text=True)
    assert "updates/app.bin" in html
    dl = client.get("/ferramentas/arquivos/updates/app.bin")
    assert dl.data == b"binario"
