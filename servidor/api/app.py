from __future__ import annotations

from flask import Flask

from servidor.api.auth import bp as auth_bp
from servidor.api.extension import bp as extension_bp
from servidor.api.peer import bp as peer_bp
from servidor.api.peer_files import bp as peer_files_bp
from servidor.api.routes import bp
from servidor.api.web import bp as web_bp
from servidor.core.atividades import AtividadesStore
from servidor.core.auth import UserStore
from servidor.core.cluster import Cluster
from servidor.core.config import Settings, load_settings
from servidor.core.files import SharedFiles, shared_dir
from servidor.core.security import get_session_secret
from servidor.core.state import MachineStore
from servidor.core.storage import JsonStore


def create_app(settings: Settings | None = None) -> Flask:
    settings = settings or load_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    app = Flask(__name__)
    app.config["SETTINGS"] = settings
    app.secret_key = get_session_secret(settings)
    app.extensions["users"] = UserStore(settings.data_dir / "users.json")
    store = MachineStore(JsonStore(settings.data_dir / "machines.json"),
                         settings.command_ttl_seconds)
    app.extensions["machine_store"] = store
    app.extensions["cluster"] = Cluster(settings, store)
    app.extensions["shared_files"] = SharedFiles(
        shared_dir(settings), max_bytes=settings.max_shared_mb * 1024 * 1024,
    )
    app.extensions["atividades_store"] = AtividadesStore(settings.data_dir / "atividades")
    app.register_blueprint(bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(web_bp)
    app.register_blueprint(peer_bp)
    app.register_blueprint(peer_files_bp)
    app.register_blueprint(extension_bp)
    return app
