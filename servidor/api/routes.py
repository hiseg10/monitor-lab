from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

bp = Blueprint("main", __name__)


def _settings():
    return current_app.config["SETTINGS"]


@bp.get("/health")
def health():
    settings = _settings()
    cluster = current_app.extensions["cluster"]
    info = cluster.server_info()
    return jsonify({
        "app": "monitor-lab",
        "status": "online",
        "hostname": info["hostname"],
        "version": settings.version,
        "preferred": info["preferred"],
        "role": info["role"],
        "started_at": info["started_at"],
        "peers": info["peers"],
        "machines_connected": len(cluster.merged_machines()),
    })


@bp.get("/api/status")
def api_status():
    cluster = current_app.extensions["cluster"]
    return jsonify(cluster.merged_machines())


@bp.post("/ping")
def ping():
    dados = request.get_json(silent=True) or {}
    nome = str(dados.get("maquina") or "").strip()
    if not nome:
        return jsonify({"status": "error", "message": "maquina obrigatoria"}), 400
    store = current_app.extensions["machine_store"]
    resposta = {"status": "ok"}
    resposta.update(store.record_ping({**dados, "maquina": nome}))
    return jsonify(resposta)
