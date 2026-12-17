from __future__ import annotations

from html import escape

from servidor.src.views.themes import DEFAULT_THEME, get_theme, theme_options_html

NAV_ITENS = [
    ("monitor", "Monitoramento", "/"),
    ("controle", "Controle", "/controle"),
    ("ferramentas", "Ferramentas", "/ferramentas"),
]


def render_page(titulo: str, conteudo: str, info: dict | None = None,
                active: str = "monitor", theme: str = DEFAULT_THEME,
                extra_script: str = "", show_nav: bool = True) -> str:
    info = info or {}
    t = get_theme(theme)
    host = escape(str(info.get("hostname") or "-"))
    papel = escape(str(info.get("role") or "-"))
    versao = escape(str(info.get("version") or "-"))
    peers = escape(str(info.get("peers", 0)))
    usuario = str(info.get("usuario") or "")
    usuario_html = ""
    if usuario:
        usuario_html = (
            f'<div class="usuario">Usuario: <b>{escape(usuario)}</b> '
            f'<a class="btn sec" href="/logout?tema={t.id}">Sair</a></div>'
        )
    opcoes = theme_options_html(t.id)
    nav = []
    if show_nav:
        for chave, nome, href in NAV_ITENS:
            classe = "nav-item active" if chave == active else "nav-item"
            sep = "&" if "?" in href else "?"
            nav.append(f'<a class="{classe}" href="{href}{sep}tema={t.id}">{nome}</a>')
    nav_html = f"<nav>{''.join(nav)}</nav>" if nav else ""

    return f"""<!doctype html>
<html lang="pt-br" data-theme="{t.id}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(titulo)} - Monitor de Laboratorio</title>
<style>
:root {{
  --bg: {t.bg}; --surface: {t.surface}; --surface-alt: {t.surface_alt};
  --text: {t.text}; --muted: {t.muted}; --border: {t.border};
  --primary: {t.primary}; --primary-text: {t.primary_text};
  --header-bg: {t.header_bg}; --header-text: {t.header_text};
  --font: {t.font};
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; padding: 24px; background: var(--bg); color: var(--text); font-family: var(--font); font-size: 16px; }}
header.top {{ display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between;
  padding: 14px 18px; border-radius: 12px; background: var(--header-bg); color: var(--header-text);
  border: 1px solid var(--border); margin-bottom: 14px; }}
header.top h1 {{ margin: 0; font-size: 1.5rem; }}
nav {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 18px; }}
.nav-item {{ padding: 8px 14px; border-radius: 8px; text-decoration: none; color: var(--text);
  border: 1px solid var(--border); background: var(--surface); font-weight: 600; }}
.nav-item.active {{ background: var(--primary); color: var(--primary-text); border-color: var(--primary); }}
.theme-box {{ display: flex; gap: 8px; align-items: center; color: var(--muted); }}
select, input[type=text], input[type=password], textarea {{
  padding: 8px 10px; border-radius: 8px; border: 1px solid var(--border);
  background: var(--surface-alt); color: var(--text); font-family: var(--font); }}
select[multiple] {{ min-height: 190px; width: 100%; }}
button, .btn {{ padding: 8px 14px; border-radius: 8px; border: 1px solid var(--primary);
  background: var(--primary); color: var(--primary-text); font-weight: 700; cursor: pointer;
  font-family: var(--font); text-decoration: none; display: inline-block; }}
button.sec, .btn.sec {{ background: var(--surface); color: var(--text); border-color: var(--border); }}
button.danger {{ background: #b91c1c; border-color: #b91c1c; color: #fff; }}
.cards {{ display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 18px; }}
.card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 12px 16px; min-width: 140px; }}
.card .label {{ color: var(--muted); font-size: .85rem; }}
.card .value {{ font-size: 1.3rem; font-weight: 700; margin-top: 4px; }}
.panel {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 16px; margin-bottom: 18px; overflow-x: auto; }}
.panel h2 {{ margin-top: 0; font-size: 1.2rem; }}
table {{ width: 100%; border-collapse: collapse; }}
th, td {{ text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--border); }}
th {{ background: var(--surface-alt); font-weight: 600; text-transform: uppercase; font-size: .78rem; letter-spacing: .04em; }}
tbody tr:hover {{ background: var(--surface-alt); }}
.role {{ display: inline-block; padding: 2px 10px; border-radius: 999px; background: var(--primary);
  color: var(--primary-text); font-size: .8rem; font-weight: 700; }}
.online {{ color: #22c55e; font-weight: 700; }}
.offline {{ color: #ef4444; font-weight: 700; }}
.msg {{ padding: 10px 14px; border-radius: 8px; margin-bottom: 14px; border: 1px solid var(--border); background: var(--surface); }}
.msg.ok {{ border-color: #22c55e; color: #22c55e; }}
.msg.erro {{ border-color: #ef4444; color: #ef4444; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; }}
label.check {{ display: block; padding: 4px 0; }}
.grupo-acoes {{ margin-bottom: 10px; }}
.grupo-acoes h3 {{ margin: 10px 0 4px; font-size: .95rem; }}
.acoes-lista {{ max-height: 260px; overflow-y: auto; border: 1px solid var(--border); border-radius: 8px; padding: 10px; background: var(--surface-alt); }}
.form-row {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: flex-end; margin-bottom: 10px; }}
.form-row label {{ display: flex; flex-direction: column; gap: 4px; font-size: .9rem; color: var(--muted); }}
.muted {{ color: var(--muted); font-size: .88rem; }}
code {{ background: var(--surface-alt); padding: 1px 5px; border-radius: 4px; }}
.usuario {{ display: flex; gap: 8px; align-items: center; margin-top: 6px; font-size: .9rem; }}
.login-box {{ max-width: 420px; margin: 60px auto; background: var(--surface); border: 1px solid var(--border);
  border-radius: 14px; padding: 26px; }}
.login-box h2 {{ margin-top: 0; }}
.login-box form {{ display: flex; flex-direction: column; gap: 12px; }}
.login-box label {{ display: flex; flex-direction: column; gap: 5px; color: var(--muted); font-size: .9rem; }}
.login-box input {{ padding: 10px; }}
</style>
</head>
<body>
<header class="top">
  <div>
    <h1>Monitor de Laboratorio</h1>
    <div>Servidor: <b>{host}</b> | Papel: <span class="role">{papel}</span> | Versao: {versao} | Peers: {peers}</div>
    {usuario_html}
  </div>
  <form class="theme-box" method="get">
    <label for="tema">Tema</label>
    <select id="tema" name="tema" onchange="this.form.submit()">{opcoes}</select>
    <noscript><button type="submit">Aplicar</button></noscript>
  </form>
</header>
{nav_html}
{conteudo}
{extra_script}
</body>
</html>"""
