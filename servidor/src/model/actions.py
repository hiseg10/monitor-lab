from __future__ import annotations

ACOES_GRUPOS: list[tuple[str, list[str]]] = [
    ("Avisos e aula", [
        "Enviar Alerta Visual",
        "Abrir Prova Motriz (jovensgenios)",
        "Atualizar Bandeja do Aluno",
    ]),
    ("Jogos, sites e navegador", [
        "Fechar Sites/Jogos (YouTube/Roblox/Loki/Games/Redes)",
        "Bloquear Sites/Jogos (YouTube/Roblox/Loki/Games/Redes)",
        "Desbloquear Sites/Jogos (YouTube/Roblox/Loki/Games/Redes)",
        "Bloquear Jogos (Fechar Roblox/Loki/Games)",
        "Bloquear Sites (YouTube/Instagram/TikTok/Facebook)",
        "Bloquear Anonimos (Tor)",
        "Bloquear Navegador",
    ]),
    ("Limpeza e inicializacao", [
        "Faxina (limpeza)",
        "Limpar Inicializacao do Roblox (bandeja)",
        "Limpar Inicializacao do Opera (bandeja)",
        "Limpar Inicializacao do Chrome (bandeja)",
        "Limpar Inicializacao do WPS (bandeja)",
        "Desativar Apps em Segundo Plano (WPS/Chrome/Microsoft/Opera)",
        "Limpar Inicializacao de Apps Microsoft (bandeja)",
    ]),
    ("Tela e audio", [
        "Liberar Telas (desativar bloqueio)",
        "Reativar Telas (bloqueio)",
        "Atualizar Tela de Bloqueio (sem UAC)",
        "Definir Volume em 30%",
        "Restaurar Volume (100%)",
    ]),
    ("Sistema e energia", [
        "Desativar Copilot (Windows)",
        "Atualizar Monitor (rapido, sem UAC)",
        "Reinstalar Monitor (com UAC)",
        "Forcar Logoff (Deslogar PC)",
        "Desligar PC (Shutdown)",
        "Reiniciar PC (Restart)",
    ]),
]

ACOES_CONTROLE: list[str] = [acao for _grupo, acoes in ACOES_GRUPOS for acao in acoes]

ACOES_PRESETS: list[tuple[str, list[str]]] = [
    ("Anti-jogo", [
        "Fechar Sites/Jogos (YouTube/Roblox/Loki/Games/Redes)",
        "Bloquear Sites/Jogos (YouTube/Roblox/Loki/Games/Redes)",
    ]),
    ("Aula focada", [
        "Enviar Alerta Visual",
        "Bloquear Sites/Jogos (YouTube/Roblox/Loki/Games/Redes)",
    ]),
    ("Liberar aula", [
        "Desbloquear Sites/Jogos (YouTube/Roblox/Loki/Games/Redes)",
        "Restaurar Volume (100%)",
    ]),
    ("Faxina + atualizar", [
        "Faxina (limpeza)",
        "Atualizar Monitor (rapido, sem UAC)",
    ]),
    ("Fim da aula", [
        "Desligar PC (Shutdown)",
    ]),
]
