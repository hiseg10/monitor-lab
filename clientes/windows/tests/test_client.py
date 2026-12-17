from __future__ import annotations

import json

from clientes.windows.api.client import MonitorClient
from clientes.windows.core.config import ClientConfig, load_config
from clientes.windows.src.model.snapshot import build_snapshot


def test_load_config_env(monkeypatch):
    monkeypatch.setenv("MONITOR_SERVER_URL", "http://192.168.11.91:5000/")
    monkeypatch.setenv("MONITOR_HOSTNAME", "PC-TESTE")
    monkeypatch.setenv("MONITOR_INTERVAL", "5")
    cfg = load_config()
    assert cfg.server_url == "http://192.168.11.91:5000"
    assert cfg.hostname == "PC-TESTE"
    assert cfg.interval == 5.0


def test_snapshot_payload(monkeypatch):
    monkeypatch.setattr("clientes.windows.src.model.snapshot.getpass.getuser", lambda: "ALUNO")
    monkeypatch.setattr("clientes.windows.src.model.snapshot._ip_local", lambda: "192.168.10.5")
    cfg = ClientConfig(server_url="http://x:5000", hostname="PC01", interval=1, agent_build=2)
    payload = build_snapshot(cfg).to_payload()
    assert payload == {
        "maquina": "PC01", "user": "ALUNO", "ip": "192.168.10.5", "agent_build": 2,
    }


def test_ping_posta_json(monkeypatch):
    capturado = {}

    class _Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps({"status": "ok"}).encode("utf-8")

    def _fake_urlopen(req, timeout=None):
        capturado["url"] = req.full_url
        capturado["body"] = json.loads(req.data.decode("utf-8"))
        capturado["timeout"] = timeout
        return _Resp()

    monkeypatch.setattr("urllib.request.urlopen", _fake_urlopen)
    resp = MonitorClient("http://host:5000/", timeout=3).ping({"maquina": "PC01"})
    assert resp == {"status": "ok"}
    assert capturado["url"] == "http://host:5000/ping"
    assert capturado["body"] == {"maquina": "PC01"}
    assert capturado["timeout"] == 3
