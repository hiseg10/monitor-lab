from __future__ import annotations

import io

from servidor.api.app import create_app
from servidor.core.auth import UserStore, hash_password, verify_password
from servidor.core.config import Settings


def _app(tmp_path):
    settings = Settings(host="127.0.0.1", port=0, data_dir=tmp_path, version="test")
    app = create_app(settings)
    app.config["TESTING"] = True
    return app


def test_hash_e_verify_senha():
    guardado = hash_password("segredo")
    assert "segredo" not in guardado
    assert verify_password("segredo", guardado) is True
    assert verify_password("errada", guardado) is False
    assert verify_password("segredo", "lixo") is False


def test_admin_padrao_e_criado(tmp_path):
    store = UserStore(tmp_path / "users.json")
    assert store.verify("admin", "admin")["role"] == "admin"
    assert store.verify("admin", "errada") is None
    assert store.verify("ninguem", "admin") is None


def test_login_obrigatorio_e_logout(tmp_path):
    client = _app(tmp_path).test_client()
    resp = client.get("/controle")
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]

    login = client.get("/login")
    assert login.status_code == 200
    html = login.get_data(as_text=True)
    assert "Entrar no Monitor de Laboratorio" in html
    assert 'name="username"' in html

    ruim = client.post("/login", data={"username": "admin", "password": "x"})
    assert "Usuario ou senha invalidos" in ruim.get_data(as_text=True)

    bom = client.post("/login", data={"username": "admin", "password": "admin"})
    assert bom.status_code == 302
    assert bom.headers["Location"].startswith("/")
    assert "Usuario: <b>admin</b>" in client.get("/").get_data(as_text=True)
    assert client.get("/controle").status_code == 200
    assert client.get("/ferramentas").status_code == 200

    client.get("/logout")
    assert client.get("/").status_code == 302


def test_upload_atividades_nao_exige_login(tmp_path):
    client = _app(tmp_path).test_client()
    resp = client.post("/upload/atividades", data={
        "maquina": "PC01",
        "file": (io.BytesIO(b"zip"), "a.zip"),
    }, content_type="multipart/form-data")
    assert resp.status_code == 200
