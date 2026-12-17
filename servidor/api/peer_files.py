from __future__ import annotations

from flask import Blueprint, Response, current_app, jsonify, request

from servidor.api.peer import _autorizado
from servidor.core.files import SharedFileTooLarge

bp = Blueprint("peer_files", __name__)


def _shared():
    return current_app.extensions["shared_files"]


@bp.get("/api/peer/files")
def list_files():
    if not _autorizado():
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    return jsonify({"ok": True, "files": _shared().list_files()})


@bp.get("/api/peer/files/<path:caminho>")
def download_file(caminho):
    if not _autorizado():
        return jsonify({"ok": False, "error": "unauthorized"}), 401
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


@bp.put("/api/peer/files/<path:caminho>")
def upload_file(caminho):
    if not _autorizado():
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    dados = request.get_data(cache=False)
    mtime = None
    bruto_mtime = request.headers.get("X-File-Mtime")
    if bruto_mtime:
        try:
            mtime = float(bruto_mtime)
        except ValueError:
            mtime = None
    try:
        meta = _shared().save(caminho, dados, mtime=mtime)
    except SharedFileTooLarge as exc:
        return jsonify({"ok": False, "error": str(exc)}), 413
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    return jsonify({"ok": True, "file": meta})
