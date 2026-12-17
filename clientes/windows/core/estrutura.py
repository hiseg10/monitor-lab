from __future__ import annotations

import getpass
import json
import os
import re


def parse_aula_range(txt) -> list[int]:
    texto = str(txt or "").strip()
    if not texto:
        return []
    if re.fullmatch(r"\d+", texto):
        n = int(texto)
        return list(range(1, n + 1)) if n > 0 else []
    m = re.fullmatch(r"(\d+)\s*-\s*(\d+)", texto)
    if m:
        ini, fim = int(m.group(1)), int(m.group(2))
        if ini <= fim:
            return list(range(ini, fim + 1))
        return list(range(fim, ini + 1))
    return []


def nome_pasta_aluno(nome: str) -> str:
    partes = re.sub(r"\s+", " ", str(nome or "").strip()).split(" ")
    return " ".join(p for p in partes[:2] if p)


def pasta_segura(nome: str, padrao: str = "SemNome") -> str:
    nome = re.sub(r'[\\/:*?"<>|\r\n\t]+', "-", str(nome or ""))
    nome = re.sub(r"\s+", " ", nome).strip(" .")
    nome = nome.replace(" ", "_")
    return nome or padrao


def base_padrao() -> str:
    return os.path.join(os.path.expanduser("~"), "Documents", "SysAva")


def criar_estrutura(msg: str) -> tuple[str, int]:
    cfg = None
    texto = (msg or "").strip()
    if texto.startswith("{"):
        try:
            cfg = json.loads(texto)
        except Exception:
            cfg = None
    if not isinstance(cfg, dict):
        partes = texto.split("|")
        cfg = {
            "turma": partes[1] if len(partes) >= 2 else "",
            "disciplina": partes[2] if len(partes) >= 3 else "",
            "aluno": partes[3] if len(partes) >= 4 else "",
            "aulas": partes[4] if len(partes) >= 5 else "",
        }
    base = (cfg.get("base") or "").strip() or base_padrao()
    base = os.path.expandvars(os.path.expanduser(base))
    turma = pasta_segura(cfg.get("turma"), "Turma")
    disciplina = pasta_segura(cfg.get("disciplina"), "Disciplina")
    aluno = pasta_segura(nome_pasta_aluno(cfg.get("aluno") or getpass.getuser()), "Aluno")
    destino = os.path.join(base, turma, disciplina, aluno)
    os.makedirs(destino, exist_ok=True)
    criadas = 0
    for n in parse_aula_range(cfg.get("aulas")):
        os.makedirs(os.path.join(destino, f"Aula_{n:02d}"), exist_ok=True)
        criadas += 1
    return destino, criadas
