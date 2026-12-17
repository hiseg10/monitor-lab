from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    id: str
    nome: str
    bg: str
    surface: str
    surface_alt: str
    text: str
    muted: str
    border: str
    primary: str
    primary_text: str
    header_bg: str
    header_text: str
    font: str = "Source Sans Pro, -apple-system, Segoe UI, Roboto, Arial, sans-serif"


THEMES: dict[str, Theme] = {
    "streamlit": Theme(
        id="streamlit", nome="Streamlit (padrao)",
        bg="#ffffff", surface="#f0f2f6", surface_alt="#ffffff",
        text="#31333f", muted="#808495", border="#d5dae5",
        primary="#ff4b4b", primary_text="#ffffff",
        header_bg="#ffffff", header_text="#31333f",
    ),
    "streamlit_dark": Theme(
        id="streamlit_dark", nome="Streamlit escuro",
        bg="#0e1117", surface="#262730", surface_alt="#1b1f27",
        text="#fafafa", muted="#a3a8b8", border="#3d4048",
        primary="#ff4b4b", primary_text="#ffffff",
        header_bg="#0e1117", header_text="#fafafa",
    ),
    "claro": Theme(
        id="claro", nome="Claro azul",
        bg="#f4f7fb", surface="#ffffff", surface_alt="#eef4ff",
        text="#1e293b", muted="#64748b", border="#dbe4f0",
        primary="#2563eb", primary_text="#ffffff",
        header_bg="#1d4ed8", header_text="#ffffff",
    ),
    "escuro": Theme(
        id="escuro", nome="Escuro",
        bg="#111827", surface="#1f2937", surface_alt="#18212f",
        text="#f3f4f6", muted="#9ca3af", border="#374151",
        primary="#22c55e", primary_text="#052e16",
        header_bg="#111827", header_text="#f9fafb",
    ),
}

DEFAULT_THEME = "streamlit_dark"


def get_theme(theme_id: str | None) -> Theme:
    return THEMES.get(theme_id or "") or THEMES[DEFAULT_THEME]


def theme_options_html(current: str) -> str:
    opcoes = []
    for tid, tema in THEMES.items():
        sel = " selected" if tid == current else ""
        opcoes.append(f'<option value="{tid}"{sel}>{tema.nome}</option>')
    return "".join(opcoes)
