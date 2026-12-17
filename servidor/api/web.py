from __future__ import annotations

import json
from urllib.parse import quote, urlencode

from flask import (Blueprint, Response, current_app, jsonify, redirect, request,
                   send_file, session)

from servidor.core.files import SharedFileTooLarge
from servidor.src.views.pages import render_controle, render_dashboard, render_ferramentas

bp = Blueprint("web", __name__)

ENDPOINTS_LIVRES = {"web.upload_atividades"}


@bp.before_request
def _exigir_login():
    if request.endpoint in ENDPOINTS_LIVRES or request.endpoint is None:
        return None
    if not session.get("user"):
        if request.method == "GET":
            destino = request.full_path.rstrip("?") or "/"
            return redirect("/login?next=" + quote(destino, safe="/?&="))
        return redirect("/login")
    return None


def _cluster():
    return current_app.extensions["cluster"]


def _info():
    cluster = _cluster()
    info = cluster.server_info()
    info["online_names"] = set(cluster.online_machines().keys())
    info["usuario"] = session.get("user", "")
    return info


def _settings():
    return current_app.config["SETTINGS"]


def _tema(nome: str | None = None) -> str:
    return (nome or request.args.get("tema") or request.form.get("tema")
            or _settings().default_theme)


def _redirect(path: str, tema: str, ok: str | None = None, erro: str | None = None):
    params = {"tema": tema}
    if ok:
        params["ok"] = ok
    if erro:
        params["erro"] = erro
    return redirect(path + "?" + urlencode(params))


def _dedup(itens: list[str]) -> list[str]:
    vistos: set[str] = set()
    saida: list[str] = []
    for item in itens:
        item = str(item or "").strip()
        if item and item not in vistos:
            vistos.add(item)
            saida.append(item)
    return saida


@bp.get("/")
def monitoramento():
    cluster = _cluster()
    return render_dashboard(cluster.merged_machines(), _info(), theme=_tema())


@bp.get("/controle")
def controle():
    cluster = _cluster()
    info = _info()
    return render_controle(
        cluster.merged_machines(), info, theme=_tema(),
        online_names=info["online_names"],
        mensagem=request.args.get("ok"), erro=request.args.get("erro"),
    )


@bp.post("/controle/enviar")
def controle_enviar():
    tema = _tema()
    cluster = _cluster()
    if request.form.get("todas"):
        maquinas = list(cluster.online_machines().keys())
    else:
        maquinas = _dedup(request.form.getlist("maquina"))
    acoes = _dedup(request.form.getlist("acao"))
    personalizado = str(request.form.get("comando") or "").strip()
    if personalizado and personalizado not in acoes:
        acoes.append(personalizado)
    msg = str(request.form.get("msg") or "")
    if not maquinas:
        return _redirect("/controle", tema, erro="Selecione ao menos uma maquina.")
    if not acoes:
        return _redirect("/controle", tema, erro="Selecione ou digite ao menos uma acao.")
    for acao in acoes:
        cluster.dispatch(maquinas, acao, msg if "Alerta" in acao else "")
    return _redirect(
        "/controle", tema,
        ok=f"{len(acoes)} acao(oes) enviada(s) para {len(maquinas)} maquina(s).",
    )


@bp.get("/ferramentas")
def ferramentas():
    cluster = _cluster()
    info = _info()
    return render_ferramentas(
        cluster.merged_machines(), info, theme=_tema(),
        online_names=info["online_names"],
        atividades=current_app.extensions["atividades_store"].list_files(),
        arquivos=current_app.extensions["shared_files"].list_files(),
        mensagem=request.args.get("ok"), erro=request.args.get("erro"),
    )


@bp.post("/ferramentas/backup")
def ferramentas_backup():
    tema = _tema()
    cluster = _cluster()
    if request.form.get("todas"):
        maquinas = list(cluster.online_machines().keys())
    else:
        maquinas = _dedup(request.form.getlist("maquina"))
    if not maquinas:
        return _redirect("/ferramentas", tema, erro="Selecione ao menos uma maquina online.")
    base = str(request.form.get("base") or "").strip() or r"%USERPROFILE%\Documents\SysAva"
    msg = json.dumps({"base": base}, ensure_ascii=False)
    enviados = cluster.dispatch(maquinas, "Enviar Atividades", msg)
    return _redirect("/ferramentas", tema,
                     ok=f"Backup solicitado para {enviados} maquina(s).")


@bp.post("/ferramentas/arquivos")
def ferramentas_upload():
    tema = _tema()
    arquivo = request.files.get("arquivo")
    if arquivo is None or not arquivo.filename:
        return _redirect("/ferramentas", tema, erro="Escolha um arquivo para enviar.")
    caminho = str(request.form.get("caminho") or "").strip() or arquivo.filename
    try:
        meta = current_app.extensions["shared_files"].save(caminho, arquivo.read())
    except SharedFileTooLarge as exc:
        return _redirect("/ferramentas", tema, erro=str(exc))
    except ValueError as exc:
        return _redirect("/ferramentas", tema, erro=str(exc))
    return _redirect("/ferramentas", tema, ok=f"Arquivo enviado: {meta['path']}.")


@bp.get("/ferramentas/arquivos/<path:caminho>")
def ferramentas_download(caminho):
    shared = current_app.extensions["shared_files"]
    try:
        dados = shared.read(caminho)
        meta = shared.metadata(caminho)
    except FileNotFoundError:
        return jsonify({"ok": False, "error": "arquivo nao encontrado"}), 404
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    return Response(
        dados,
        mimetype="application/octet-stream",
        headers={
            "Content-Disposition": f"attachment; filename=\"{meta['path'].split('/')[-1]}\"",
            "X-File-Sha256": meta["sha256"],
            "X-File-Mtime": str(meta["mtime"]),
        },
    )


@bp.get("/ferramentas/atividades/<name>")
def ferramentas_atividade_download(name):
    try:
        caminho = current_app.extensions["atividades_store"].path(name)
    except (ValueError, FileNotFoundError):
        return jsonify({"ok": False, "error": "arquivo nao encontrado"}), 404
    return send_file(caminho, as_attachment=True, download_name=caminho.name)


@bp.post("/upload/atividades")
def upload_atividades():
    maquina = str(request.form.get("maquina") or "").strip()
    arquivo = request.files.get("file")
    if not maquina or arquivo is None:
        return jsonify({"ok": False, "error": "Informe maquina e file"}), 400
    meta = current_app.extensions["atividades_store"].save_upload(maquina, arquivo)
    return jsonify({"ok": True, "maquina": maquina, "bytes": meta["size"],
                    "arquivo": meta["arquivo"]})
