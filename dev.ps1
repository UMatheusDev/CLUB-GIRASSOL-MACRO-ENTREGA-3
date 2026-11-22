#Requires -Version 5.1
<#
.SYNOPSIS
    Inicia o backend (Flask) e o frontend (Vite) do Club Girassol em desenvolvimento.

.DESCRIPTION
    Abre duas janelas independentes do PowerShell:
      * backend  -> ativa backend\.venv e executa `python run.py` (127.0.0.1:5050)
      * frontend -> executa `npm run dev` (Vite em 127.0.0.1:5173, proxy para :5050)

    O backend de desenvolvimento é iniciado por `python run.py`, que carrega o
    backend\.env (FLASK_ENV=development, FLASK_HOST=127.0.0.1, FLASK_PORT=5050)
    e usa DevelopmentConfig (DEBUG=True). Essa é a mesma porta configurada no
    proxy de frontend/vite.config.ts.

.EXAMPLE
    .\dev.ps1
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'

$raiz        = $PSScriptRoot
$backend     = Join-Path $raiz 'backend'
$frontend    = Join-Path $raiz 'frontend'
$activate    = Join-Path $backend '.venv\Scripts\Activate.ps1'
$nodeModules = Join-Path $frontend 'node_modules'

function Write-ErroFatal {
    param(
        [Parameter(Mandatory)][string]$Mensagem,
        [string]$Dica
    )

    Write-Host ''
    Write-Host "ERRO: $Mensagem" -ForegroundColor Red
    if ($Dica) {
        Write-Host "Dica: $Dica" -ForegroundColor Yellow
    }
    Write-Host ''
    exit 1
}

if (-not (Test-Path -LiteralPath $activate -PathType Leaf)) {
    Write-ErroFatal `
        -Mensagem "O ambiente virtual não foi encontrado em '$activate'." `
        -Dica "Crie com: cd backend; python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt"
}

if (-not (Test-Path -LiteralPath $nodeModules -PathType Container)) {
    Write-ErroFatal `
        -Mensagem "A pasta 'node_modules' não foi encontrada em '$nodeModules'." `
        -Dica "Instale com: cd frontend; npm install"
}

$comandoBackend  = "Set-Location -LiteralPath '$backend'; & '$activate'; python run.py"
$comandoFrontend = "Set-Location -LiteralPath '$frontend'; npm run dev"

Write-Host ''
Write-Host 'Club Girassol - ambiente de desenvolvimento' -ForegroundColor Green
Write-Host "  Backend : $backend  ->  http://127.0.0.1:5050"
Write-Host "  Frontend: $frontend ->  http://127.0.0.1:5173"
Write-Host ''

Start-Process -FilePath 'powershell.exe' -ArgumentList @(
    '-NoExit',
    '-ExecutionPolicy', 'Bypass',
    '-Command', $comandoBackend
)

Start-Process -FilePath 'powershell.exe' -ArgumentList @(
    '-NoExit',
    '-ExecutionPolicy', 'Bypass',
    '-Command', $comandoFrontend
)

Write-Host 'Duas janelas abertas. Feche-as para encerrar os servidores.' -ForegroundColor Green
Write-Host ''
