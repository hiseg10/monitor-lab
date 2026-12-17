from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

bp = Blueprint("peer", __name__)


def _autorizado() -> bool:
    settings = current_app.config["SETTINGS"]
    if not settings.peer_token:
        return True
    enviado = (request.headers.get("X-Monitor-Peer-Token")
               or request.headers.get("X-SysAva-Peer-Token") or "")
    return enviado == settings.peer_token


@bp.get("/api/peer/state")
def peer_state():
    if not _autorizado():
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    settings = current_app.config["SETTINGS"]
    cluster = current_app.extensions["cluster"]
    store = current_app.extensions["machine_store"]
    return jsonify({
        "ok": True,
        "hostname": cluster.hostname,
        "started_at": cluster.started_at,
        "preferred": cluster.is_preferred(cluster.hostname),
        "role": cluster.role(),
        "version": settings.version,
        "machines": store.all(),
    })


@bp.post("/api/peer/command")
def peer_command():
    if not _autorizado():
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    maquinas = data.get("maquinas") or data.get("targets") or []
    if isinstance(maquinas, str):
        maquinas = [maquinas]
    acao = str(data.get("acao") or data.get("action") or "").strip()
    if not maquinas or not acao:
        return jsonify({"ok": False, "error": "Informe maquinas e acao."}), 400
    store = current_app.extensions["machine_store"]
    enviados = store.enqueue(maquinas, acao, str(data.get("msg") or ""))
    return jsonify({"ok": True, "enviados": enviados})
