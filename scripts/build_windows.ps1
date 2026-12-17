param(
    [string]$Python = "",
    [switch]$SkipTests
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not $Python) {
    $candidatos = @(
        (Join-Path $Root ".sysenv\Scripts\python.exe"),
        (Join-Path $Root ".venv\Scripts\python.exe"),
        "D:\Florestan\Apps\SysAva\.sysenv\Scripts\python.exe"
    )
    foreach ($c in $candidatos) {
        if (Test-Path -LiteralPath $c) { $Python = $c; break }
    }
    if (-not $Python) { $Python = "python" }
}
Write-Host "==> Python: $Python" -ForegroundColor Cyan

if (-not $SkipTests) {
    Write-Host "==> Rodando testes..." -ForegroundColor Cyan
    & $Python -m pytest -q
    if ($LASTEXITCODE -ne 0) { throw "Testes falharam; build abortado." }
}

Write-Host "==> PyInstaller..." -ForegroundColor Cyan
& $Python -m PyInstaller --noconfirm --clean (Join-Path $Root "MonitorServer.spec")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller falhou." }
$exe = Join-Path $Root "dist\MonitorServer\MonitorServer.exe"
if (-not (Test-Path -LiteralPath $exe)) { throw "Saida dist\MonitorServer nao encontrada." }

$iscc = $null
foreach ($c in @(
    (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"),
    (Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"),
    (Join-Path $env:ProgramFiles "Inno Setup 6\ISCC.exe")
)) {
    if ($c -and (Test-Path -LiteralPath $c)) { $iscc = $c; break }
}
if (-not $iscc) { throw "Inno Setup (ISCC.exe) nao encontrado." }

Write-Host "==> Gerando instalador..." -ForegroundColor Cyan
& $iscc (Join-Path $Root "installer\MonitorLab.iss")
if ($LASTEXITCODE -ne 0) { throw "Inno Setup falhou." }

$setup = Join-Path $Root "dist\MonitorLab_Setup.exe"
if (-not (Test-Path -LiteralPath $setup)) { throw "Instalador nao gerado." }
$hash = (Get-FileHash -LiteralPath $setup -Algorithm SHA256).Hash
Write-Host ("==> Build OK: {0}" -f $setup) -ForegroundColor Green
Write-Host ("==> SHA256: {0}" -f $hash)
