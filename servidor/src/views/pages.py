from __future__ import annotations

from html import escape
from urllib.parse import quote

from servidor.src.model.actions import ACOES_GRUPOS, ACOES_PRESETS
from servidor.src.views.layout import render_page
from servidor.src.views.themes import DEFAULT_THEME


def _fmt_bytes(size: int | float) -> str:
    size = float(size or 0)
    for unidade in ("B", "KB", "MB", "GB"):
        if size < 1024 or unidade == "GB":
            return f"{size:.1f} {unidade}" if unidade != "B" else f"{int(size)} B"
        size /= 1024
    return f"{size:.1f} GB"


def _msg_html(mensagem: str | None, erro: str | None) -> str:
    partes = []
    if mensagem:
        partes.append(f'<div class="msg ok">{escape(mensagem)}</div>')
    if erro:
        partes.append(f'<div class="msg erro">{escape(erro)}</div>')
    return "".join(partes)


def render_login(theme: str = DEFAULT_THEME, erro: str | None = None,
                 next_url: str = "/") -> str:
    conteudo = f"""
<section class="login-box">
  <h2>Entrar no Monitor de Laboratorio</h2>
  {_msg_html(None, erro)}
  <form method="post" action="/login">
    <input type="hidden" name="tema" value="{escape(theme)}">
    <input type="hidden" name="next" value="{escape(next_url)}">
    <label>Usuario
      <input type="text" name="username" required autofocus autocomplete="username">
    </label>
    <label>Senha
      <input type="password" name="password" required autocomplete="current-password">
    </label>
    <button type="submit">Entrar</button>
  </form>
  <p class="muted" style="margin-top:14px">Primeiro acesso: administrador padrao definido por
  <code>MONITOR_ADMIN_USER</code> / <code>MONITOR_ADMIN_PASSWORD</code> (padrao <code>admin</code> / <code>admin</code>).</p>
</section>
"""
    return render_page("Login", conteudo, {"hostname": "-", "role": "-", "version": "-", "peers": 0},
                       active="", theme=theme, show_nav=False)


def render_dashboard(machines: dict, info: dict | None = None,
                     theme: str = DEFAULT_THEME) -> str:
    info = info or {}
    online_names = info.get("online_names")
    if online_names is None:
        online_names = set(machines.keys())
    linhas = []
    for chave, item in sorted((machines or {}).items()):
        item = item if isinstance(item, dict) else {}
        nome = escape(str(item.get("maquina") or chave))
        usuario = escape(str(item.get("user") or "-"))
        ip = escape(str(item.get("ip") or "-"))
        peer = escape(str(item.get("_peer") or "-"))
        online = chave in online_names
        estado = '<span class="online">online</span>' if online else '<span class="offline">offline</span>'
        linhas.append(
            f"<tr><td>{nome}</td><td>{usuario}</td><td>{ip}</td><td>{estado}</td><td>{peer}</td></tr>"
        )
    corpo = "".join(linhas) or '<tr><td colspan="5">Nenhuma maquina conectada</td></tr>'
    total = len(machines or {})
    online_total = len([m for m in (machines or {}) if m in online_names])
    papel = escape(str(info.get("role") or "-"))
    peers = escape(str(info.get("peers", 0)))
    host = escape(str(info.get("hostname") or "-"))
    versao = escape(str(info.get("version") or "-"))
    offline_seconds = int(info.get("offline_seconds") or 60)
    conteudo = f"""
<section class="cards">
  <div class="card"><div class="label">Maquinas</div><div class="value" id="card-total">{total}</div></div>
  <div class="card"><div class="label">Online</div><div class="value" id="card-online">{online_total}</div></div>
  <div class="card"><div class="label">Peers</div><div class="value">{peers}</div></div>
  <div class="card"><div class="label">Papel</div><div class="value">{papel}</div></div>
</section>
<p>Maquinas: {total} <span class="muted">(Servidor: {host} | Versao: {versao} | atualiza a cada 5 s)</span></p>
<section class="panel">
  <h2>Monitoramento das maquinas</h2>
  <table>
    <thead><tr><th>Maquina</th><th>Usuario</th><th>IP</th><th>Estado</th><th>Servidor</th></tr></thead>
    <tbody id="tbl-maquinas">{corpo}</tbody>
  </table>
</section>
"""
    extra = """
<script>
(function () {
  const OFFLINE = %d;
  function texto(v) { return (v === null || v === undefined || v === "") ? "-" : String(v); }
  async function atualizar() {
    try {
      const resp = await fetch("/api/status", {cache: "no-store"});
      if (!resp.ok) return;
      const dados = await resp.json();
      const agora = Date.now() / 1000;
      const chaves = Object.keys(dados).sort();
      const tbody = document.getElementById("tbl-maquinas");
      tbody.innerHTML = "";
      let online = 0;
      if (!chaves.length) {
        const tr = document.createElement("tr");
        const td = document.createElement("td");
        td.colSpan = 5; td.textContent = "Nenhuma maquina conectada";
        tr.appendChild(td); tbody.appendChild(tr);
      }
      for (const chave of chaves) {
        const item = dados[chave] || {};
        const ts = Number(item.last_seen || 0);
        const ehOnline = ts >= (agora - OFFLINE);
        if (ehOnline) online++;
        const tr = document.createElement("tr");
        const cols = [texto(item.maquina || chave), texto(item.user), texto(item.ip), "", texto(item._peer)];
        cols.forEach((valor, idx) => {
          const td = document.createElement("td");
          if (idx === 3) {
            const span = document.createElement("span");
            span.className = ehOnline ? "online" : "offline";
            span.textContent = ehOnline ? "online" : "offline";
            td.appendChild(span);
          } else {
            td.textContent = valor;
          }
          tr.appendChild(td);
        });
        tbody.appendChild(tr);
      }
      const cardTotal = document.getElementById("card-total");
      const cardOnline = document.getElementById("card-online");
      if (cardTotal) cardTotal.textContent = chaves.length;
      if (cardOnline) cardOnline.textContent = online;
    } catch (e) {}
  }
  setInterval(atualizar, 5000);
})();
</script>
""" % offline_seconds
    return render_page("Monitoramento", conteudo, info, active="monitor",
                       theme=theme, extra_script=extra)


def render_controle(machines: dict, info: dict | None, theme: str = DEFAULT_THEME,
                    online_names: set[str] | None = None, mensagem: str | None = None,
                    erro: str | None = None) -> str:
    info = info or {}
    online_names = set(online_names or [])
    opcoes_maquinas = []
    for chave, item in sorted((machines or {}).items()):
        item = item if isinstance(item, dict) else {}
        nome = escape(str(item.get("maquina") or chave))
        estado = "online" if chave in online_names else "offline"
        opcoes_maquinas.append(
            f'<label class="check"><input type="checkbox" name="maquina" value="{escape(chave)}"> '
            f'{nome} <span class="muted">({estado})</span></label>'
        )
    if not opcoes_maquinas:
        opcoes_maquinas.append('<span class="muted">Nenhuma maquina cadastrada.</span>')

    presets = []
    for nome, acoes in ACOES_PRESETS:
        lista_js = "|".join(a.replace("'", "\\'") for a in acoes)
        presets.append(
            f'<button type="button" class="sec" data-preset="{escape(lista_js)}" '
            f'onclick="aplicarPreset(this.dataset.preset)">{escape(nome)}</button>'
        )

    grupos = []
    for grupo, acoes in ACOES_GRUPOS:
        itens = "".join(
            f'<label class="check"><input type="checkbox" name="acao" value="{escape(a)}"> {escape(a)}</label>'
            for a in acoes
        )
        grupos.append(
            f'<div class="grupo-acoes"><h3>{escape(grupo)}</h3><div class="acoes-lista">{itens}</div></div>'
        )

    conteudo = f"""
{_msg_html(mensagem, erro)}
<form method="post" action="/controle/enviar">
<input type="hidden" name="tema" value="{escape(theme)}">
<div class="grid">
  <section class="panel">
    <h2>1. Maquinas</h2>
    <label class="check"><input type="checkbox" name="todas" value="1"> Aplicar em todas as maquinas online</label>
    <div class="form-row">
      <button type="button" class="sec" onclick="marcarMaquinas(true)">Marcar todas</button>
      <button type="button" class="sec" onclick="marcarMaquinas(false)">Limpar selecao</button>
    </div>
    <div class="acoes-lista" style="max-height:260px">{''.join(opcoes_maquinas)}</div>
  </section>
  <section class="panel">
    <h2>2. Acoes</h2>
    <div class="form-row">{''.join(presets)}</div>
    {''.join(grupos)}
    <div class="form-row">
      <label>Comando personalizado (opcional)
        <input type="text" name="comando" placeholder="Ex.: Enviar Alerta Visual">
      </label>
      <label>Mensagem (para alertas)
        <input type="text" name="msg" placeholder="Texto do alerta">
      </label>
    </div>
    <button type="submit" onclick="return confirm('Enviar as acoes selecionadas para as maquinas marcadas?')">Enviar acoes</button>
  </section>
</div>
</form>
"""
    extra = """
<script>
function marcarMaquinas(valor) {
  document.querySelectorAll('input[name="maquina"]').forEach(function (el) { el.checked = valor; });
}
function aplicarPreset(lista) {
  const desejadas = lista.split("|");
  document.querySelectorAll('input[name="acao"]').forEach(function (el) {
    if (desejadas.indexOf(el.value) >= 0) el.checked = true;
  });
}
</script>
"""
    return render_page("Controle", conteudo, info, active="controle",
                       theme=theme, extra_script=extra)


def render_ferramentas(machines: dict, info: dict | None, theme: str = DEFAULT_THEME,
                       online_names: set[str] | None = None,
                       atividades: list[dict] | None = None,
                       arquivos: list[dict] | None = None,
                       mensagem: str | None = None, erro: str | None = None) -> str:
    info = info or {}
    online_names = set(online_names or [])
    atividades = atividades or []
    arquivos = arquivos or []

    opcoes = []
    for chave, item in sorted((machines or {}).items()):
        item = item if isinstance(item, dict) else {}
        nome = escape(str(item.get("maquina") or chave))
        estado = "online" if chave in online_names else "offline"
        opcoes.append(f'<option value="{escape(chave)}">{nome} ({estado})</option>')

    linhas_atv = []
    for item in atividades:
        nome = escape(str(item.get("arquivo") or ""))
        linhas_atv.append(
            f'<tr><td>{nome}</td><td>{_fmt_bytes(item.get("size", 0))}</td>'
            f'<td>{escape(str(item.get("quando") or ""))}</td>'
            f'<td><a class="btn sec" href="/ferramentas/atividades/{quote(str(item.get("arquivo") or ""))}?tema={escape(theme)}">Baixar</a></td></tr>'
        )
    if not linhas_atv:
        linhas_atv.append('<tr><td colspan="4">Nenhum backup de atividades recebido.</td></tr>')

    linhas_arq = []
    for item in arquivos:
        caminho = str(item.get("path") or "")
        linhas_arq.append(
            f'<tr><td>{escape(caminho)}</td><td>{_fmt_bytes(item.get("size", 0))}</td>'
            f'<td><a class="btn sec" href="/ferramentas/arquivos/{quote(caminho, safe="/")}?tema={escape(theme)}">Baixar</a></td></tr>'
        )
    if not linhas_arq:
        linhas_arq.append('<tr><td colspan="3">Nenhum arquivo compartilhado.</td></tr>')

    conteudo = f"""
{_msg_html(mensagem, erro)}
<section class="panel">
  <h2>Backup de atividades</h2>
  <p class="muted">Solicita aos PCs um ZIP de <code>%USERPROFILE%\\Documents\\SysAva</code>. Os arquivos recebidos ficam em <code>servidor/data/atividades</code>.</p>
  <form method="post" action="/ferramentas/backup">
    <input type="hidden" name="tema" value="{escape(theme)}">
    <div class="form-row">
      <label>Maquinas (Ctrl para varias)
        <select name="maquina" multiple size="6">{''.join(opcoes)}</select>
      </label>
      <label style="flex-direction:row;align-items:center;gap:6px">
        <input type="checkbox" name="todas" value="1"> Todas as online
      </label>
      <label>Base (opcional)
        <input type="text" name="base" placeholder="%USERPROFILE%\\Documents\\SysAva">
      </label>
      <button type="submit">Solicitar ZIP das atividades</button>
    </div>
  </form>
  <div class="form-row">
    <button type="button" class="sec" onclick="location.reload()">Atualizar lista</button>
  </div>
  <table>
    <thead><tr><th>Arquivo</th><th>Tamanho</th><th>Recebido</th><th></th></tr></thead>
    <tbody>{''.join(linhas_atv)}</tbody>
  </table>
</section>
<section class="panel">
  <h2>Arquivos compartilhados entre servidores</h2>
  <p class="muted">Pasta <code>servidor/data/shared</code> (sincronizada com os peers). Envie ou baixe arquivos aqui.</p>
  <form method="post" action="/ferramentas/arquivos" enctype="multipart/form-data">
    <input type="hidden" name="tema" value="{escape(theme)}">
    <div class="form-row">
      <label>Arquivo
        <input type="file" name="arquivo" required>
      </label>
      <label>Caminho dentro de shared (opcional)
        <input type="text" name="caminho" placeholder="updates/app.zip">
      </label>
      <button type="submit">Enviar arquivo</button>
    </div>
  </form>
  <table>
    <thead><tr><th>Caminho</th><th>Tamanho</th><th></th></tr></thead>
    <tbody>{''.join(linhas_arq)}</tbody>
  </table>
</section>
"""
    return render_page("Ferramentas", conteudo, info, active="ferramentas", theme=theme)
