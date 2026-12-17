from __future__ import annotations

import json

from servidor.api.app import create_app
from servidor.core.cluster import Cluster, Peer
from servidor.core.config import Settings
from servidor.core.security import get_api_token
from servidor.core.state import MachineStore
from servidor.core.storage import JsonStore


def _settings(tmp_path, **kw):
    dados = dict(host="127.0.0.1", port=0, data_dir=tmp_path, version="test",
                 preferred_hosts=("PC01*",))
    dados.update(kw)
    return Settings(**dados)


def _cluster(tmp_path, hostname, started_at, **kw):
    settings = _settings(tmp_path, **kw)
    store = MachineStore(JsonStore(settings.data_dir / "machines.json"),
                         settings.command_ttl_seconds)
    return Cluster(settings, store, started_at=started_at, hostname=hostname), store


def test_pc01_preferido_fica_primary_mesmo_subindo_depois(tmp_path):
    notebook, _ = _cluster(tmp_path, "LenovoI5", started_at=100)
    notebook._peers["http://192.168.11.85:5000"] = Peer(
        url="http://192.168.11.85:5000", hostname="PC01LAB02",
        started_at=200, preferred=True,
    )
    assert notebook.role() == "assistant"

    pc01, _ = _cluster(tmp_path, "PC01LAB02", started_at=200)
    pc01._peers["http://192.168.11.91:5000"] = Peer(
        url="http://192.168.11.91:5000", hostname="LenovoI5", started_at=100,
    )
    assert pc01.role() == "primary"


def test_sem_preferido_vence_quem_iniciou_primeiro(tmp_path):
    a, _ = _cluster(tmp_path, "Notebook", started_at=100)
    a._peers["http://b:5000"] = Peer(url="http://b:5000", hostname="Outro", started_at=50)
    assert a.role() == "assistant"
    assert a._peers["http://b:5000"].started_at == 50


def test_extension_exige_token_e_enfileira_comando(tmp_path):
    settings = _settings(tmp_path)
    app = create_app(settings)
    client = app.test_client()
    assert client.get("/api/extension/status").status_code == 401
    assert client.post("/api/extension/command", json={}).status_code == 401

    token = get_api_token(settings)
    h = {"X-Monitor-Token": token}
    resp = client.get("/api/extension/status", headers=h)
    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["ok"] is True
    assert dados["server"]["role"] == "primary"
    assert "command" in dados["capabilities"]

    resp = client.post("/api/extension/command", headers=h, json={
        "maquinas": ["PC02-LAB01"], "acao": "Enviar Alerta Visual", "msg": "Oi",
    })
    assert resp.status_code == 200
    assert resp.get_json()["enviados"] == 1

    ping = client.post("/ping", json={"maquina": "PC02-LAB01", "user": "ALUNO"})
    assert ping.get_json()["pending_command"] == "Enviar Alerta Visual"
    assert ping.get_json()["command_msg"] == "Oi"
    assert "pending_command" not in client.post(
        "/ping", json={"maquina": "PC02-LAB01", "user": "ALUNO"}
    ).get_json()


def test_extension_command_todas_usa_online(tmp_path):
    settings = _settings(tmp_path)
    app = create_app(settings)
    client = app.test_client()
    h = {"X-Monitor-Token": get_api_token(settings)}
    client.post("/ping", json={"maquina": "PC01", "user": "ALUNO"})
    resp = client.post("/api/extension/command", headers=h,
                       json={"todas": True, "acao": "Atualizar"})
    assert resp.get_json()["enviados"] == 1


def test_peer_state_e_command_com_token(tmp_path):
    settings = _settings(tmp_path, peer_token="segredo")
    app = create_app(settings)
    client = app.test_client()
    assert client.get("/api/peer/state").status_code == 401
    h = {"X-Monitor-Peer-Token": "segredo"}
    estado = client.get("/api/peer/state", headers=h).get_json()
    assert estado["ok"] is True
    assert estado["hostname"]
    assert estado["machines"] == {}

    resp = client.post("/api/peer/command", headers=h,
                       json={"maquinas": ["PC03"], "acao": "Bloquear Sites"})
    assert resp.get_json()["enviados"] == 1
    ping = client.post("/ping", json={"maquina": "PC03"}).get_json()
    assert ping["pending_command"] == "Bloquear Sites"


def test_dispatch_encaminha_para_peer_dono_mais_recente(tmp_path, monkeypatch):
    cluster, _ = _cluster(tmp_path, "LenovoI5", started_at=100,
                          peers=("http://pc01:5000",))
    cluster._peers["http://pc01:5000"] = Peer(
        url="http://pc01:5000", hostname="PC01LAB02", started_at=90, preferred=True,
        machines={"PC07": {"maquina": "PC07", "last_seen": 1000.0}},
    )
    monkeypatch.setattr(cluster, "refresh_peers", lambda timeout=2.0: None)

    capturado = {}

    class _Resp:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def _fake_urlopen(req, timeout=None):
        capturado["url"] = req.full_url
        capturado["body"] = json.loads(req.data.decode("utf-8"))
        return _Resp()

    monkeypatch.setattr("urllib.request.urlopen", _fake_urlopen)
    enviados = cluster.dispatch(["PC07"], "Enviar Atividades", "{}")
    assert enviados == 1
    assert capturado["url"] == "http://pc01:5000/api/peer/command"
    assert capturado["body"]["maquinas"] == ["PC07"]
    assert capturado["body"]["acao"] == "Enviar Atividades"


def test_temas_da_interface(tmp_path):
    from servidor.src.views.themes import THEMES
    settings = _settings(tmp_path)
    client = create_app(settings).test_client()
    client.post("/login", data={"username": "admin", "password": "admin"})
    html = client.get("/").get_data(as_text=True)
    assert 'data-theme="streamlit_dark"' in html
    for tid in THEMES:
        assert f'value="{tid}"' in html
    claro = client.get("/?tema=streamlit").get_data(as_text=True)
    assert 'data-theme="streamlit"' in claro
    assert "#f0f2f6" in claro
    invalido = client.get("/?tema=nao_existe").get_data(as_text=True)
    assert 'data-theme="streamlit_dark"' in invalido


def test_comando_expirado_e_descartado(tmp_path):
    cluster, store = _cluster(tmp_path, "PC01", started_at=10)
    store.enqueue(["PC01"], "Desligar", now=100.0)
    assert store.command_ttl_seconds == 1800
    resp = store.record_ping({"maquina": "PC01"}, now=100.0 + 1801.0)
    assert "pending_command" not in resp
