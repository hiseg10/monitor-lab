from __future__ import annotations

import json
from pathlib import Path

from flask import Blueprint, Response, current_app, jsonify, request

from servidor.core.files import SharedFileTooLarge
from servidor.core.security import get_api_token

bp = Blueprint("extension", __name__, url_prefix="/api/extension")


@bp.before_request
def _auth():
    settings = current_app.config["SETTINGS"]
    esperado = get_api_token(settings)
    enviado = (request.headers.get("X-Monitor-Token")
               or request.headers.get("X-SysAva-Token") or "")
    if not enviado or enviado != esperado:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    return None


def _peers_lista(cluster) -> list[dict]:
    return [{
        "url": peer.url,
        "hostname": peer.hostname,
        "version": peer.version,
        "preferred": peer.preferred,
        "last_seen": peer.last_seen,
        "machines": len(peer.machines),
    } for peer in cluster.peers_snapshot().values()]


@bp.get("/status")
def extension_status():
    cluster = current_app.extensions["cluster"]
    if current_app.config["SETTINGS"].peers:
        cluster.refresh_peers(timeout=1.0)
    return jsonify({
        "ok": True,
        "server": cluster.server_info(),
        "machines": cluster.merged_machines(),
        "peers": _peers_lista(cluster),
        "capabilities": ["status", "command", "support", "updates", "files"],
    })


@bp.post("/command")
def extension_command():
    data = request.get_json(silent=True) or {}
    acao = str(data.get("acao") or data.get("action") or "").strip()
    msg = str(data.get("msg") or "")
    cluster = current_app.extensions["cluster"]
    maquinas = data.get("maquinas") or data.get("targets") or []
    if isinstance(maquinas, str):
        maquinas = [maquinas]
    if data.get("todas") or maquinas in ("*", "todas", ["*"]):
        maquinas = list(cluster.online_machines().keys())
    if not maquinas or not acao:
        return jsonify({"ok": False, "error": "Informe maquinas e acao."}), 400
    enviados = cluster.dispatch(maquinas, acao, msg)
    return jsonify({"ok": True, "acao": acao, "enviados": enviados})


@bp.get("/support")
def extension_support():
    settings = current_app.config["SETTINGS"]
    cluster = current_app.extensions["cluster"]
    return jsonify({
        "ok": True,
        "server": cluster.server_info(),
        "machines_online": len(cluster.online_machines()),
        "data_dir": str(settings.data_dir),
        "api_token_file": str(Path(settings.data_dir) / "api_token.txt"),
        "peers": _peers_lista(cluster),
        "endpoints": {
            "status": "/api/extension/status",
            "command": "/api/extension/command",
            "support": "/api/extension/support",
            "updates": "/api/extension/updates",
        },
    })


def _shared():
    return current_app.extensions["shared_files"]


@bp.get("/files")
def extension_files():
    return jsonify({"ok": True, "files": _shared().list_files()})


@bp.get("/files/<path:caminho>")
def extension_download(caminho):
    try:
        dados = _shared().read(caminho)
        meta = _shared().metadata(caminho)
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


@bp.put("/files/<path:caminho>")
def extension_upload(caminho):
    dados = request.get_data(cache=False)
    mtime = None
    bruto = request.headers.get("X-File-Mtime")
    if bruto:
        try:
            mtime = float(bruto)
        except ValueError:
            mtime = None
    try:
        meta = _shared().save(caminho, dados, mtime=mtime)
    except SharedFileTooLarge as exc:
        return jsonify({"ok": False, "error": str(exc)}), 413
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    return jsonify({"ok": True, "file": meta})


@bp.get("/updates")
def extension_updates():
    settings = current_app.config["SETTINGS"]
    arquivo = Path(settings.data_dir) / "updates.json"
    manifesto = {"channel": "stable", "files": []}
    if arquivo.is_file():
        try:
            dados = json.loads(arquivo.read_text(encoding="utf-8"))
            if isinstance(dados, dict):
                manifesto.update(dados)
        except Exception:
            pass
    return jsonify({
        "ok": True,
        "server_version": settings.version,
        **manifesto,
    })
