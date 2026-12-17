<#
.SYNOPSIS
    Remove restos do monitor antigo (SysAva Lab Monitor) que ainda ocupem a
    porta 5000 ou fiquem na inicializacao deste PC.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = "Continue"

function Test-Admin {
    return ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

if (-not (Test-Admin)) {
    $tmp = Join-Path $env:TEMP "limpar_monitor_antigo.ps1"
    try { Copy-Item -LiteralPath $PSCommandPath -Destination $tmp -Force } catch {}
    try { Start-Process powershell -Verb RunAs -ArgumentList "-NoProfile","-ExecutionPolicy","Bypass","-File","`"$tmp`"" } catch {}
    exit 0
}

Write-Host "[INFO] Removendo tarefas do monitor antigo..."
foreach ($nome in @("SysAva Servidor", "SysAva Agent", "SysAva Lock")) {
    try {
        $t = Get-ScheduledTask -TaskName $nome -ErrorAction SilentlyContinue
        if ($t) {
            Stop-ScheduledTask -TaskName $nome -ErrorAction SilentlyContinue
            Unregister-ScheduledTask -TaskName $nome -Confirm:$false -ErrorAction SilentlyContinue
            Write-Host "[OK] Tarefa removida: $nome"
        }
    } catch {}
}

Write-Host "[INFO] Encerrando processos antigos..."
Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
    $_.CommandLine -and (
        $_.CommandLine -match 'lab_receiver\.py' -or
        $_.CommandLine -match 'servidor_watchdog\.ps1' -or
        $_.CommandLine -match 'servidor_sysava' -or
        $_.CommandLine -match 'tray_servidor' -or
        $_.CommandLine -match 'SysVa_lab\\lab_agent' -or
        $_.CommandLine -match 'tray_aluno\.(ps1|vbs)' -or
        $_.CommandLine -match 'sysava_lock\.ps1'
    )
} | ForEach-Object {
    try { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; Write-Host "[OK] Processo encerrado: $($_.Name) ($($_.ProcessId))" } catch {}
}

try {
    $conn = Get-NetTCPConnection -LocalPort 5000 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($conn) {
        $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$($conn.OwningProcess)" -ErrorAction SilentlyContinue
        if ($proc -and $proc.Name -notmatch 'MonitorServer') {
            Stop-Process -Id $proc.ProcessId -Force -ErrorAction SilentlyContinue
            Write-Host "[OK] Porta 5000 liberada (encerrado $($proc.Name) pid $($proc.ProcessId))."
        }
    }
} catch {}

Start-Sleep -Milliseconds 800

foreach ($pasta in @("C:\Local\servidor_sysava", "C:\Local\SysVa_lab", "C:\ProgramData\SysAva")) {
    if (Test-Path -LiteralPath $pasta) {
        for ($i = 0; $i -lt 3; $i++) {
            try { Remove-Item -LiteralPath $pasta -Recurse -Force -ErrorAction SilentlyContinue } catch {}
            if (-not (Test-Path -LiteralPath $pasta)) { break }
            Start-Sleep -Milliseconds 600
        }
        if (-not (Test-Path -LiteralPath $pasta)) { Write-Host "[OK] Pasta removida: $pasta" }
        else { Write-Host "[AVISO] Nao consegui remover: $pasta" }
    }
}

try {
    Get-ChildItem -Path "C:\Users" -Directory -ErrorAction SilentlyContinue | ForEach-Object {
        $st = Join-Path $_.FullName "AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup"
        if (Test-Path -LiteralPath $st) {
            Get-ChildItem -LiteralPath $st -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '^SysAva' } | Remove-Item -Force -ErrorAction SilentlyContinue
        }
    }
    $cs = [Environment]::GetFolderPath('CommonStartup')
    if ($cs -and (Test-Path -LiteralPath $cs)) {
        Get-ChildItem -LiteralPath $cs -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '^SysAva' } | Remove-Item -Force -ErrorAction SilentlyContinue
    }
} catch {}

try {
    Get-NetFirewallRule -DisplayName "SysAva*" -ErrorAction SilentlyContinue | ForEach-Object {
        Remove-NetFirewallRule -Name $_.Name -ErrorAction SilentlyContinue
    }
} catch {}

Write-Host "[OK] Limpeza do monitor antigo concluida."
