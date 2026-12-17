<#
.SYNOPSIS
    Bandeja do Windows do Monitor de Laboratorio.

.DESCRIPTION
    Mostra o estado do servidor local (verde/online, amarelo/conflito ou sem
    resposta, vermelho/offline), abre o painel, inicia/para/reinicia o servidor,
    remove monitor antigo que esteja ocupando a porta e marca "Iniciar com o
    Windows". Com -Abrir, abre o painel automaticamente (usado pelo atalho).
#>
[CmdletBinding()]
param(
    [int]$Port = 0,
    [switch]$Status,
    [switch]$Instalar,
    [switch]$Remover,
    [switch]$Abrir
)

$ErrorActionPreference = "Continue"
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$Base = Split-Path -Parent $MyInvocation.MyCommand.Path
$ServidorDir = Split-Path -Parent $Base
$Root = Split-Path -Parent $ServidorDir
$Vbs = Join-Path $Base "tray_monitor.vbs"
$AtalhoNome = "Monitor de Laboratorio.lnk"

if ($Port -le 0) {
    $envPort = [Environment]::GetEnvironmentVariable("MONITOR_PORT")
    if ($envPort -match '^\d+$') { $Port = [int]$envPort } else { $Port = 5000 }
}
$HealthUrl = "http://127.0.0.1:$Port/health"
$PainelUrl = "http://127.0.0.1:$Port/"

function Get-AtalhoStartup {
    return (Join-Path ([Environment]::GetFolderPath("Startup")) $AtalhoNome)
}

function Test-Porta {
    param([int]$P)
    $cli = $null
    try {
        $cli = New-Object System.Net.Sockets.TcpClient
        $ar = $cli.BeginConnect("127.0.0.1", $P, $null, $null)
        if ($ar.AsyncWaitHandle.WaitOne(400)) { return [bool]$cli.Connected }
        return $false
    } catch {
        return $false
    } finally {
        if ($cli) { $cli.Close() }
    }
}

function Get-Health {
    try { return Invoke-RestMethod -Uri $HealthUrl -TimeoutSec 2 } catch { return $null }
}

function Test-Nosso {
    param($Health)
    return ($null -ne $Health) -and ($Health.app -eq "monitor-lab")
}

function Get-PythonExe {
    $candidatos = @(
        [Environment]::GetEnvironmentVariable("MONITOR_PYTHON"),
        (Join-Path $Root ".sysenv\Scripts\pythonw.exe"),
        (Join-Path $Root ".sysenv\Scripts\python.exe"),
        (Join-Path $Root "servidor\.python\pythonw.exe"),
        (Join-Path $Root "servidor\.python\python.exe"),
        (Join-Path $Root ".venv\Scripts\pythonw.exe"),
        (Join-Path $Root ".venv\Scripts\python.exe")
    )
    foreach ($c in $candidatos) {
        if ($c -and (Test-Path -LiteralPath $c)) { return (Resolve-Path -LiteralPath $c).Path }
    }
    foreach ($nome in @("pythonw.exe", "python.exe")) {
        $cmd = Get-Command $nome -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
    }
    return $null
}

function Get-ServerExe {
    foreach ($c in @(
        (Join-Path $ServidorDir "MonitorServer.exe"),
        (Join-Path $Root "MonitorServer.exe"),
        (Join-Path $Root "servidor\dist\MonitorServer\MonitorServer.exe"),
        (Join-Path $Root "dist\MonitorServer\MonitorServer.exe")
    )) {
        if (Test-Path -LiteralPath $c) { return (Resolve-Path -LiteralPath $c).Path }
    }
    return $null
}

function Get-DataDir {
    if (Get-ServerExe) {
        return (Join-Path $env:LOCALAPPDATA "MonitorLab\data")
    }
    return (Join-Path $ServidorDir "data")
}

function Show-Balao {
    param([string]$Texto, [string]$Tipo = "Info")
    try {
        $icone = [System.Windows.Forms.ToolTipIcon]::$Tipo
        if ($script:notify) { $script:notify.ShowBalloonTip(5000, "Monitor de Laboratorio", $Texto, $icone) }
    } catch {}
    try { Write-Host $Texto } catch {}
}

function Invoke-LimparAntigo {
    param([switch]$Esperar)
    $script = Join-Path $Base "limpar_monitor_antigo.ps1"
    if (-not (Test-Path -LiteralPath $script)) {
        Show-Balao "Script limpar_monitor_antigo.ps1 nao encontrado." "Error"
        return
    }
    $args = "-NoProfile -ExecutionPolicy Bypass -File `"$script`""
    try {
        if ($Esperar) {
            Start-Process powershell -Verb RunAs -ArgumentList $args -Wait
        } else {
            Start-Process powershell -Verb RunAs -ArgumentList $args
        }
    } catch {
        Show-Balao "Se o UAC foi cancelado, tente novamente como Administrador." "Warning"
    }
}

function Start-Servidor {
    $h = Get-Health
    if (Test-Nosso $h) { return "ja-rodando" }
    if (Test-Porta $Port) { return "porta-ocupada" }
    $exe = Get-ServerExe
    $env:MONITOR_PORT = "$Port"
    try {
        if ($exe) {
            Start-Process -FilePath $exe -WorkingDirectory $ServidorDir -WindowStyle Hidden
            return "iniciado"
        }
        $py = Get-PythonExe
        if (-not $py) { return "sem-python" }
        Start-Process -FilePath $py -ArgumentList @("-m", "servidor.run") -WorkingDirectory $Root -WindowStyle Hidden
        return "iniciado"
    } catch {
        return "erro"
    }
}

function Stop-Servidor {
    $conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    foreach ($c in $conns) {
        try { Stop-Process -Id $c.OwningProcess -Force -ErrorAction SilentlyContinue } catch {}
    }
    Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
        Where-Object {
            ($_.CommandLine -and $_.CommandLine -match 'servidor\.run') -or
            ($_.Name -eq 'MonitorServer.exe')
        } |
        ForEach-Object { try { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue } catch {} }
}

function Set-AutoInicio {
    param([bool]$Ativar)
    $lnk = Get-AtalhoStartup
    if ($Ativar) {
        $sh = New-Object -ComObject WScript.Shell
        $s = $sh.CreateShortcut($lnk)
        $s.TargetPath = "wscript.exe"
        $s.Arguments = "`"$Vbs`""
        $s.WorkingDirectory = $Base
        $s.Description = "Monitor de Laboratorio (bandeja)"
        $s.Save()
    } else {
        Remove-Item -LiteralPath $lnk -Force -ErrorAction SilentlyContinue
    }
}

if ($Instalar) { Set-AutoInicio $true; Write-Host "[OK] Inicializacao automatica ativada."; exit 0 }
if ($Remover) { Set-AutoInicio $false; Write-Host "[OK] Inicializacao automatica removida."; exit 0 }
if ($Status) {
    $h = Get-Health
    if (Test-Nosso $h) {
        Write-Host ("ONLINE | host={0} | papel={1} | versao={2} | maquinas={3} | peers={4}" -f $h.hostname, $h.role, $h.version, $h.machines_connected, $h.peers)
    } elseif ($h) {
        Write-Host ("CONFLITO | outro servidor na porta {0}: {1} v{2}" -f $Port, $h.hostname, $h.version)
    } elseif (Test-Porta $Port) {
        Write-Host ("SEM RESPOSTA | porta {0} ocupada" -f $Port)
    } else {
        Write-Host ("OFFLINE | porta {0}" -f $Port)
    }
    exit 0
}

$mutex = New-Object System.Threading.Mutex($true, "Local\MonitorLabTray", [ref]$script:mutexCriado)
if (-not $script:mutexCriado) {
    if ($Abrir) {
        try {
            for ($i = 0; $i -lt 20; $i++) {
                Start-Sleep -Milliseconds 400
                if (Test-Nosso (Get-Health)) { break }
            }
            if (Test-Nosso (Get-Health)) { Start-Process $PainelUrl }
        } catch {}
    }
    exit 0
}

function New-Icone([System.Drawing.Color]$cor) {
    $bmp = New-Object System.Drawing.Bitmap 16, 16
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.Clear([System.Drawing.Color]::Transparent)
    $brush = New-Object System.Drawing.SolidBrush($cor)
    $g.FillEllipse($brush, 1, 1, 14, 14)
    $font = New-Object System.Drawing.Font("Segoe UI", 8, [System.Drawing.FontStyle]::Bold)
    $g.DrawString("M", $font, [System.Drawing.Brushes]::White, 3, 1)
    $g.Dispose(); $brush.Dispose(); $font.Dispose()
    $hIcon = $bmp.GetHicon()
    $icone = [System.Drawing.Icon]::FromHandle($hIcon).Clone()
    $bmp.Dispose()
    return $icone
}

$corVerde = [System.Drawing.Color]::FromArgb(34, 197, 94)
$corAmarelo = [System.Drawing.Color]::FromArgb(234, 179, 8)
$corVermelho = [System.Drawing.Color]::FromArgb(220, 38, 38)

function Open-Painel {
    $h = Get-Health
    if (Test-Nosso $h) {
        try { Start-Process $PainelUrl } catch {}
        return
    }
    $versaoOutro = if ($h) { "v" + $h.version } else { "sem resposta" }
    $resp = [System.Windows.Forms.MessageBox]::Show(
        "A porta $Port esta ocupada pelo monitor antigo ($versaoOutro).`n`nDeseja remover o monitor antigo agora (pede Administrador) e iniciar o novo Monitor de Laboratorio?",
        "Monitor de Laboratorio",
        [System.Windows.Forms.MessageBoxButtons]::YesNo,
        [System.Windows.Forms.MessageBoxIcon]::Warning
    )
    if ($resp -ne [System.Windows.Forms.DialogResult]::Yes) { return }
    Invoke-LimparAntigo -Esperar
    Start-Sleep -Milliseconds 800
    Start-Servidor | Out-Null
    for ($i = 0; $i -lt 24; $i++) {
        Start-Sleep -Milliseconds 500
        if (Test-Nosso (Get-Health)) { break }
    }
    if (Test-Nosso (Get-Health)) {
        try { Start-Process $PainelUrl } catch {}
    } else {
        Show-Balao "Nao foi possivel iniciar o novo servidor. Veja $env:LOCALAPPDATA\MonitorLab\data\server.log" "Error"
    }
}

$menu = New-Object System.Windows.Forms.ContextMenuStrip
$miTitulo = New-Object System.Windows.Forms.ToolStripMenuItem "Verificando..."
$miTitulo.Enabled = $false
$miPainel = New-Object System.Windows.Forms.ToolStripMenuItem "Abrir painel web"
$miPainel.Add_Click({ Open-Painel })
$miIniciar = New-Object System.Windows.Forms.ToolStripMenuItem "Iniciar servidor"
$miIniciar.Add_Click({
    $r = Start-Servidor
    if ($r -eq "iniciado") { Show-Balao "Servidor iniciando na porta $Port..." }
    elseif ($r -eq "ja-rodando") { Show-Balao "O servidor ja estava rodando." }
    elseif ($r -eq "porta-ocupada") { Show-Balao "Porta $Port ocupada. Use 'Remover monitor antigo (Admin)'." "Warning" }
    elseif ($r -eq "sem-python") { Show-Balao "Python nao encontrado. Defina MONITOR_PYTHON." "Warning" }
    else { Show-Balao "Falha ao iniciar o servidor." "Error" }
    Atualizar
})
$miParar = New-Object System.Windows.Forms.ToolStripMenuItem "Parar servidor"
$miParar.Add_Click({ Stop-Servidor; Start-Sleep -Milliseconds 500; Atualizar })
$miReiniciar = New-Object System.Windows.Forms.ToolStripMenuItem "Reiniciar servidor"
$miReiniciar.Add_Click({ Stop-Servidor; Start-Sleep -Milliseconds 800; Start-Servidor | Out-Null; Atualizar })
$miLimpar = New-Object System.Windows.Forms.ToolStripMenuItem "Remover monitor antigo (Admin)"
$miLimpar.Add_Click({ Invoke-LimparAntigo; Start-Sleep -Seconds 2; Start-Servidor | Out-Null; Atualizar })
$miAuto = New-Object System.Windows.Forms.ToolStripMenuItem "Iniciar com o Windows"
$miAuto.Add_Click({
    Set-AutoInicio (-not (Test-Path -LiteralPath (Get-AtalhoStartup)))
    Atualizar
})
$miPasta = New-Object System.Windows.Forms.ToolStripMenuItem "Abrir pasta de dados"
$miPasta.Add_Click({ try { $d = Get-DataDir; New-Item -ItemType Directory -Force -Path $d | Out-Null; Start-Process explorer.exe $d } catch {} })
$miSair = New-Object System.Windows.Forms.ToolStripMenuItem "Sair"
$miSair.Add_Click({
    try { $timer.Stop() } catch {}
    try { $script:notify.Visible = $false; $script:notify.Dispose(); $menu.Dispose() } catch {}
    try { $mutex.ReleaseMutex() } catch {}
    [System.Windows.Forms.Application]::ExitThread()
})

[void]$menu.Items.Add($miTitulo)
[void]$menu.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))
[void]$menu.Items.Add($miPainel)
[void]$menu.Items.Add($miIniciar)
[void]$menu.Items.Add($miParar)
[void]$menu.Items.Add($miReiniciar)
[void]$menu.Items.Add($miLimpar)
[void]$menu.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))
[void]$menu.Items.Add($miAuto)
[void]$menu.Items.Add($miPasta)
[void]$menu.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))
[void]$menu.Items.Add($miSair)

$script:notify = New-Object System.Windows.Forms.NotifyIcon
$script:notify.ContextMenuStrip = $menu
$script:notify.Icon = New-Icone $corAmarelo
$script:notify.Text = "Monitor de Laboratorio"
$script:notify.Visible = $true

$script:assinatura = ""
function Atualizar {
    $h = Get-Health
    if (Test-Nosso $h) {
        $corKey = "verde"
        $cor = $corVerde
        $statusMenu = "ONLINE | papel: $($h.role) | v$($h.version) | maquinas: $($h.machines_connected)"
        $texto = "Monitor de Laboratorio: ONLINE ($($h.role)) - $($h.machines_connected) maquinas, $($h.peers) peer(s)"
        $ok = $true
        $conflito = $false
    } elseif ($h) {
        $corKey = "amarelo-conflito"
        $cor = $corAmarelo
        $statusMenu = "CONFLITO | monitor antigo na porta $Port (v$($h.version))"
        $texto = "Monitor de Laboratorio: porta $Port ocupada pelo monitor antigo. Clique em Abrir painel para remover."
        $ok = $false
        $conflito = $true
    } elseif (Test-Porta $Port) {
        $corKey = "amarelo"
        $cor = $corAmarelo
        $statusMenu = "SEM RESPOSTA | porta $Port ocupada"
        $texto = "Monitor de Laboratorio: porta $Port ocupada, /health sem resposta"
        $ok = $false
        $conflito = $false
    } else {
        $corKey = "vermelho"
        $cor = $corVermelho
        $statusMenu = "OFFLINE | porta $Port"
        $texto = "Monitor de Laboratorio: OFFLINE"
        $ok = $false
        $conflito = $false
    }
    $miTitulo.Text = $statusMenu
    $miIniciar.Enabled = -not $ok -and -not $conflito
    $miParar.Enabled = (Test-Porta $Port)
    $miReiniciar.Enabled = $true
    $miAuto.Checked = Test-Path -LiteralPath (Get-AtalhoStartup)
    if ($script:assinatura -ne $corKey) {
        $script:assinatura = $corKey
        $script:notify.Icon = New-Icone $cor
        $script:notify.Text = $texto
    }
}

$timer = New-Object System.Windows.Forms.Timer
$timer.Interval = 3000
$timer.Add_Tick({ Atualizar })
$timer.Start()

$inicio = Start-Servidor
switch ($inicio) {
    "iniciado" { Show-Balao "Servidor iniciando na porta $Port..." }
    "ja-rodando" { Show-Balao "Servidor ja estava rodando; a bandeja so monitora." }
    "porta-ocupada" { Show-Balao "Porta $Port ocupada pelo monitor antigo. Clique no icone > Abrir painel para remover." "Warning" }
    "sem-python" { Show-Balao "Python nao encontrado. Defina MONITOR_PYTHON." "Warning" }
    "erro" { Show-Balao "Falha ao iniciar o servidor." "Error" }
}
Atualizar
if ($Abrir) {
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Milliseconds 500
        $h = Get-Health
        if ($h) { break }
    }
    Open-Painel
}
[System.Windows.Forms.Application]::Run()
