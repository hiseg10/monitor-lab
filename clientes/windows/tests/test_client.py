from __future__ import annotations

import json
import os
import time

from clientes.windows.api.client import MonitorClient
from clientes.windows.core import atividades, commands, discovery, estrutura, faxina, sites_jogos
from clientes.windows.core.config import ClientConfig, load_config
from clientes.windows.core.context import CommandContext
from clientes.windows.core.runtime import AgentRuntime
from clientes.windows.src.model.snapshot import build_snapshot


def test_load_config_env(monkeypatch, tmp_path):
    monkeypatch.setenv("MONITOR_CLIENT_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("MONITOR_SERVER_URL", "http://192.168.11.91:5000/")
    monkeypatch.setenv("MONITOR_HOSTNAME", "PC-TESTE")
    monkeypatch.setenv("MONITOR_INTERVAL", "5")
    cfg = load_config()
    assert cfg.server_url == "http://192.168.11.91:5000"
    assert cfg.hostname == "PC-TESTE"
    assert cfg.interval == 5.0
    assert cfg.resolved_data_dir() == tmp_path


def test_load_config_arquivo(monkeypatch, tmp_path):
    monkeypatch.setenv("MONITOR_CLIENT_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("MONITOR_SERVER_URL", raising=False)
    monkeypatch.delenv("MONITOR_HOSTNAME", raising=False)
    monkeypatch.delenv("MONITOR_INTERVAL", raising=False)
    (tmp_path / "config.json").write_text(json.dumps({
        "server_url": "http://192.168.11.85:5000",
        "interval": 7,
        "discovery_port": 5002,
    }), encoding="utf-8")
    cfg = load_config()
    assert cfg.server_url == "http://192.168.11.85:5000"
    assert cfg.interval == 7.0
    assert cfg.discovery_port == 5002


def test_snapshot_payload(monkeypatch):
    monkeypatch.setattr("clientes.windows.src.model.snapshot.getpass.getuser", lambda: "ALUNO")
    monkeypatch.setattr("clientes.windows.src.model.snapshot._ip_local", lambda: "192.168.10.5")
    monkeypatch.setattr("clientes.windows.src.model.snapshot._janela_ativa",
                        lambda: ("YouTube - Google Chrome", "chrome.exe"))
    cfg = ClientConfig(server_url="http://x:5000", hostname="PC01", interval=1, agent_build=2)
    snap = build_snapshot(cfg)
    assert snap.to_payload() == {
        "maquina": "PC01", "user": "ALUNO", "ip": "192.168.10.5", "agent_build": 2,
        "activity": "YouTube - Google Chrome", "category": "Distracao",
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


def test_discovery_parse_e_escolha():
    a1 = discovery.parse_reply("MONITOR_SERVER 192.168.11.91:5000 LenovoI5 assistant 0")
    a2 = discovery.parse_reply("MONITOR_SERVER 192.168.11.85:5000 PC01LAB02 primary 1")
    assert a1.url == "http://192.168.11.91:5000"
    assert a1.role == "assistant"
    assert a1.preferred is False
    assert a2.preferred is True
    assert discovery.choose_server([a1, a2]) is a2
    assert discovery.parse_reply("lixo") is None


def test_commands(monkeypatch):
    alertas = []
    monkeypatch.setattr(commands, "_alerta", lambda msg: alertas.append(msg))
    assert commands.execute_command("Enviar Alerta Visual", "Foco").startswith("ok")
    assert alertas == ["Foco"]

    chamadas = []
    monkeypatch.setattr(commands, "_executar", lambda args: chamadas.append(args))
    assert commands.execute_command("Desligar PC (Shutdown)").startswith("ok")
    assert commands.execute_command("Reiniciar PC (Restart)").startswith("ok")
    assert commands.execute_command("Forcar Logoff (Deslogar PC)").startswith("ok")
    assert chamadas == [
        ["shutdown", "/s", "/f", "/t", "0"],
        ["shutdown", "/r", "/f", "/t", "0"],
        ["shutdown", "/l", "/f"],
    ]
    assert commands.execute_command("Comando Desconhecido").startswith("ignorado")


def test_estrutura_cria_pastas(tmp_path):
    assert estrutura.parse_aula_range("3") == [1, 2, 3]
    assert estrutura.parse_aula_range("5-7") == [5, 6, 7]
    assert estrutura.parse_aula_range("") == []
    assert estrutura.parse_aula_range("abc") == []
    msg = json.dumps({
        "base": str(tmp_path), "turma": "Turma 1", "disciplina": "WEB/FRONT:END?",
        "aluno": "Pedro Henrique Pereira Garcias", "aulas": "1-2",
    })
    destino, criadas = estrutura.criar_estrutura(msg)
    assert criadas == 2
    assert os.path.basename(destino) == "Pedro_Henrique"
    assert os.path.basename(os.path.dirname(destino)) == "WEB-FRONT-END-"
    assert os.path.isdir(os.path.join(destino, "Aula_02"))
    assert commands.execute_command("Estruturar Pastas", msg).startswith("ok")


def test_faxina_apaga_antigos(tmp_path):
    pasta = tmp_path / "temp"
    (pasta / "sub").mkdir(parents=True)
    (pasta / "a.txt").write_text("a" * 1000, encoding="utf-8")
    (pasta / "novo.txt").write_text("n", encoding="utf-8")
    velho = time.time() - 3 * 86400
    os.utime(pasta / "a.txt", (velho, velho))
    livre, itens = faxina.apagar_conteudo(str(pasta), 1)
    assert itens == 1
    assert livre >= 1000
    assert (pasta / "novo.txt").exists()
    assert not (pasta / "a.txt").exists()


def test_sites_jogos_bloqueio_persistente(tmp_path, monkeypatch):
    monkeypatch.setattr(sites_jogos, "fechar_sites_jogos", lambda: (2, 3))
    mortos, fechadas = sites_jogos.bloquear_sites_jogos(tmp_path)
    assert (mortos, fechadas) == (2, 3)
    assert sites_jogos.bloqueio_ativo(tmp_path) is True
    assert sites_jogos.aplicar_watchdog(tmp_path) == (2, 3)
    sites_jogos.desbloquear_sites_jogos(tmp_path)
    assert sites_jogos.bloqueio_ativo(tmp_path) is False
    assert sites_jogos.aplicar_watchdog(tmp_path) == (0, 0)


def test_atividades_zip_e_upload(tmp_path, monkeypatch):
    base = tmp_path / "Documents" / "SysAva"
    (base / "Turma" / "Aula_01").mkdir(parents=True)
    (base / "Turma" / "Aula_01" / "x.txt").write_text("oi", encoding="utf-8")
    caminho = atividades.zipar_atividades(str(base), str(tmp_path))
    assert os.path.isfile(caminho) and caminho.endswith(".zip")

    capturado = {}

    class _Resp:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b'{"ok": true}'

    def _fake_urlopen(req, timeout=None):
        capturado["url"] = req.full_url
        capturado["data"] = req.data
        return _Resp()

    monkeypatch.setattr(atividades, "escolher_base", lambda b=None: (str(base), [str(base)]))
    monkeypatch.setattr("urllib.request.urlopen", _fake_urlopen)
    res = atividades.enviar_atividades("http://srv:5000", "")
    assert res.startswith("ok:")
    assert capturado["url"] == "http://srv:5000/upload/atividades"
    assert b"Content-Disposition: form-data; name=\"maquina\"" in capturado["data"]


def test_runtime_executa_comando_e_reporta(monkeypatch, tmp_path):
    monkeypatch.setattr("clientes.windows.src.model.snapshot.getpass.getuser", lambda: "ALUNO")
    monkeypatch.setattr("clientes.windows.src.model.snapshot._ip_local", lambda: "10.0.0.5")
    monkeypatch.setattr("clientes.windows.src.model.snapshot._janela_ativa", lambda: ("Aula", "chrome.exe"))

    class _FakeClient:
        def __init__(self, url):
            self.url = url
            self.enviou = False

        def ping(self, payload):
            self.payload = payload
            if not self.enviou:
                self.enviou = True
                return {"status": "ok", "pending_command": "Enviar Alerta Visual",
                        "command_msg": "Oi"}
            return {"status": "ok"}

    cliente = _FakeClient("http://srv:5000")
    cfg = ClientConfig(server_url="http://srv:5000", hostname="PC01",
                       interval=1, data_dir=tmp_path)
    execucoes = []
    runtime = AgentRuntime(
        cfg, client_factory=lambda url: cliente,
        executor=lambda cmd, msg, ctx: (execucoes.append((cmd, msg, ctx.server_url)) or "ok: feito"),
    )
    runtime.tick()
    assert execucoes == [("Enviar Alerta Visual", "Oi", "http://srv:5000")]
    assert runtime.last_cmd == "Enviar Alerta Visual"
    assert runtime.last_result == "ok: feito"
    runtime.tick()
    assert cliente.payload["last_cmd"] == "Enviar Alerta Visual"
    assert cliente.payload["last_result"] == "ok: feito"
    assert cliente.payload["agent_version"] == cfg.agent_version


def test_runtime_usa_descoberta(monkeypatch, tmp_path):
    monkeypatch.setattr("clientes.windows.src.model.snapshot.getpass.getuser", lambda: "ALUNO")
    monkeypatch.setattr("clientes.windows.src.model.snapshot._ip_local", lambda: "10.0.0.5")
    monkeypatch.setattr("clientes.windows.src.model.snapshot._janela_ativa", lambda: ("Aula", "chrome.exe"))
    usados = []

    class _FakeClient:
        def __init__(self, url):
            usados.append(url)

        def ping(self, payload):
            return {"status": "ok"}

    cfg = ClientConfig(server_url="", hostname="PC01", interval=1, data_dir=tmp_path)
    runtime = AgentRuntime(
        cfg, client_factory=lambda url: _FakeClient(url),
        discover=lambda port=5001: "http://192.168.11.85:5000",
    )
    runtime.tick()
    assert usados == ["http://192.168.11.85:5000"]
    assert (tmp_path / "server_url.txt").read_text(encoding="utf-8") == "http://192.168.11.85:5000"


def test_commands_novos(monkeypatch, tmp_path):
    chamadas = {}
    monkeypatch.setattr(commands.sites_jogos, "bloquear_sites_jogos",
                        lambda d: (chamadas.setdefault("bloq", d) and None) or (1, 2))
    monkeypatch.setattr(commands.sites_jogos, "desbloquear_sites_jogos",
                        lambda d: chamadas.setdefault("des", d))
    ctx = CommandContext(server_url="http://srv", data_dir=tmp_path, hostname="PC01")
    assert commands.execute_command("Bloquear Sites/Jogos (YouTube/Roblox/Loki/Games/Redes)",
                                    "", ctx).startswith("ok")
    assert chamadas["bloq"] == tmp_path
    assert commands.execute_command("Desbloquear Sites/Jogos (YouTube/Roblox/Loki/Games/Redes)",
                                    "", ctx).startswith("ok")
    assert chamadas["des"] == tmp_path
    monkeypatch.setattr(commands, "definir_volume", lambda pct: pct == 30)
    assert commands.execute_command("Definir Volume em 30%", "", ctx) == "ok: volume 30%"
