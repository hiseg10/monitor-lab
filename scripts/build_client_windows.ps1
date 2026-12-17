param(
    [string]$Python = "",
    [switch]$SkipTests
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not $Python) {
    foreach ($c in @(
        (Join-Path $Root ".sysenv\Scripts\python.exe"),
        (Join-Path $Root ".venv\Scripts\python.exe"),
        "D:\Florestan\Apps\SysAva\.sysenv\Scripts\python.exe"
    )) {
        if (Test-Path -LiteralPath $c) { $Python = $c; break }
    }
    if (-not $Python) { $Python = "python" }
}

if (-not $SkipTests) {
    & $Python -m pytest -q
    if ($LASTEXITCODE -ne 0) { throw "Testes falharam; build abortado." }
}

& $Python -m PyInstaller --noconfirm --clean (Join-Path $Root "MonitorAgent.spec")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller falhou." }
$exe = Join-Path $Root "dist\MonitorAgent\MonitorAgent.exe"
if (-not (Test-Path -LiteralPath $exe)) { throw "Saida dist\MonitorAgent nao encontrada." }

$iscc = $null
foreach ($c in @(
    (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"),
    (Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"),
    (Join-Path $env:ProgramFiles "Inno Setup 6\ISCC.exe")
)) {
    if ($c -and (Test-Path -LiteralPath $c)) { $iscc = $c; break }
}
if (-not $iscc) { throw "Inno Setup (ISCC.exe) nao encontrado." }

& $iscc (Join-Path $Root "installer\MonitorLabClient.iss")
if ($LASTEXITCODE -ne 0) { throw "Inno Setup falhou." }

$setup = Join-Path $Root "dist\MonitorLabClient_Setup.exe"
if (-not (Test-Path -LiteralPath $setup)) { throw "Instalador cliente nao gerado." }
$hash = (Get-FileHash -LiteralPath $setup -Algorithm SHA256).Hash
Write-Host ("==> Build cliente OK: {0}" -f $setup) -ForegroundColor Green
Write-Host ("==> SHA256: {0}" -f $hash)
