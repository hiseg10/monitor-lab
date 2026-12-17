from __future__ import annotations

from servidor.api.app import create_app
from servidor.core.config import Settings


def _app(tmp_path):
    settings = Settings(host="127.0.0.1", port=0, data_dir=tmp_path, version="test")
    app = create_app(settings)
    app.config["TESTING"] = True
    return app


def test_health(tmp_path):
    client = _app(tmp_path).test_client()
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["app"] == "monitor-lab"
    assert data["status"] == "online"
    assert data["version"] == "test"


def test_ping_registra_maquina_e_status(tmp_path):
    client = _app(tmp_path).test_client()
    resp = client.post("/ping", json={
        "maquina": "PC02-LAB01", "user": "ALUNO", "ip": "192.168.10.10",
        "agent_build": 1, "activity": "Aula", "category": "Produtivo",
    })
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"

    status = client.get("/api/status").get_json()
    assert "PC02-LAB01" in status
    assert status["PC02-LAB01"]["user"] == "ALUNO"
    assert status["PC02-LAB01"]["agent_build"] == 1


def test_ping_guarda_resultado_do_comando(tmp_path):
    client = _app(tmp_path).test_client()
    client.post("/ping", json={
        "maquina": "PC01", "last_cmd": "Enviar Alerta Visual",
        "last_result": "ok: alerta exibido", "last_cmd_at": "10:00:00",
    })
    status = client.get("/api/status").get_json()["PC01"]
    assert status["last_cmd"] == "Enviar Alerta Visual"
    assert status["last_result"] == "ok: alerta exibido"
    assert status["last_cmd_at"] == "10:00:00"


def test_ping_sem_maquina_da_400(tmp_path):
    client = _app(tmp_path).test_client()
    assert client.post("/ping", json={}).status_code == 400


def test_dashboard_lista_maquina(tmp_path):
    client = _app(tmp_path).test_client()
    client.post("/login", data={"username": "admin", "password": "admin"})
    client.post("/ping", json={"maquina": "PC01", "user": "Aluno"})
    html = client.get("/").get_data(as_text=True)
    assert "PC01" in html
    assert "Maquinas: 1" in html
