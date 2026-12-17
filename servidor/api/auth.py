from __future__ import annotations

from urllib.parse import quote

from flask import Blueprint, current_app, redirect, request, session

from servidor.src.views.pages import render_login

bp = Blueprint("auth", __name__)


def _settings():
    return current_app.config["SETTINGS"]


def _next_seguro(destino: str | None) -> str:
    destino = str(destino or "/")
    if not destino.startswith("/") or destino.startswith("//"):
        return "/"
    return destino


def _com_tema(destino: str, tema: str | None) -> str:
    if not tema:
        return destino
    separador = "&" if "?" in destino else "?"
    return destino + separador + "tema=" + quote(tema)


@bp.route("/login", methods=["GET", "POST"])
def login():
    settings = _settings()
    tema = (request.values.get("tema") or settings.default_theme)
    next_url = request.args.get("next") or request.form.get("next") or "/"
    if session.get("user"):
        return redirect(_com_tema(_next_seguro(next_url), tema))

    erro = None
    if request.method == "POST":
        username = str(request.form.get("username") or "").strip()
        password = str(request.form.get("password") or "")
        registro = current_app.extensions["users"].verify(username, password)
        if registro:
            session.clear()
            session["user"] = registro["username"]
            session["role"] = registro["role"]
            return redirect(_com_tema(_next_seguro(next_url), tema))
        erro = "Usuario ou senha invalidos."
    return render_login(theme=tema, erro=erro, next_url=_next_seguro(next_url))


@bp.get("/logout")
def logout():
    tema = request.args.get("tema")
    session.clear()
    destino = "/login"
    return redirect(_com_tema(destino, tema))
